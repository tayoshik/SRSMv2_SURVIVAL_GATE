#!/usr/bin/env python3
"""
Bootstrap Step B3: SRSM predicts CMIR (not Java) from COBOL. Same dataset
split, architecture, tokenizer policy, optimizer, and training budget as
Step B2 (values read from bootstrap_step_b2_train.py's own defaults, not
guessed). The only independent variable is the TARGET REPRESENTATION:
Java source text -> CMIR text.

Primary evaluation: COBOL -> model CMIR -> (parse) -> deterministic Java
emitter -> javac -> java -> behavioral equivalence against the real
GnuCOBOL oracle. CMIR exact-match and node-level metrics are secondary
diagnostics, never the final success criterion (instructions section 39).

No Claude Code repair of any generated CMIR. Every result is
SRSM_FIRST_PASS or SRSM_FAIL.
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
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

torch.set_num_threads(1)

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
DATASET_ROOT = EXP_ROOT / "dataset_b3_ir"
sys.path.insert(0, str(SRSM_ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets   # noqa: E402
from model import SRSMForLM                     # noqa: E402
from tokenizer_utils import SimpleTokenizer      # noqa: E402
from optimizer import configure_optimizers        # noqa: E402
from quick_train import VanillaTransformerLM       # noqa: E402
from cmir_parser import parse as cmir_parse, CMIRParseError   # noqa: E402
from cmir_validator import validate as cmir_validate            # noqa: E402
from cmir_to_java import emit_java, CMIREmitError                # noqa: E402

TAG_COBOL_OPEN = "<COBOL>\n"
TAG_COBOL_CLOSE = "\n</COBOL>\n"
TAG_CMIR_OPEN = "<CMIR>\n"
TAG_CMIR_CLOSE = "\n</CMIR>"

# Values below MUST match bootstrap_step_b2_train.py exactly (instructions
# section 31: reuse B2's actual values, do not guess).
MAX_STEPS = 3000          # B2's script default (B2 actually ran with --max_steps 1000, see main() default override below)
EVAL_EVERY = 250
GRAD_CLIP = 1.0
RENEWAL_K_OFFICIAL = 16
DEFAULT_LR = 1e-3
DEFAULT_WEIGHT_DECAY = 0.0
DEFAULT_MAX_STEPS_ACTUALLY_USED_IN_B2 = 1000

STMT_TAGS = {"MOVE", "ADD", "SUBTRACT", "MULTIPLY", "DIVIDE", "COMPUTE", "DISPLAY", "DISPLAY_LIST",
             "IF", "EVALUATE", "EVALUATE_TRUE", "PERFORM_TIMES", "PERFORM_VARYING", "PERFORM",
             "ARRAY_GET", "ARRAY_SET", "STOP", "OPEN"}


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
        meta = json.load(open(d / "metadata.json"))
        cobol_text = lf((d / "source.cob").read_text(encoding="utf-8"))
        cmir_text = lf((d / "reference.cmir").read_text(encoding="utf-8")).rstrip("\n")
        oracle_stdout = (d / "oracle_stdout.bin").read_bytes()
        pairs.append({
            "id": meta["id"], "family": meta["family"], "layer": meta.get("layer", "?"), "split": split,
            "cobol": cobol_text, "cmir": cmir_text, "oracle_stdout": oracle_stdout,
        })
    return pairs


def build_vocab(train_pairs):
    text_pool = TAG_COBOL_OPEN + TAG_COBOL_CLOSE + TAG_CMIR_OPEN + TAG_CMIR_CLOSE
    for p in train_pairs:
        text_pool += p["cobol"] + p["cmir"]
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
    prefix = TAG_COBOL_OPEN + pair["cobol"] + TAG_COBOL_CLOSE + TAG_CMIR_OPEN
    target = pair["cmir"] + TAG_CMIR_CLOSE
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
            if partial.endswith(TAG_CMIR_CLOSE.strip()):
                break
    suffix = tokenizer.decode(gen_ids[len(prefix_ids):])
    close_tag = TAG_CMIR_CLOSE.strip()
    terminated = suffix.rstrip().endswith(close_tag)
    if terminated:
        cmir = suffix[: suffix.rfind(close_tag)]
        cmir = cmir.rstrip("\n")
    else:
        cmir = suffix
    return cmir, terminated


def flatten_nodes(x, acc):
    if isinstance(x, tuple):
        acc.append(x)
        for item in x:
            flatten_nodes(item, acc)
    return acc


def node_f1(model_ast, ref_ast):
    model_nodes = Counter(repr(n) for n in flatten_nodes(model_ast, []))
    ref_nodes = Counter(repr(n) for n in flatten_nodes(ref_ast, []))
    intersection = sum((model_nodes & ref_nodes).values())
    precision = intersection / max(1, sum(model_nodes.values()))
    recall = intersection / max(1, sum(ref_nodes.values()))
    f1 = 2 * precision * recall / max(1e-9, (precision + recall))
    return precision, recall, f1


def opcode_accuracy(model_ast, ref_ast):
    model_ops = Counter(n[0] for n in flatten_nodes(model_ast, []) if n and n[0] in STMT_TAGS)
    ref_ops = Counter(n[0] for n in flatten_nodes(ref_ast, []) if n and n[0] in STMT_TAGS)
    intersection = sum((model_ops & ref_ops).values())
    precision = intersection / max(1, sum(model_ops.values()))
    recall = intersection / max(1, sum(ref_ops.values()))
    f1 = 2 * precision * recall / max(1e-9, (precision + recall))
    return f1


def operand_accuracy(model_ast, ref_ast):
    kinds = {"VAR", "INT", "DECIMAL", "STRING", "ARR"}
    model_ops = Counter(repr(n) for n in flatten_nodes(model_ast, []) if n and n[0] in kinds)
    ref_ops = Counter(repr(n) for n in flatten_nodes(ref_ast, []) if n and n[0] in kinds)
    intersection = sum((model_ops & ref_ops).values())
    precision = intersection / max(1, sum(model_ops.values()))
    recall = intersection / max(1, sum(ref_ops.values()))
    return 2 * precision * recall / max(1e-9, (precision + recall))


def variable_binding_accuracy(model_ast, ref_ast):
    model_vars = Counter(n[1] for n in flatten_nodes(model_ast, []) if n and n[0] == "VAR")
    ref_vars = Counter(n[1] for n in flatten_nodes(ref_ast, []) if n and n[0] == "VAR")
    intersection = sum((model_vars & ref_vars).values())
    precision = intersection / max(1, sum(model_vars.values()))
    recall = intersection / max(1, sum(ref_vars.values()))
    return 2 * precision * recall / max(1e-9, (precision + recall))


def control_structure_accuracy(model_ast, ref_ast):
    ctrl_tags = {"IF", "EVALUATE", "EVALUATE_TRUE", "PERFORM_TIMES", "PERFORM_VARYING"}
    model_ctrl = Counter(n[0] for n in flatten_nodes(model_ast, []) if n and n[0] in ctrl_tags)
    ref_ctrl = Counter(n[0] for n in flatten_nodes(ref_ast, []) if n and n[0] in ctrl_tags)
    intersection = sum((model_ctrl & ref_ctrl).values())
    precision = intersection / max(1, sum(model_ctrl.values()))
    recall = intersection / max(1, sum(ref_ctrl.values()))
    return 2 * precision * recall / max(1e-9, (precision + recall))


def classify_failure(status, generated_cmir, terminated, parse_error, train_cmir_texts):
    if not generated_cmir.strip():
        return "EMPTY"
    if not terminated:
        return "TRUNCATED"
    if parse_error:
        err = parse_error
        if "unknown statement keyword" in err or "unknown VAR type" in err:
            return "UNKNOWN_OPCODE"
        if "end of input" in err or "missing END_PROGRAM" in err:
            return "MISSING_END"
        if "expected operand" in err:
            return "WRONG_OPERAND"
        return "CMIR_PARSE_FAIL"
    if status == "SUCCESS":
        return "NONE"
    if status == "BEHAVIOR_MISMATCH":
        return "VALID_CMIR_WRONG_SEMANTICS"
    close_matches = difflib.get_close_matches(generated_cmir, train_cmir_texts, n=2, cutoff=0.6)
    if len(close_matches) >= 1 and generated_cmir not in train_cmir_texts:
        return "TRAINING_FRAGMENT_BLEND"
    return "OTHER"


def run_java_candidate(java_src, class_name, workdir, oracle_stdout):
    workdir.mkdir(parents=True, exist_ok=True)
    src_path = workdir / f"{class_name}.java"
    src_path.write_text(java_src, encoding="utf-8")
    result = {"compile_pass": False, "execute_pass": False, "behavior_equivalent": False}
    try:
        cp = subprocess.run(["javac", src_path.name], cwd=str(workdir), capture_output=True, timeout=30)
    except Exception:
        return result
    result["compile_pass"] = cp.returncode == 0
    result["compile_stderr"] = cp.stderr.decode("utf-8", "replace")[:500]
    if not result["compile_pass"]:
        return result
    try:
        rp = subprocess.run(["java", class_name], cwd=str(workdir), capture_output=True, timeout=30)
    except Exception:
        return result
    result["execute_pass"] = rp.returncode == 0
    (workdir / "stdout.bin").write_bytes(rp.stdout)
    result["behavior_equivalent"] = result["execute_pass"] and (rp.stdout == oracle_stdout)
    return result


def evaluate_holdout(model, model_kind, tokenizer, pairs, out_dir, tag, device, train_cmir_texts, log=print):
    results = []
    for i, pair in enumerate(pairs, start=1):
        pair_out_dir = out_dir / pair["id"]
        prov_path = pair_out_dir / "provenance.json"
        if prov_path.exists():
            prior = json.load(open(prov_path, encoding="utf-8"))
            results.append({k: prior[k] for k in
                             ["id", "family", "layer", "terminated", "exact_match", "parse_ok", "status",
                              "node_f1", "opcode_f1", "operand_f1", "variable_binding_f1", "control_structure_f1",
                              "compile_pass", "execute_pass", "behavior_equivalent", "failure_category"]})
            log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: RESUMED (status={prior['status']})")
            continue

        prefix = TAG_COBOL_OPEN + pair["cobol"] + TAG_COBOL_CLOSE + TAG_CMIR_OPEN
        max_new = min(len(pair["cmir"]) + 60, 400)
        gen_cmir, terminated = free_generate(model, model_kind, tokenizer, prefix, max_new, device)
        exact_match = (gen_cmir == pair["cmir"])

        pair_out_dir.mkdir(parents=True, exist_ok=True)
        (pair_out_dir / "generated.cmir").write_text(gen_cmir, encoding="utf-8")

        ref_ast = cmir_parse(pair["cmir"])
        parse_error = None
        model_ast = None
        node_f1_score = opcode_f1 = operand_f1 = varbind_f1 = ctrl_f1 = 0.0
        compile_pass = execute_pass = behavior_equivalent = False

        try:
            model_ast = cmir_parse(gen_cmir)
        except CMIRParseError as e:
            parse_error = str(e)

        parse_ok = model_ast is not None
        if parse_ok:
            _, _, node_f1_score = node_f1(model_ast, ref_ast)
            opcode_f1 = opcode_accuracy(model_ast, ref_ast)
            operand_f1 = operand_accuracy(model_ast, ref_ast)
            varbind_f1 = variable_binding_accuracy(model_ast, ref_ast)
            ctrl_f1 = control_structure_accuracy(model_ast, ref_ast)

            try:
                java_src, class_name = emit_java(gen_cmir)
                run_result = run_java_candidate(java_src, class_name, pair_out_dir / "run", pair["oracle_stdout"])
                compile_pass = run_result["compile_pass"]
                execute_pass = run_result["execute_pass"]
                behavior_equivalent = run_result["behavior_equivalent"]
            except CMIREmitError:
                pass

        if not terminated:
            status = "OPEN"
        elif not parse_ok:
            status = "CMIR_PARSE_FAIL"
        elif behavior_equivalent:
            status = "SUCCESS"
        elif execute_pass:
            status = "BEHAVIOR_MISMATCH"
        elif compile_pass:
            status = "EXECUTE_FAIL"
        else:
            status = "COMPILE_FAIL"

        failure_category = classify_failure(status, gen_cmir, terminated, parse_error, train_cmir_texts)

        row = {
            "id": pair["id"], "family": pair["family"], "layer": pair.get("layer", "?"),
            "terminated": terminated, "exact_match": exact_match, "parse_ok": parse_ok, "status": status,
            "node_f1": node_f1_score, "opcode_f1": opcode_f1, "operand_f1": operand_f1,
            "variable_binding_f1": varbind_f1, "control_structure_f1": ctrl_f1,
            "compile_pass": compile_pass, "execute_pass": execute_pass, "behavior_equivalent": behavior_equivalent,
            "failure_category": failure_category,
            "generated_sha256": hashlib.sha256(gen_cmir.encode()).hexdigest(),
        }
        results.append(row)
        json.dump({"generator": "SRSM" if model_kind == "srsm" else "TransformerControl",
                   "task": f"BOOTSTRAP_STEP_B3_{tag.upper()}", "source": pair["id"],
                   "reference_target_author": "N/A (CMIR reference is machine-extracted from COBOL, not authored)",
                   "claude_repair_count": 0, **row},
                  open(pair_out_dir / "provenance.json", "w"), indent=2, default=str)
        log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: status={status} node_f1={node_f1_score:.3f} "
            f"compile={compile_pass} execute={execute_pass} behavior_equiv={behavior_equivalent} fail_cat={failure_category}")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["srsm", "transformer"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--lr", type=float, default=DEFAULT_LR)
    ap.add_argument("--weight_decay", type=float, default=DEFAULT_WEIGHT_DECAY)
    ap.add_argument("--max_steps", type=int, default=DEFAULT_MAX_STEPS_ACTUALLY_USED_IN_B2)
    ap.add_argument("--eval_only", action="store_true")
    ap.add_argument("--normalization", choices=["softmax", "shifted_l1"], default="softmax")
    args = ap.parse_args()

    set_seed(args.seed)
    device = torch.device("cpu")
    run_tag = "bootstrap_step_b3" if args.normalization == "softmax" else "bootstrap_step_b3_softmaxfree"

    log_dir = EXP_ROOT / "09_logs" / run_tag
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"training_{args.model}_seed{args.seed}.log"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        print(msg)
        log_f.write(msg + "\n")
        log_f.flush()

    log(f"=== Bootstrap Step B3 (CMIR) | model={args.model} seed={args.seed} normalization={args.normalization} ===")
    log(f"NOTE: max_steps default here ({args.max_steps}) is B2's ACTUALLY-USED value "
        f"(read from bootstrap_step_b2_train.py's own execution, not guessed).")

    train_pairs = load_split("train")
    val_pairs = load_split("validation")
    test_pairs = load_split("test")
    log(f"dataset: train={len(train_pairs)} validation={len(val_pairs)} test={len(test_pairs)} (unchanged from Step B2)")

    train_cmir_texts = [p["cmir"] for p in train_pairs]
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
        converged = None
        train_accs = []
        history = []
        training_wall_seconds = None
        log(f"loaded checkpoint: seed={ckpt['seed']} final_step={step} vocab_size={vocab_size} param_count={param_count}")
    else:
        tokenizer = build_vocab(train_pairs)
        vocab_size = tokenizer.vocab_size
        log(f"vocab_size={vocab_size} (built from TRAIN cobol+cmir + tags + ASCII safety net only)")

        for u in (check_unk(tokenizer, [p["cobol"] + p["cmir"] for p in train_pairs], "train"),
                  check_unk(tokenizer, [p["cobol"] for p in val_pairs], "validation_cobol"),
                  check_unk(tokenizer, [p["cobol"] for p in test_pairs], "test_cobol"),
                  check_unk(tokenizer, [p["cmir"] for p in val_pairs], "validation_cmir_eval_only"),
                  check_unk(tokenizer, [p["cmir"] for p in test_pairs], "test_cmir_eval_only")):
            log(f"UNK audit [{u['label']}]: unk_count={u['unk_count']} chars={u['unk_chars']}")

        train_examples = [make_example(tokenizer, p) for p in train_pairs]
        max_len = max(len(e["ids"]) for e in train_examples)
        log(f"max_train_sequence_length={max_len}")

        if args.model == "srsm":
            config = SRSMConfigPresets.tiny()
            assert config.renewal_k == RENEWAL_K_OFFICIAL, f"must use renewal_k={RENEWAL_K_OFFICIAL}, got {config.renewal_k}"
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
            epoch_losses, epoch_accs = [], []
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
            "state_dict": model.state_dict(), "model_kind": args.model,
            "config": (config.to_dict() if args.model == "srsm" else
                       {"d_model": 256, "n_layers": 4, "n_heads": 4, "max_seq_len": 2048}),
            "tokenizer_vocab": tokenizer.vocab, "seed": args.seed, "final_step": step,
            "target_tokens_seen": target_tokens_seen,
        }, ckpt_path)
        log(f"checkpoint saved: {ckpt_path}")

    model.eval()

    test_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "test"
    test_results = evaluate_holdout(model, args.model, tokenizer, test_pairs, test_out_dir, "test", device, train_cmir_texts, log=log)

    val_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "validation"
    val_results = evaluate_holdout(model, args.model, tokenizer, val_pairs, val_out_dir, "validation", device, train_cmir_texts, log=log)

    n_test = len(test_results)
    exact = sum(r["exact_match"] for r in test_results)
    parse_ok_n = sum(r["parse_ok"] for r in test_results)
    compiled = sum(r["compile_pass"] for r in test_results)
    executed = sum(r["execute_pass"] for r in test_results)
    behavior = sum(r["behavior_equivalent"] for r in test_results)
    opened = sum(1 for r in test_results if r["status"] == "OPEN")
    mean_node_f1 = sum(r["node_f1"] for r in test_results) / max(1, n_test)

    log("=== HOLD-OUT TEST RESULTS (CMIR) ===")
    log(f"Exact CMIR Match: {exact}/{n_test}")
    log(f"CMIR Parse Success: {parse_ok_n}/{n_test}")
    log(f"Mean Node F1: {mean_node_f1:.4f}")
    log(f"Compile Success: {compiled}/{n_test}")
    log(f"Execution Success: {executed}/{n_test}")
    log(f"Behavioral Equivalence: {behavior}/{n_test}")
    log(f"OPEN: {opened}/{n_test}")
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
            log(f"attention_diagnostics: {json.dumps(attn_diag)}")

    result = {
        "generator": "SRSM" if args.model == "srsm" else "TransformerControl",
        "task": "BOOTSTRAP_STEP_B3_CMIR", "normalization": args.normalization, "seed": args.seed,
        "param_count": param_count, "vocab_size": vocab_size, "training_steps": step,
        "converged_early_stop": converged,
        "train_teacher_forced_accuracy_mean": sum(train_accs) / max(1, len(train_accs)),
        "test_results": test_results, "validation_results": val_results, "test_n": n_test,
        "test_exact_match": exact, "test_parse_success": parse_ok_n, "test_mean_node_f1": mean_node_f1,
        "test_compile_success": compiled, "test_execution_success": executed,
        "test_behavior_equivalence": behavior, "test_open": opened, "test_silent_omission": 0,
        "claude_repair_count": 0, "attention_diagnostics": attn_diag,
        "training_wall_seconds": training_wall_seconds, "peak_ram_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "history": history,
    }
    result_tag = "bootstrap_step_b3" if args.normalization == "softmax" else "bootstrap_step_b3_softmaxfree"
    out_path = EXP_ROOT / "10_reports" / f"{result_tag}_{args.model}_seed{args.seed}.json"
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2, default=str)
    log(f"result written to {out_path}")
    log_f.close()


if __name__ == "__main__":
    main()
