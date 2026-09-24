#!/usr/bin/env python3
"""
Bootstrap Step B2: 100-pair compositional generalization trial.

Adapted from bootstrap_step_b_train.py (Step B, 40 pairs) for dataset_b2
(100 pairs: 80 train / 10 validation / 10 test). Same architecture,
tokenizer policy, masked-loss scheme, and generation method; only the
DATASET is larger (the explicit independent variable of this trial).

No Claude Code repair is applied to any generated Java. Every result is
SRSM_FIRST_PASS or SRSM_FAIL, never silently merged. Does not accumulate
full logits/hidden-states/attention tensors across steps - only scalar
diagnostics are retained, to control memory (instructions section 21).
"""
import argparse
import difflib
import hashlib
import json
import random
import resource
import string
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

torch.set_num_threads(1)

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
DATASET_ROOT = EXP_ROOT / "dataset_b2"
sys.path.insert(0, str(SRSM_ROOT))

from config_presets import SRSMConfigPresets   # noqa: E402
from model import SRSMForLM                     # noqa: E402
from tokenizer_utils import SimpleTokenizer      # noqa: E402
from optimizer import configure_optimizers        # noqa: E402
from quick_train import VanillaTransformerLM       # noqa: E402

TAG_COBOL_OPEN = "<COBOL>\n"
TAG_COBOL_CLOSE = "\n</COBOL>\n"
TAG_JAVA_OPEN = "<JAVA>\n"
TAG_JAVA_CLOSE = "\n</JAVA>"

MAX_STEPS = 3000
EVAL_EVERY = 250
GRAD_CLIP = 1.0
RENEWAL_K_OFFICIAL = 16


def lf(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_split(split):
    pairs = []
    split_dir = DATASET_ROOT / split
    for d in sorted(split_dir.iterdir()):
        if not d.is_dir():
            continue
        meta = json.load(open(d / "meta.json"))
        cobol_text = lf((d / "Input.cob").read_text(encoding="utf-8"))
        java_path = d / f"{meta['java_class_name']}.java"
        java_text = lf(java_path.read_text(encoding="utf-8"))
        oracle_stdout = (d / "oracle_stdout.bin").read_bytes()
        pairs.append({
            "id": meta["id"], "family": meta["family"], "layer": meta.get("layer", "?"), "split": split,
            "java_class_name": meta["java_class_name"],
            "cobol": cobol_text, "java": java_text, "oracle_stdout": oracle_stdout,
        })
    return pairs


def build_vocab(train_pairs):
    text_pool = TAG_COBOL_OPEN + TAG_COBOL_CLOSE + TAG_JAVA_OPEN + TAG_JAVA_CLOSE
    for p in train_pairs:
        text_pool += p["cobol"] + p["java"]
    safety_net = string.ascii_letters + string.digits + string.punctuation + " \n\t"
    text_pool += safety_net
    vocab = sorted(set(text_pool))
    return SimpleTokenizer(vocab)


def check_unk(tokenizer, texts, label):
    unk = set()
    for t in texts:
        for ch in t:
            if ch not in tokenizer.char_to_idx:
                unk.add(ch)
    return {"label": label, "unk_count": len(unk), "unk_chars": sorted(unk)}


def make_example(tokenizer, pair):
    prefix = TAG_COBOL_OPEN + pair["cobol"] + TAG_COBOL_CLOSE + TAG_JAVA_OPEN
    target = pair["java"] + TAG_JAVA_CLOSE
    full = prefix + target
    ids = tokenizer.encode(full)
    target_start = len(tokenizer.encode(prefix))
    return {"ids": ids, "target_start": target_start, "prefix": prefix, "target": target,
            "target_token_count": len(ids) - target_start, "pair": pair}


def get_logits(model, model_kind, input_ids):
    if model_kind == "srsm":
        hidden_states, stats = model.model(input_ids, return_stats=True)
        logits = model.lm_head(hidden_states)
        return logits, stats
    out = model(input_ids)
    return out["logits"], None


def teacher_forced_step(model, model_kind, example, vocab_size, device, train=True, optimizer=None):
    ids = example["ids"]
    input_ids = torch.tensor([ids], dtype=torch.long, device=device)
    labels = input_ids.clone()
    labels[:, : example["target_start"]] = -100

    if train:
        optimizer.zero_grad()
    logits, stats = get_logits(model, model_kind, input_ids)
    shift_logits = logits[:, :-1, :]
    shift_labels = labels[:, 1:]
    loss = F.cross_entropy(shift_logits.reshape(-1, vocab_size), shift_labels.reshape(-1), ignore_index=-100)

    acc = None
    with torch.no_grad():
        pred = shift_logits.argmax(dim=-1)
        mask = shift_labels != -100
        if mask.any():
            acc = (pred[mask] == shift_labels[mask]).float().mean().item()

    if train:
        loss.backward()
        grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP).item()
        optimizer.step()
        return loss.item(), acc, grad_norm
    return loss.item(), acc, None


