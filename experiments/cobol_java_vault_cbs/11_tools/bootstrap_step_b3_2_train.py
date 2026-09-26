#!/usr/bin/env python3
"""
Bootstrap Step B3.2: scheduled-sampling CMIR re-screen.

Independent variable vs Step B3.1: TRAINING PROCEDURE only. Everything
B3.1 froze stays frozen here too (dataset, split, CMIR grammar/parser/
canonicalizer/emitter, architecture, causality fix, both attention
normalization formulas, renewal_k=16, tokenizer policy, greedy decoding,
BUDGET_1X=335319 measured supervised target tokens, checkpoint fractions,
reduced free-gen scope). The only change is *how* each training step's
loss is computed.

Motivation (from Step B3.1's finding): all 3 architectures reached
85-90% teacher-forced accuracy yet free-running greedy generation failed
to produce a parseable CMIR string on 9/10 or 10/10 TRAINING pairs (pairs
the model was optimized on, not held out) - a teacher-forced/free-running
generation-stability gap (exposure bias), not evidence of insufficient
training exposure (B3.1 already ruled that out). Scheduled sampling
(Bengio et al. 2015) is the standard mitigation: expose the model to its
OWN predictions in the training input, not just ground truth, so it
learns to recover from its own small errors instead of only ever seeing
a perfect history.

IMPORTANT - approximation, disclosed, not hidden: true sequential
scheduled sampling requires an autoregressive rollout during training
(re-predicting each token from the model's own previous output, one step
at a time). That is computationally infeasible here - Step B3.1 already
established that a single free-generation call can take minutes to tens
of minutes because of SRSM's expensive causal_reference FFT, and a full
per-example rollout during training would multiply every single training
step by the sequence length (up to ~400 steps). This script instead uses
a cheaper, single-extra-forward-pass approximation ("single-step noisy
teacher forcing"):

  1. A no-grad forward pass on the TRUE input sequence produces
     next-token predictions for every position.
  2. Independently, for each *target* position (i.e. each CMIR token,
     never the COBOL prompt), with probability corrupt_prob(step) the
     ground-truth input token is replaced with the model's OWN predicted
     token from step 1 (computed from the true, uncorrupted context at
     that position - not from a partially-corrupted context).
  3. A second forward+backward pass runs on this corrupted input,
     computing the loss against the ORIGINAL, uncorrupted labels.

This exposes the model to individual self-generated tokens standing in
its own history, teaching it to still predict the correct next token
despite a locally wrong context - the specific skill exposure bias
otherwise never trains. It does NOT simulate compounding multi-step
error accumulation within a single sequence (each corrupted position's
substitute token still comes from the TRUE context, not a chain of prior
corruptions) - a real, disclosed limitation relative to true scheduled
sampling, accepted here as the compute-appropriate first attempt.

corrupt_prob(step) = SS_PROB_MAX * (cumulative_target_tokens / BUDGET_1X),
linearly ramped from 0 at the start of training to SS_PROB_MAX at the
1.0x budget checkpoint, capped at SS_PROB_MAX. SS_PROB_MAX=0.15 is a
single, undtuned, disclosed choice (typical scheduled-sampling literature
range 0.1-0.3), not selected or adjusted after seeing results.

Every other line of code (dataset loading, eval, free-generation,
diagnostics, checkpointing, output paths) is reused unchanged, imported
directly from bootstrap_step_b3_1_train.py / bootstrap_step_b3_train.py,
to guarantee any difference in outcome vs B3.1 is attributable only to
the training-procedure change, not to any incidental reimplementation.

No Claude Code repair of generated CMIR. Every result is SRSM_FIRST_PASS
or SRSM_FAIL.
"""
import argparse
import json
import random
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

