#!/usr/bin/env python3
"""
Bootstrap Step B3.1: target-token-normalized CMIR re-screen.

Independent variable vs Step B3: TRAINING BUDGET, measured in cumulative
SUPERVISED TARGET TOKENS (labels != -100 summed across steps), not raw
optimizer steps. BUDGET_1X = Step B2's actual measured value (335319,
identical across all 3 architectures' seed1 runs - see
10_reports/b3_1_b2_budget_reconstruction.json). Everything else (dataset,
split, CMIR grammar/parser/canonicalizer/emitter, architecture, causality
fix, both normalization formulas, renewal_k=16, tokenizer policy, greedy
decoding) is frozen, unchanged from Step B3.

Scope note (explicit user decision, recorded here and in the final
report): intermediate checkpoints (0.25x/0.50x/0.75x) record ONLY cheap
teacher-forced metrics (train/val loss and target-token accuracy) - NOT
free-running generation, which is reserved for the final 1.0x checkpoint
only (train-10/validation-10/test-10), to keep total runtime tractable
(the full per-checkpoint free-gen spec was estimated at 6-12 hours and
the user chose the reduced-cost variant).

No Claude Code repair of generated CMIR. Every result is SRSM_FIRST_PASS
or SRSM_FAIL.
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
DATASET_ROOT = EXP_ROOT / "dataset_b3_ir"
sys.path.insert(0, str(SRSM_ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets   # noqa: E402
from model import SRSMForLM                     # noqa: E402
from tokenizer_utils import SimpleTokenizer      # noqa: E402
from optimizer import configure_optimizers        # noqa: E402
from quick_train import VanillaTransformerLM       # noqa: E402
from cmir_parser import parse as cmir_parse, parse_with_diagnostics, CMIRParseError  # noqa: E402
from cmir_to_java import emit_java, CMIREmitError                                     # noqa: E402
from bootstrap_step_b3_train import (      # noqa: E402
    TAG_COBOL_OPEN, TAG_COBOL_CLOSE, TAG_CMIR_OPEN, TAG_CMIR_CLOSE,
    GRAD_CLIP, RENEWAL_K_OFFICIAL, STMT_TAGS,
    lf, load_split, build_vocab, check_unk, make_example, get_logits,
    flatten_nodes, node_f1, opcode_accuracy, operand_accuracy,
    variable_binding_accuracy, control_structure_accuracy,
    run_java_candidate,
)

EVAL_EVERY_STEPS_FOR_LOG = 100   # console progress only, not a checkpoint
DEFAULT_LR = 1e-3
DEFAULT_WEIGHT_DECAY = 0.0
TRAIN_FREE_GEN_SAMPLE_SEED = 20260925   # predeclared fixed seed for the 10 random train pairs (section 13)
TRAIN_FREE_GEN_SAMPLE_N = 10


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def char_levenshtein(a, b):
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        ai = a[i - 1]
        for j in range(1, lb + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def token_levenshtein(a_tokens, b_tokens):
    la, lb = len(a_tokens), len(b_tokens)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a_tokens[i - 1] == b_tokens[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def longest_common_prefix_len(a, b):
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def lcs_ratio(a, b):
    """Longest common SUBSEQUENCE length / max(len(a),len(b)). O(len(a)*len(b))
    DP - fine at these string sizes (hundreds of chars)."""
    la, lb = len(a), len(b)
    if la == 0 or lb == 0:
        return 0.0
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[la][lb] / max(la, lb)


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
    n_target_tokens = int((shift_labels != -100).sum().item())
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
        return loss.item(), acc, grad_norm, n_target_tokens
    return loss.item(), acc, None, n_target_tokens


def free_generate(model, model_kind, tokenizer, prefix, max_new_tokens, device, partial_save_path=None):
    """Autoregressive greedy generation. If partial_save_path is given, the
    growing token list is checkpointed to disk every 20 new tokens and
    reloaded on entry if a prior partial run exists for the SAME prefix -
    this is a pure resumability mechanism (identical final output to an
    uninterrupted run, since generation is deterministic/greedy) added
    because a small number of long-sequence pairs (e.g. the gap=256
    long-dependency family) repeatedly exceeded an external per-invocation
    time limit during Step B3.1 and needed several retries to complete;
    without this, each retry restarted the same expensive generation from
    scratch. Does not change what is generated, only how many times it
    must be recomputed."""
    prefix_ids = tokenizer.encode(prefix)
    gen_ids = list(prefix_ids)
    start_new = 0
    if partial_save_path is not None and partial_save_path.exists():
        saved = json.loads(partial_save_path.read_text(encoding="utf-8"))
        if saved.get("prefix_len") == len(prefix_ids) and saved.get("prefix_ids") == prefix_ids:
            gen_ids = saved["gen_ids"]
            start_new = len(gen_ids) - len(prefix_ids)

    with torch.no_grad():
        for i in range(start_new, max_new_tokens):
            cur = torch.tensor([gen_ids], dtype=torch.long, device=device)
            logits, _ = get_logits(model, model_kind, cur)
            next_id = int(logits[0, -1, :].argmax().item())
            gen_ids.append(next_id)
            partial = tokenizer.decode(gen_ids[len(prefix_ids):])
            if partial.endswith(TAG_CMIR_CLOSE.strip()):
                break
            if partial_save_path is not None and (i - start_new) % 20 == 0:
                partial_save_path.write_text(json.dumps(
                    {"prefix_len": len(prefix_ids), "prefix_ids": prefix_ids, "gen_ids": gen_ids}), encoding="utf-8")
    if partial_save_path is not None and partial_save_path.exists():
        partial_save_path.unlink()
    suffix = tokenizer.decode(gen_ids[len(prefix_ids):])
    close_tag = TAG_CMIR_CLOSE.strip()
    terminated = suffix.rstrip().endswith(close_tag)
    if terminated:
        cmir = suffix[: suffix.rfind(close_tag)].rstrip("\n")
    else:
        cmir = suffix
    return cmir, terminated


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


def evaluate_pairs_free_gen(model, model_kind, tokenizer, pairs, out_dir, tag, device, train_cmir_texts, log=print):
    results = []
    for i, pair in enumerate(pairs, start=1):
        pair_out_dir = out_dir / pair["id"]
        prov_path = pair_out_dir / "provenance.json"
        if prov_path.exists():
            prior = json.load(open(prov_path, encoding="utf-8"))
            results.append(prior)
            log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: RESUMED (status={prior['status']})")
            continue

        prefix = TAG_COBOL_OPEN + pair["cobol"] + TAG_COBOL_CLOSE + TAG_CMIR_OPEN
        max_new = min(len(pair["cmir"]) + 60, 400)
        pair_out_dir.mkdir(parents=True, exist_ok=True)
        partial_save_path = pair_out_dir / ".partial_generation.json"
        gen_cmir, terminated = free_generate(model, model_kind, tokenizer, prefix, max_new, device,
                                              partial_save_path=partial_save_path)
        exact_match = (gen_cmir == pair["cmir"])

        pair_out_dir.mkdir(parents=True, exist_ok=True)
        (pair_out_dir / "generated.cmir").write_text(gen_cmir, encoding="utf-8")

        ref_ast = cmir_parse(pair["cmir"])
        model_ast, parse_error, valid_prefix_tokens, total_tokens = parse_with_diagnostics(gen_cmir)
        parse_ok = model_ast is not None

        node_f1_score = opcode_f1 = operand_f1 = varbind_f1 = ctrl_f1 = 0.0
        compile_pass = execute_pass = behavior_equivalent = False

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

        # --- edit-distance diagnostics (section 17), only meaningful for non-exact outputs ---
        ref_text = pair["cmir"]
        char_lev = char_levenshtein(gen_cmir, ref_text)
        token_lev = token_levenshtein(gen_cmir.split(), ref_text.split())
        lcp = longest_common_prefix_len(gen_cmir, ref_text)
        lcs = lcs_ratio(gen_cmir, ref_text)

        # --- grammar-prefix validity (section 18) ---
        total_toks = len(gen_cmir.split())  # coarse whitespace token count for ratio purposes
        valid_prefix_ratio = valid_prefix_tokens / max(1, total_tokens)

        # --- partial semantic-node recovery for parse failures (section 19), PARTIAL_DIAGNOSTIC only ---
        partial_opcode_recall = partial_varbind_recall = None
        if not parse_ok:
            # crude token-level scan for recognizable opcodes/VAR references in the raw text,
            # explicitly NOT a real parse - diagnostic only, never counted as success.
            gen_tokens_set = set(gen_cmir.replace("\n", " ").split())
            ref_stmt_tags = {n[0] for n in flatten_nodes(ref_ast, []) if n and n[0] in STMT_TAGS}
            found_tags = {t for t in ref_stmt_tags if t in gen_tokens_set}
            partial_opcode_recall = len(found_tags) / max(1, len(ref_stmt_tags))
            ref_vars = {n[1] for n in flatten_nodes(ref_ast, []) if n and n[0] == "VAR"}
            found_vars = {v for v in ref_vars if v in gen_tokens_set}
            partial_varbind_recall = len(found_vars) / max(1, len(ref_vars))

        row = {
            "id": pair["id"], "family": pair["family"], "layer": pair.get("layer", "?"),
            "terminated": terminated, "exact_match": exact_match, "parse_ok": parse_ok, "status": status,
            "node_f1": node_f1_score, "opcode_f1": opcode_f1, "operand_f1": operand_f1,
            "variable_binding_f1": varbind_f1, "control_structure_f1": ctrl_f1,
            "compile_pass": compile_pass, "execute_pass": execute_pass, "behavior_equivalent": behavior_equivalent,
            "failure_category": failure_category,
            "char_levenshtein": char_lev, "token_levenshtein": token_lev,
            "longest_common_prefix_chars": lcp, "lcs_ratio": lcs,
            "valid_prefix_tokens": valid_prefix_tokens, "total_tokens_generated": total_tokens,
            "valid_prefix_ratio": valid_prefix_ratio,
            "partial_diagnostic_opcode_recall": partial_opcode_recall,
            "partial_diagnostic_variable_recall": partial_varbind_recall,
            "generated_sha256": hashlib.sha256(gen_cmir.encode()).hexdigest(),
        }
        results.append(row)
        json.dump({"generator": "SRSM" if model_kind == "srsm" else "TransformerControl",
                   "task": f"BOOTSTRAP_STEP_B3_1_{tag.upper()}", "source": pair["id"],
                   "claude_repair_count": 0, **row}, open(pair_out_dir / "provenance.json", "w"), indent=2, default=str)
        log(f"  [{tag} {i}/{len(pairs)}] {pair['id']}: status={status} node_f1={node_f1_score:.3f} "
            f"valid_prefix_ratio={valid_prefix_ratio:.3f} behavior_equiv={behavior_equivalent}")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["srsm", "transformer"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--lr", type=float, default=DEFAULT_LR)
    ap.add_argument("--weight_decay", type=float, default=DEFAULT_WEIGHT_DECAY)
    ap.add_argument("--normalization", choices=["softmax", "shifted_l1"], default="softmax")
    ap.add_argument("--eval_only", action="store_true")
    args = ap.parse_args()

    set_seed(args.seed)
    device = torch.device("cpu")
    run_tag = "bootstrap_step_b3_1" if args.normalization == "softmax" else "bootstrap_step_b3_1_softmaxfree"

    budget = json.load(open(EXP_ROOT / "10_reports" / "b3_1_b2_budget_reconstruction.json"))
    BUDGET_1X = budget["supervised_target_tokens"]
    checkpoint_fracs = [0.25, 0.50, 0.75, 1.00]

    log_dir = EXP_ROOT / "09_logs" / run_tag
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"training_{args.model}_seed{args.seed}.log"
    log_f = open(log_path, "a" if args.eval_only else "w", encoding="utf-8")

    def log(msg):
        print(msg)
        log_f.write(msg + "\n")
        log_f.flush()

    log(f"=== Bootstrap Step B3.1 | model={args.model} seed={args.seed} normalization={args.normalization} ===")
    log(f"BUDGET_1X (measured B2 value, reused unchanged) = {BUDGET_1X} supervised target tokens")

    train_pairs = load_split("train")
    val_pairs = load_split("validation")
    test_pairs = load_split("test")
    log(f"dataset: train={len(train_pairs)} validation={len(val_pairs)} test={len(test_pairs)} (unchanged from Step B2/B3)")

    train_cmir_texts = [p["cmir"] for p in train_pairs]
    ckpt_dir = EXP_ROOT / "12_checkpoints" / run_tag / f"{args.model}_seed{args.seed}"
    ckpt_path = ckpt_dir / "checkpoint.pt"
    learning_curve_path = EXP_ROOT / "10_reports" / f"bootstrap_step_b3_1_learning_curve_{args.model}_{args.normalization}_seed{args.seed}.csv"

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
        cumulative_target_tokens = ckpt.get("cumulative_target_tokens", BUDGET_1X)
        step = ckpt.get("final_step", -1)
        train_accs = []
        training_wall_seconds = None
        log(f"loaded checkpoint: seed={ckpt['seed']} step={step} cumulative_target_tokens={cumulative_target_tokens} vocab_size={vocab_size}")
    else:
        tokenizer = build_vocab(train_pairs)
        vocab_size = tokenizer.vocab_size
        log(f"vocab_size={vocab_size}")
        for u in (check_unk(tokenizer, [p["cobol"] + p["cmir"] for p in train_pairs], "train"),
                  check_unk(tokenizer, [p["cobol"] for p in val_pairs], "validation_cobol"),
                  check_unk(tokenizer, [p["cobol"] for p in test_pairs], "test_cobol")):
            log(f"UNK audit [{u['label']}]: unk_count={u['unk_count']} chars={u['unk_chars']}")

        train_examples = [make_example(tokenizer, p) for p in train_pairs]
        val_examples = [make_example(tokenizer, p) for p in val_pairs]

        if args.model == "srsm":
            config = SRSMConfigPresets.tiny()
            assert config.renewal_k == RENEWAL_K_OFFICIAL
            model = SRSMForLM(config, vocab_size).to(device)
            for block in model.model.blocks:
                block.attention.normalization = args.normalization
            param_count = model.model.get_num_params()
            log(f"SRSM tiny config: {json.dumps(config.to_dict())}, normalization={args.normalization}")
        else:
            model = VanillaTransformerLM(vocab_size=vocab_size, d_model=256, n_layers=4, n_heads=4, max_seq_len=2048).to(device)
            param_count = sum(p.numel() for p in model.parameters())
            log("Transformer control config: d_model=256 n_layers=4 n_heads=4")
        log(f"param_count={param_count}")

        optimizer = configure_optimizers(model, learning_rate=args.lr, weight_decay=args.weight_decay, betas=(0.9, 0.95))
        log(f"optimizer=AdamW lr={args.lr} weight_decay={args.weight_decay} betas=(0.9,0.95) grad_clip={GRAD_CLIP}")

        learning_curve = []
        next_ckpt_idx = 0
        model.train()
        order = list(range(len(train_examples)))
        step = 0
        cumulative_target_tokens = 0
        recent_losses, recent_accs = [], []
        training_start_time = time.time()

        while cumulative_target_tokens < BUDGET_1X:
            random.shuffle(order)
            for idx in order:
                step += 1
                loss, acc, grad_norm, n_tok = teacher_forced_step(
                    model, args.model, train_examples[idx], vocab_size, device, train=True, optimizer=optimizer)
                cumulative_target_tokens += n_tok
                recent_losses.append(loss)
                if acc is not None:
                    recent_accs.append(acc)
                if len(recent_losses) > 50:
                    recent_losses.pop(0)
                if len(recent_accs) > 50:
                    recent_accs.pop(0)

                if step % EVAL_EVERY_STEPS_FOR_LOG == 0:
                    log(f"step={step} cumulative_target_tokens={cumulative_target_tokens} "
                        f"({cumulative_target_tokens/BUDGET_1X*100:.1f}% of BUDGET_1X) "
                        f"recent_loss~{sum(recent_losses)/len(recent_losses):.4f} "
                        f"recent_train_tf_acc~{(sum(recent_accs)/max(1,len(recent_accs)))*100:.2f}%")

                if next_ckpt_idx < len(checkpoint_fracs) and cumulative_target_tokens >= BUDGET_1X * checkpoint_fracs[next_ckpt_idx]:
                    frac = checkpoint_fracs[next_ckpt_idx]
                    model.eval()
                    train_losses_full, train_accs_full = [], []
                    for e in train_examples:
                        l, a, _, _ = teacher_forced_step(model, args.model, e, vocab_size, device, train=False)
                        train_losses_full.append(l)
                        if a is not None:
                            train_accs_full.append(a)
                    val_losses_full, val_accs_full = [], []
                    for e in val_examples:
                        l, a, _, _ = teacher_forced_step(model, args.model, e, vocab_size, device, train=False)
                        val_losses_full.append(l)
                        if a is not None:
                            val_accs_full.append(a)
                    model.train()
                    cp_train_loss = sum(train_losses_full) / len(train_losses_full)
                    cp_train_acc = sum(train_accs_full) / max(1, len(train_accs_full))
                    cp_val_loss = sum(val_losses_full) / len(val_losses_full)
                    cp_val_acc = sum(val_accs_full) / max(1, len(val_accs_full))
                    overshoot = cumulative_target_tokens - BUDGET_1X * frac
                    log(f"=== CHECKPOINT {frac}x === step={step} cumulative_target_tokens={cumulative_target_tokens} "
                        f"overshoot={overshoot:.0f} train_loss={cp_train_loss:.4f} train_acc={cp_train_acc*100:.2f}% "
                        f"val_loss={cp_val_loss:.4f} val_acc={cp_val_acc*100:.2f}%")
                    learning_curve.append({
                        "fraction": frac, "step": step, "cumulative_target_tokens": cumulative_target_tokens,
                        "overshoot_tokens": overshoot, "train_loss": cp_train_loss, "train_target_accuracy": cp_train_acc,
                        "val_loss": cp_val_loss, "val_target_accuracy": cp_val_acc,
                        "validation_free_gen_note": "NOT run at intermediate checkpoints (user-approved reduced scope); only at 1.00x",
                    })
                    next_ckpt_idx += 1

                if cumulative_target_tokens >= BUDGET_1X:
                    break

        training_wall_seconds = time.time() - training_start_time
        log(f"training finished at step={step} cumulative_target_tokens={cumulative_target_tokens} "
            f"(overshoot={cumulative_target_tokens - BUDGET_1X}) wall_seconds={training_wall_seconds:.1f}")

        import csv as _csv
        with open(learning_curve_path, "w", newline="", encoding="utf-8") as f:
            w = _csv.DictWriter(f, fieldnames=list(learning_curve[0].keys()))
            w.writeheader()
            for row in learning_curve:
                w.writerow(row)
        log(f"learning curve written to {learning_curve_path}")

        model.eval()
        train_accs = []
        for e in train_examples:
            _, a, _, _ = teacher_forced_step(model, args.model, e, vocab_size, device, train=False)
            if a is not None:
                train_accs.append(a)
        log(f"FINAL train_teacher_forced_accuracy_mean = {sum(train_accs)/max(1,len(train_accs))*100:.3f}%")

        ckpt_dir.mkdir(parents=True, exist_ok=True)
        torch.save({
            "state_dict": model.state_dict(), "model_kind": args.model,
            "config": (config.to_dict() if args.model == "srsm" else
                       {"d_model": 256, "n_layers": 4, "n_heads": 4, "max_seq_len": 2048}),
            "tokenizer_vocab": tokenizer.vocab, "seed": args.seed, "final_step": step,
            "cumulative_target_tokens": cumulative_target_tokens, "learning_curve": learning_curve,
        }, ckpt_path)
        log(f"checkpoint saved: {ckpt_path}")

    model.eval()

    # --- Final (1.0x) free-generation evaluation: train-10 (fixed seed), validation-10, test-10 ---
    rng = random.Random(TRAIN_FREE_GEN_SAMPLE_SEED)
    train_sample = rng.sample(train_pairs, min(TRAIN_FREE_GEN_SAMPLE_N, len(train_pairs)))
    log(f"train free-gen sample (fixed seed={TRAIN_FREE_GEN_SAMPLE_SEED}): {[p['id'] for p in train_sample]}")

    train_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "train_sample"
    train_results = evaluate_pairs_free_gen(model, args.model, tokenizer, train_sample, train_out_dir, "train", device, train_cmir_texts, log=log)

    val_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "validation"
    val_results = evaluate_pairs_free_gen(model, args.model, tokenizer, val_pairs, val_out_dir, "validation", device, train_cmir_texts, log=log)

    test_out_dir = EXP_ROOT / "05_srsm_output" / run_tag / f"{args.model}_seed{args.seed}" / "test"
    test_results = evaluate_pairs_free_gen(model, args.model, tokenizer, test_pairs, test_out_dir, "test", device, train_cmir_texts, log=log)

    def summarize(results, label):
        n = len(results)
        parse = sum(r["parse_ok"] for r in results)
        exact = sum(r["exact_match"] for r in results)
        behavior = sum(r["behavior_equivalent"] for r in results)
        mean_f1 = sum(r["node_f1"] for r in results) / max(1, n)
        log(f"{label}: n={n} parse={parse}/{n} exact={exact}/{n} behavior={behavior}/{n} mean_node_f1={mean_f1:.4f}")
        return {"n": n, "parse": parse, "exact": exact, "behavior": behavior, "mean_node_f1": mean_f1}

    train_summary = summarize(train_results, "TRAIN-SAMPLE FREE-GEN")
    val_summary = summarize(val_results, "VALIDATION FREE-GEN")
    test_summary = summarize(test_results, "TEST FREE-GEN (final, single evaluation)")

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
        "task": "BOOTSTRAP_STEP_B3_1", "normalization": args.normalization, "seed": args.seed,
        "budget_1x": BUDGET_1X, "param_count": param_count, "vocab_size": vocab_size,
        "training_steps": step, "cumulative_target_tokens": cumulative_target_tokens,
        "train_teacher_forced_accuracy_mean": sum(train_accs) / max(1, len(train_accs)) if train_accs else None,
        "train_sample_results": train_results, "validation_results": val_results, "test_results": test_results,
        "train_sample_summary": train_summary, "validation_summary": val_summary, "test_summary": test_summary,
        "claude_repair_count": 0, "attention_diagnostics": attn_diag,
        "training_wall_seconds": training_wall_seconds if not args.eval_only else None,
        "peak_ram_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    result_tag = "bootstrap_step_b3_1" if args.normalization == "softmax" else "bootstrap_step_b3_1_softmaxfree"
    out_path = EXP_ROOT / "10_reports" / f"{result_tag}_{args.model}_seed{args.seed}.json"
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2, default=str)
    log(f"result written to {out_path}")
    log_f.close()


if __name__ == "__main__":
    main()