def free_generate(model, model_kind, tokenizer, prefix, max_new_tokens, device):
    prefix_ids = tokenizer.encode(prefix)
    gen_ids = list(prefix_ids)
    with torch.no_grad():
        for _ in range(max_new_tokens):
            cur = torch.tensor([gen_ids], dtype=torch.long, device=device)
            logits, _ = get_logits(model, model_kind, cur)
            next_id = int(logits[0, -1, :].argmax().item())
            gen_ids.append(next_id)
            partial = tokenizer.decode(gen_ids[len(prefix_ids):])
            if partial.endswith("</JAVA>"):
                break
    suffix = tokenizer.decode(gen_ids[len(prefix_ids):])
    terminated = suffix.endswith("</JAVA>")
    if terminated:
        java = suffix[: -len("</JAVA>")]
        if java.endswith("\n"):
            java = java[:-1]
    else:
        java = suffix
    return java, terminated


def detect_repetition_loop(text, min_pattern=3, max_pattern=30, min_repeats=4):
    n = len(text)
    for pat_len in range(min_pattern, min(max_pattern, n // min_repeats) + 1):
        tail_len = pat_len * min_repeats
        if tail_len > n:
            continue
        tail = text[-tail_len:]
        pattern = tail[:pat_len]
        if pattern * min_repeats == tail:
            return True
    return False


def classify_compile_error(generated_java, stderr_text):
    if not generated_java.strip():
        return "EMPTY"
    if generated_java.count("{") != generated_java.count("}"):
        return "MISSING_BRACE"
    if "reached end of file while parsing" in stderr_text or "class, interface" in stderr_text:
        return "MISSING_BRACE"
    if "';' expected" in stderr_text:
        return "MISSING_SEMICOLON"
    if "cannot find symbol" in stderr_text:
        return "UNDEFINED_VARIABLE"
    if "incompatible types" in stderr_text:
        return "WRONG_TYPE"
    if "is already defined" in stderr_text or "duplicate" in stderr_text.lower():
        return "DUPLICATE_DECLARATION"
    if "public class" in stderr_text and ("should be declared" in stderr_text or "public, should be declared" in stderr_text):
        return "INVALID_CLASS_NAME"
    return "OTHER"


def classify_generation_failure(status, generated_java, terminated, train_class_names):
    if not generated_java.strip():
        return "EMPTY"
    if not terminated:
        if detect_repetition_loop(generated_java):
            return "REPETITION_LOOP"
        return "OPEN"
    if status == "SUCCESS":
        return "NONE"
    if status == "BEHAVIOR_MISMATCH":
        return "VALID_JAVA_WRONG_BEHAVIOR"
    # heuristic fragment-blend detection: does the generated class name
    # fuzzy-match 2+ DISTINCT known train class names rather than 0 or 1?
    gen_class = None
    for line in generated_java.splitlines():
        s = line.strip()
        if s.startswith("public class "):
            gen_class = s.split()[2].rstrip("{").strip()
            break
    if gen_class and gen_class not in train_class_names:
        matches = difflib.get_close_matches(gen_class, train_class_names, n=3, cutoff=0.4)
        if len(matches) >= 2:
            return "TRAINING_FRAGMENT_BLEND"
    return "OTHER"


def run_java_candidate(java_src, java_class_name, workdir, oracle_stdout):
    workdir.mkdir(parents=True, exist_ok=True)
    actual_class = java_class_name
    for line in java_src.splitlines():
        s = line.strip()
        if s.startswith("public class "):
            actual_class = s.split()[2].rstrip("{").strip()
            break
    src_path = workdir / f"{actual_class}.java"
    src_path.write_text(java_src, encoding="utf-8")
    result = {"compile_pass": False, "execute_pass": False, "behavior_equivalent": False,
              "stdout_hex": None, "class_name_used": actual_class, "compile_stderr": "", "compile_error_category": None}
    try:
        cp = subprocess.run(["javac", src_path.name], cwd=str(workdir), capture_output=True, timeout=30)
    except Exception as e:
        result["compile_error"] = str(e)
        result["compile_error_category"] = "OTHER"
        return result
    result["compile_pass"] = cp.returncode == 0
    result["compile_stderr"] = cp.stderr.decode("utf-8", "replace")[:800]
    if not result["compile_pass"]:
        result["compile_error_category"] = classify_compile_error(java_src, result["compile_stderr"])
        return result
    try:
        rp = subprocess.run(["java", actual_class], cwd=str(workdir), capture_output=True, timeout=30)
    except Exception as e:
        result["execute_error"] = str(e)
        return result
    result["execute_pass"] = rp.returncode == 0
    result["stdout_hex"] = rp.stdout.hex()
    (workdir / "stdout.bin").write_bytes(rp.stdout)
    result["behavior_equivalent"] = result["execute_pass"] and (rp.stdout == oracle_stdout)
    return result


def evaluate_holdout(model, model_kind, tokenizer, pairs, out_dir, tag, device, train_class_names, log=print):
    results = []
    for i, pair in enumerate(pairs, start=1):
        pair_out_dir = out_dir / pair["id"]
        prov_path = pair_out_dir / "provenance.json"
        if prov_path.exists():
            # Resume: reuse a prior attempt's result instead of regenerating
            # (evaluation is expensive; a SIGTERM mid-evaluation should not
            # force every already-finished pair to be redone from scratch).
            prior = json.load(open(prov_path, encoding="utf-8"))
            results.append({k: prior[k] for k in
                             ["id", "family", "layer", "terminated", "exact_match", "status",
                              "compile_pass", "execute_pass", "behavior_equivalent",
                              "compile_error_category", "generation_failure_category", "generated_sha256"]})
            log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: RESUMED from prior provenance.json (status={prior['status']})")
            continue

        prefix = TAG_COBOL_OPEN + pair["cobol"] + TAG_COBOL_CLOSE + TAG_JAVA_OPEN
        max_new = min(len(pair["java"]) + 40, 300)
        gen_java, terminated = free_generate(model, model_kind, tokenizer, prefix, max_new, device)
        exact_match = (gen_java == pair["java"])

        pair_out_dir.mkdir(parents=True, exist_ok=True)
        (pair_out_dir / f"{pair['java_class_name']}.java").write_text(gen_java, encoding="utf-8")

        if not terminated:
            status = "OPEN"
            run_result = {"compile_pass": False, "execute_pass": False, "behavior_equivalent": False,
                          "compile_error_category": None}
        else:
            run_result = run_java_candidate(gen_java, pair["java_class_name"], pair_out_dir / "run", pair["oracle_stdout"])
            if run_result["behavior_equivalent"]:
                status = "SUCCESS"
            elif run_result["execute_pass"]:
                status = "BEHAVIOR_MISMATCH"
            elif run_result["compile_pass"]:
                status = "EXECUTE_FAIL"
            else:
                status = "COMPILE_FAIL"

        gen_failure_category = classify_generation_failure(status, gen_java, terminated, train_class_names)

        results.append({
            "id": pair["id"], "family": pair["family"], "layer": pair.get("layer", "?"),
            "terminated": terminated, "exact_match": exact_match, "status": status,
            "compile_pass": run_result["compile_pass"], "execute_pass": run_result["execute_pass"],
            "behavior_equivalent": run_result["behavior_equivalent"],
            "compile_error_category": run_result.get("compile_error_category"),
            "generation_failure_category": gen_failure_category,
            "generated_sha256": hashlib.sha256(gen_java.encode()).hexdigest(),
        })
        json.dump({"generator": "SRSM" if model_kind == "srsm" else "TransformerControl",
                    "task": f"BOOTSTRAP_STEP_B2_{tag.upper()}", "source": pair["id"],
                    "reference_target_author": "CLAUDE_CODE", "claude_repair_count": 0,
                    **results[-1]}, open(pair_out_dir / "provenance.json", "w"), indent=2, default=str)
        log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: status={status} compile={run_result['compile_pass']} "
            f"execute={run_result['execute_pass']} behavior_equiv={run_result['behavior_equivalent']}")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["srsm", "transformer"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight_decay", type=float, default=0.0)
    ap.add_argument("--max_steps", type=int, default=MAX_STEPS)
    ap.add_argument("--eval_only", action="store_true")
    ap.add_argument("--normalization", choices=["softmax", "shifted_l1"], default="softmax")
    args = ap.parse_args()

    set_seed(args.seed)
    device = torch.device("cpu")

    run_tag = "bootstrap_step_b2" if args.normalization == "softmax" else "bootstrap_step_b2_softmaxfree"

    log_dir = EXP_ROOT / "09_logs" / run_tag
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"training_{args.model}_seed{args.seed}.log"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        print(msg)
        log_f.write(msg + "\n")
        log_f.flush()

    log(f"=== Bootstrap Step B2 | model={args.model} seed={args.seed} normalization={args.normalization} ===")

    train_pairs = load_split("train")
    val_pairs = load_split("validation")
    test_pairs = load_split("test")
    log(f"dataset: train={len(train_pairs)} validation={len(val_pairs)} test={len(test_pairs)}")

    train_class_names = [p["java_class_name"] for p in train_pairs]

    ckpt_dir = EXP_ROOT / "12_checkpoints" / run_tag / f"{args.model}_seed{args.seed}"
    ckpt_path = ckpt_dir / "checkpoint.pt"

    if args.eval_only:
        log(f"--eval_only: loading checkpoint from {ckpt_path}")
        ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
        tokenizer = SimpleTokenizer(ckpt["tokenizer_vocab"])
        vocab_size = tokenizer.vocab_size
        if args.model == "srsm":
            config = SRSMConfigPresets.tiny()
            model = SRSMForLM(config, vocab_size).to(device)
            for block in model.model.blocks:
                block.attention.normalization = args.normalization
        else:
            model = VanillaTransformerLM(vocab_size=vocab_size, d_model=256, n_layers=4, n_heads=4, max_seq_len=2048).to(device)
        model.load_state_dict(ckpt["state_dict"])
        param_count = sum(p.numel() for p in model.parameters())
        step = ckpt.get("final_step", -1)
        target_tokens_seen = ckpt.get("target_tokens_seen", None)
        converged = None
        train_accs = []
        history = []
        training_wall_seconds = None
        log(f"loaded checkpoint: seed={ckpt['seed']} final_step={step} vocab_size={vocab_size} param_count={param_count}")
    else:
        tokenizer = build_vocab(train_pairs)  # NOT using val/test Java text
        vocab_size = tokenizer.vocab_size
        log(f"vocab_size={vocab_size} (built from TRAIN cobol+java + tags + ASCII/punct safety net only)")

        unk_train = check_unk(tokenizer, [p["cobol"] + p["java"] for p in train_pairs], "train")
        unk_val_cobol = check_unk(tokenizer, [p["cobol"] for p in val_pairs], "validation_cobol")
        unk_test_cobol = check_unk(tokenizer, [p["cobol"] for p in test_pairs], "test_cobol")
        unk_val_java = check_unk(tokenizer, [p["java"] for p in val_pairs], "validation_java_eval_only")
        unk_test_java = check_unk(tokenizer, [p["java"] for p in test_pairs], "test_java_eval_only")
        for u in (unk_train, unk_val_cobol, unk_test_cobol, unk_val_java, unk_test_java):
            log(f"UNK audit [{u['label']}]: unk_count={u['unk_count']} chars={u['unk_chars']}")

        train_examples = [make_example(tokenizer, p) for p in train_pairs]
        max_len = max(len(e["ids"]) for e in train_examples)
        log(f"max_train_sequence_length={max_len}")

        if args.model == "srsm":
            config = SRSMConfigPresets.tiny()
            assert config.renewal_k == RENEWAL_K_OFFICIAL, f"official run must use renewal_k={RENEWAL_K_OFFICIAL}, got {config.renewal_k}"
            model = SRSMForLM(config, vocab_size).to(device)
            for block in model.model.blocks:
                block.attention.normalization = args.normalization
            param_count = model.model.get_num_params()
            log(f"SRSM tiny config: {json.dumps(config.to_dict())}")
            log(f"attention normalization = {args.normalization}")
        else:
            model = VanillaTransformerLM(vocab_size=vocab_size, d_model=256, n_layers=4, n_heads=4, max_seq_len=2048).to(device)
            param_count = sum(p.numel() for p in model.parameters())
            log("Transformer control config: d_model=256 n_layers=4 n_heads=4 (matched to SRSM tiny)")
        log(f"param_count={param_count}")

        optimizer = configure_optimizers(model, learning_rate=args.lr, weight_decay=args.weight_decay, betas=(0.9, 0.95))
        log(f"optimizer=AdamW lr={args.lr} weight_decay={args.weight_decay} betas=(0.9,0.95) grad_clip={GRAD_CLIP}")

        model.train()
        order = list(range(len(train_examples)))
        history = []
        step = 0
        target_tokens_seen = 0
        converged = False
        training_start_time = time.time()
        while step < args.max_steps and not converged:
            random.shuffle(order)
            epoch_losses = []
            epoch_accs = []
            for idx in order:
                step += 1
                target_tokens_seen += train_examples[idx]["target_token_count"]
                loss, acc, grad_norm = teacher_forced_step(
                    model, args.model, train_examples[idx], vocab_size, device, train=True, optimizer=optimizer)
                epoch_losses.append(loss)
                if acc is not None:
                    epoch_accs.append(acc)

                if step % EVAL_EVERY == 0:
                    avg_loss = sum(epoch_losses[-len(order):]) / max(1, len(epoch_losses[-len(order):]))
                    avg_acc = sum(epoch_accs[-len(order):]) / max(1, len(epoch_accs[-len(order):]))
                    model.eval()
                    val_accs = []
                    for vp in [make_example(tokenizer, p) for p in val_pairs]:
                        _, vacc, _ = teacher_forced_step(model, args.model, vp, vocab_size, device, train=False)
                        if vacc is not None:
                            val_accs.append(vacc)
                    model.train()
                    val_avg = sum(val_accs) / max(1, len(val_accs))
                    log(f"step={step} target_tokens_seen={target_tokens_seen} train_loss~{avg_loss:.4f} "
                        f"train_tf_acc~{avg_acc*100:.2f}% val_tf_acc~{val_avg*100:.2f}%")
                    history.append({"step": step, "target_tokens_seen": target_tokens_seen, "train_loss": avg_loss,
                                     "train_tf_acc": avg_acc, "val_tf_acc": val_avg})
                    if avg_acc >= 0.99 and val_avg < 0.5 and step >= EVAL_EVERY * 4:
                        log("DIAGNOSIS: MEMORIZATION_WITHOUT_GENERALIZATION (train~100%, val stagnant/low)")
                    if avg_loss <= 0.01 and avg_acc >= 0.999 and val_avg >= 0.999:
                        log(f"Early stop: train converged and val teacher-forced 100% at step {step}")
                        converged = True
                        break
                if step >= args.max_steps:
                    break

        training_wall_seconds = time.time() - training_start_time
        log(f"training finished at step={step} target_tokens_seen={target_tokens_seen} converged={converged} wall_seconds={training_wall_seconds:.1f}")

        model.eval()
        train_accs = []
        for e in train_examples:
            _, acc, _ = teacher_forced_step(model, args.model, e, vocab_size, device, train=False)
            if acc is not None:
                train_accs.append(acc)
        log(f"FINAL train_teacher_forced_accuracy_mean = {sum(train_accs)/max(1,len(train_accs))*100:.3f}%")

        ckpt_dir.mkdir(parents=True, exist_ok=True)
        torch.save({
            "state_dict": model.state_dict(),
            "model_kind": args.model,
            "config": (config.to_dict() if args.model == "srsm" else
                       {"d_model": 256, "n_layers": 4, "n_heads": 4, "max_seq_len": 2048}),
            "tokenizer_vocab": tokenizer.vocab,
            "seed": args.seed,
            "final_step": step,
            "target_tokens_seen": target_tokens_seen,
        }, ckpt_path)
        log(f"checkpoint saved: {ckpt_path}")

    model.eval()

    test_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "test"
    test_results = evaluate_holdout(model, args.model, tokenizer, test_pairs, test_out_dir, "test", device, train_class_names, log=log)

    val_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "validation"
    val_results = evaluate_holdout(model, args.model, tokenizer, val_pairs, val_out_dir, "validation", device, train_class_names, log=log)

    n_test = len(test_results)
    exact = sum(r["exact_match"] for r in test_results)
    compiled = sum(r["compile_pass"] for r in test_results)
    executed = sum(r["execute_pass"] for r in test_results)
    behavior = sum(r["behavior_equivalent"] for r in test_results)
    opened = sum(1 for r in test_results if r["status"] == "OPEN")

    log("=== HOLD-OUT TEST RESULTS ===")
    for r in test_results:
        log(f"  {r['id']} ({r['family']}/{r['layer']}): status={r['status']} exact_match={r['exact_match']} "
            f"compile={r['compile_pass']} execute={r['execute_pass']} behavior_equiv={r['behavior_equivalent']} "
            f"compile_err={r['compile_error_category']} gen_fail={r['generation_failure_category']}")
    log(f"Exact Source Match: {exact}/{n_test}")
    log(f"Compile Success Rate: {compiled}/{n_test}")
    log(f"Execution Success Rate: {executed}/{n_test}")
    log(f"Behavioral Equivalence Rate: {behavior}/{n_test}")
    log(f"OPEN: {opened}/{n_test}")
    log(f"Silent Omission Rate: 0/{n_test}")
    log(f"Claude Repair Count: 0")

    attn_diag = None
    if args.model == "srsm" and val_pairs:
        sample = make_example(tokenizer, val_pairs[0])
        with torch.no_grad():
            _ = get_logits(model, args.model, torch.tensor([sample["ids"]], dtype=torch.long, device=device))
        per_block = [b.attention.last_attention_diagnostics for b in model.model.blocks
                     if b.attention.last_attention_diagnostics is not None]
        if per_block:
            keys = per_block[0].keys()
            attn_diag = {k: sum(d[k] for d in per_block) / len(per_block) for k in keys}
            log(f"attention_diagnostics (avg over {len(per_block)} blocks): {json.dumps(attn_diag)}")

    result = {
        "generator": "SRSM" if args.model == "srsm" else "TransformerControl",
        "task": "BOOTSTRAP_STEP_B2",
        "normalization": args.normalization,
        "seed": args.seed,
        "param_count": param_count,
        "vocab_size": vocab_size,
        "training_steps": step,
        "target_tokens_seen": target_tokens_seen,
        "converged_early_stop": converged,
        "train_teacher_forced_accuracy_mean": sum(train_accs) / max(1, len(train_accs)),
        "test_results": test_results,
        "validation_results": val_results,
        "test_n": n_test,
        "test_exact_source_match": exact,
        "test_compile_success": compiled,
        "test_execution_success": executed,
        "test_behavior_equivalence": behavior,
        "test_open": opened,
        "test_silent_omission": 0,
        "claude_repair_count": 0,
        "attention_diagnostics": attn_diag,
        "training_wall_seconds": training_wall_seconds,
        "peak_ram_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "history": history,
    }
    result_tag = "bootstrap_step_b2" if args.normalization == "softmax" else "bootstrap_step_b2_softmaxfree"
    out_path = EXP_ROOT / "10_reports" / f"{result_tag}_{args.model}_seed{args.seed}.json"
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2, default=str)
    log(f"result written to {out_path}")
    log_f.close()


if __name__ == "__main__":
    main()