torch.set_num_threads(1)

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
sys.path.insert(0, str(SRSM_ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets   # noqa: E402
from model import SRSMForLM                     # noqa: E402
from tokenizer_utils import SimpleTokenizer      # noqa: E402
from optimizer import configure_optimizers        # noqa: E402
from quick_train import VanillaTransformerLM       # noqa: E402
from bootstrap_step_b3_train import (      # noqa: E402
    GRAD_CLIP, RENEWAL_K_OFFICIAL,
    load_split, build_vocab, check_unk, make_example, get_logits,
)
from bootstrap_step_b3_1_train import (    # noqa: E402
    set_seed, teacher_forced_step, evaluate_pairs_free_gen,
    DEFAULT_LR, DEFAULT_WEIGHT_DECAY, TRAIN_FREE_GEN_SAMPLE_SEED, TRAIN_FREE_GEN_SAMPLE_N,
    EVAL_EVERY_STEPS_FOR_LOG,
)

SS_PROB_MAX = 0.15   # scheduled-sampling ceiling probability, undtuned, disclosed choice


def scheduled_sampling_step(model, model_kind, example, vocab_size, device, optimizer, corrupt_prob):
    """One training step using single-step noisy teacher forcing (see
    module docstring). If corrupt_prob==0 this is byte-for-byte identical
    to bootstrap_step_b3_1_train.teacher_forced_step's train=True path
    (verified: with corrupt_prob=0 no position is ever corrupted, so
    model_input == input_ids and only one forward pass actually
    contributes gradient - the no-grad pass is skipped entirely)."""
    ids = example["ids"]
    input_ids = torch.tensor([ids], dtype=torch.long, device=device)
    labels = input_ids.clone()
    target_start = example["target_start"]
    labels[:, :target_start] = -100
    seq_len = input_ids.shape[1]

    optimizer.zero_grad()

    model_input = input_ids
    n_corrupted = 0
    if corrupt_prob > 0 and seq_len > target_start:
        with torch.no_grad():
            logits_pass1, _ = get_logits(model, model_kind, input_ids)
            preds_pass1 = logits_pass1.argmax(dim=-1)
        corrupted_ids = input_ids.clone()
        for t in range(target_start, seq_len):
            if random.random() < corrupt_prob:
                corrupted_ids[0, t] = preds_pass1[0, t - 1]
                n_corrupted += 1
        if n_corrupted > 0:
            model_input = corrupted_ids

    logits, stats = get_logits(model, model_kind, model_input)
    shift_logits = logits[:, :-1, :]
    shift_labels = labels[:, 1:]
    n_target_tokens = int((shift_labels != -100).sum().item())
    loss = F.cross_entropy(shift_logits.reshape(-1, vocab_size), shift_labels.reshape(-1), ignore_index=-100)

    with torch.no_grad():
        pred = shift_logits.argmax(dim=-1)
        mask = shift_labels != -100
        acc = (pred[mask] == shift_labels[mask]).float().mean().item() if mask.any() else None

    loss.backward()
    grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP).item()
    optimizer.step()
    return loss.item(), acc, grad_norm, n_target_tokens, n_corrupted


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
    run_tag = "bootstrap_step_b3_2" if args.normalization == "softmax" else "bootstrap_step_b3_2_softmaxfree"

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

    log(f"=== Bootstrap Step B3.2 (scheduled sampling) | model={args.model} seed={args.seed} normalization={args.normalization} ===")
    log(f"BUDGET_1X (reused unchanged from B3.1, measured B2 value) = {BUDGET_1X} supervised target tokens")
    log(f"SS_PROB_MAX={SS_PROB_MAX} (linear ramp 0 -> SS_PROB_MAX over training, single-step noisy-teacher-forcing approximation, see module docstring)")

    train_pairs = load_split("train")
    val_pairs = load_split("validation")
    test_pairs = load_split("test")
    log(f"dataset: train={len(train_pairs)} validation={len(val_pairs)} test={len(test_pairs)} (unchanged from Step B2/B3/B3.1)")

    train_cmir_texts = [p["cmir"] for p in train_pairs]
    ckpt_dir = EXP_ROOT / "12_checkpoints" / run_tag / f"{args.model}_seed{args.seed}"
    ckpt_path = ckpt_dir / "checkpoint.pt"
    learning_curve_path = EXP_ROOT / "10_reports" / f"bootstrap_step_b3_2_learning_curve_{args.model}_{args.normalization}_seed{args.seed}.csv"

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
        total_corrupted_tokens = 0
        recent_losses, recent_accs = [], []
        training_start_time = time.time()

        while cumulative_target_tokens < BUDGET_1X:
            random.shuffle(order)
            for idx in order:
                step += 1
                corrupt_prob = SS_PROB_MAX * min(1.0, cumulative_target_tokens / BUDGET_1X)
                loss, acc, grad_norm, n_tok, n_corrupted = scheduled_sampling_step(
                    model, args.model, train_examples[idx], vocab_size, device, optimizer, corrupt_prob)
                cumulative_target_tokens += n_tok
                total_corrupted_tokens += n_corrupted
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
                        f"corrupt_prob={corrupt_prob:.4f} total_corrupted_tokens={total_corrupted_tokens} "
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
                        f"overshoot={overshoot:.0f} corrupt_prob={corrupt_prob:.4f} "
                        f"train_loss={cp_train_loss:.4f} train_acc={cp_train_acc*100:.2f}% "
                        f"val_loss={cp_val_loss:.4f} val_acc={cp_val_acc*100:.2f}%")
                    learning_curve.append({
                        "fraction": frac, "step": step, "cumulative_target_tokens": cumulative_target_tokens,
                        "overshoot_tokens": overshoot, "corrupt_prob": corrupt_prob,
                        "total_corrupted_tokens": total_corrupted_tokens,
                        "train_loss": cp_train_loss, "train_target_accuracy": cp_train_acc,
                        "val_loss": cp_val_loss, "val_target_accuracy": cp_val_acc,
                        "validation_free_gen_note": "NOT run at intermediate checkpoints (same reduced scope as B3.1); only at 1.00x",
                    })
                    next_ckpt_idx += 1

                if cumulative_target_tokens >= BUDGET_1X:
                    break

        training_wall_seconds = time.time() - training_start_time
        log(f"training finished at step={step} cumulative_target_tokens={cumulative_target_tokens} "
            f"(overshoot={cumulative_target_tokens - BUDGET_1X}) total_corrupted_tokens={total_corrupted_tokens} "
            f"wall_seconds={training_wall_seconds:.1f}")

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
            "ss_prob_max": SS_PROB_MAX, "total_corrupted_tokens": total_corrupted_tokens,
        }, ckpt_path)
        log(f"checkpoint saved: {ckpt_path}")

    model.eval()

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
        "task": "BOOTSTRAP_STEP_B3_2", "normalization": args.normalization, "seed": args.seed,
        "ss_prob_max": SS_PROB_MAX,
        "budget_1x": BUDGET_1X, "param_count": param_count, "vocab_size": vocab_size,
        "training_steps": step, "cumulative_target_tokens": cumulative_target_tokens,
        "train_teacher_forced_accuracy_mean": sum(train_accs) / max(1, len(train_accs)) if train_accs else None,
        "train_sample_results": train_results, "validation_results": val_results, "test_results": test_results,
        "train_sample_summary": train_summary, "validation_summary": val_summary, "test_summary": test_summary,
        "claude_repair_count": 0, "attention_diagnostics": attn_diag,
        "training_wall_seconds": training_wall_seconds if not args.eval_only else None,
        "peak_ram_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    result_tag = "bootstrap_step_b3_2" if args.normalization == "softmax" else "bootstrap_step_b3_2_softmaxfree"
    out_path = EXP_ROOT / "10_reports" / f"{result_tag}_{args.model}_seed{args.seed}.json"
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2, default=str)
    log(f"result written to {out_path}")
    log_f.close()


if __name__ == "__main__":
    main()
