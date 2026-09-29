#!/usr/bin/env python3
"""DOE-3R Step 3 - 6-cell screening design (Factor A: engine variant x
Factor B: context budget). Reuses n29_safe01_train.py's training_step
and n29_safe01_eval.py's evaluate_safety UNCHANGED (imported, not
duplicated) - the ONLY things that vary per cell are the attention
engine and renewal_k/window_size, per D068's pre-registration.

Per-cell checkpoint/resume (same pattern as n29_safe01_train.py) so a
WSL VM restart mid-run does not lose progress, per this trial's
established robustness discipline.
"""
import json
import random
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_train_structured import load_corpus, build_vocab, GRAD_CLIP  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import training_step, MAX_LEN, N_SMOKE  # noqa: E402
from n29_safe01_eval import evaluate_safety  # noqa: E402
from n29_transformer_control_attention import FixedWindowCausalAttention  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_SRSM_RESIDUAL")
CKPT_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/12_checkpoints/doe3r")
OUT = DOE_ROOT / "03_RUNS" / "DOE3R_screening_result.json"

SPLIT_SEED = 20260927
N_EPOCHS = 5
CKPT_SAVE_EVERY = 50

ENGINES = ["SRSM_FIXED_SOFTMAX", "SRSM_FIXED_SOFTMAXFREE", "TRANSFORMER_CONTROL"]
BUDGETS = [16, 32]


def build_model(engine, renewal_k, vocab_size):
    config = SRSMConfigPresets.tiny()
    config.renewal_k = renewal_k
    model = SafetyGatedSRSM(config, vocab_size)
    if engine == "SRSM_FIXED_SOFTMAX":
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
    elif engine == "SRSM_FIXED_SOFTMAXFREE":
        for block in model.structured.model.blocks:
            block.attention.normalization = "shifted_l1"
    elif engine == "TRANSFORMER_CONTROL":
        for block in model.structured.model.blocks:
            block.attention = FixedWindowCausalAttention(
                d_model=config.d_model, n_heads=config.n_heads,
                window_size=renewal_k, dropout=config.dropout)
    else:
        raise ValueError(engine)
    return model, config


def run_cell(engine, renewal_k, smoke_set, tokenizer, val_examples, test_examples):
    cell_id = f"{engine}_k{renewal_k}"
    ckpt_path = CKPT_ROOT / cell_id / "checkpoint.pt"
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)

    torch.manual_seed(20260927)
    model, config = build_model(engine, renewal_k, tokenizer.vocab_size)
    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    losses = []
    epoch_losses = []
    skipped = 0
    start_epoch, start_i = 0, 0

    if ckpt_path.exists():
        ckpt = torch.load(ckpt_path, map_location="cpu")
        if ckpt.get("smoke_set_size") == len(smoke_set) and ckpt.get("max_len") == MAX_LEN:
            model.load_state_dict(ckpt["model_state"])
            optimizer.load_state_dict(ckpt["optimizer_state"])
            losses = ckpt["completed_epoch_losses"]
            start_epoch = ckpt["epoch"]
            start_i = ckpt["next_i"]
            epoch_losses = ckpt.get("in_progress_epoch_losses", [])
            print(f"[{cell_id}] RESUMED epoch={start_epoch} next_i={start_i}", flush=True)

    if start_epoch < N_EPOCHS:
        for epoch in range(start_epoch, N_EPOCHS):
            for i, ex in enumerate(smoke_set):
                if epoch == start_epoch and i < start_i:
                    continue
                loss = training_step(model, optimizer, tokenizer, ex, max_len=MAX_LEN)
                if loss is None:
                    skipped += 1
                    continue
                epoch_losses.append(loss)
                if (i + 1) % CKPT_SAVE_EVERY == 0:
                    torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                                "epoch": epoch, "next_i": i + 1, "completed_epoch_losses": losses,
                                "in_progress_epoch_losses": epoch_losses,
                                "smoke_set_size": len(smoke_set), "max_len": MAX_LEN}, ckpt_path)
            losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
            print(f"[{cell_id}] epoch={epoch} mean_loss={losses[-1]}", flush=True)
            epoch_losses = []
            start_i = 0
            torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                        "epoch": epoch + 1, "next_i": 0, "completed_epoch_losses": losses,
                        "smoke_set_size": len(smoke_set), "max_len": MAX_LEN}, ckpt_path)

    model.eval()
    val_result = evaluate_safety(model, tokenizer, val_examples, MAX_LEN)
    test_result = evaluate_safety(model, tokenizer, test_examples, MAX_LEN)

    return {
        "cell_id": cell_id, "engine": engine, "renewal_k": renewal_k,
        "epoch_mean_losses": losses, "skipped_examples": skipped,
        "validation": val_result, "test": test_result,
    }


def main():
    all_examples = load_corpus()
    train_examples = [e for e in all_examples if e.get("split") == "train"]
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(train_examples)
    within_len = [e for e in train_examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = within_len[:N_SMOKE]
    tokenizer = build_vocab([ex["rendered_input"] for ex in smoke_set])
    print(f"DOE-3R: smoke_set={len(smoke_set)} vocab_size={tokenizer.vocab_size}", flush=True)

    val_examples = [e for e in all_examples if e.get("split") == "validation"]
    test_examples = [e for e in all_examples if e.get("split") == "test"]

    results_path = DOE_ROOT / "03_RUNS" / "DOE3R_screening_result.json"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    cells = {}
    if results_path.exists():
        prior = json.load(open(results_path))
        cells = {c["cell_id"]: c for c in prior.get("cells", [])}
        print(f"resuming with {len(cells)} cells already complete", flush=True)

    t0 = time.time()
    for engine in ENGINES:
        for k in BUDGETS:
            cell_id = f"{engine}_k{k}"
            if cell_id in cells:
                print(f"[{cell_id}] already complete, skipping", flush=True)
                continue
            print(f"=== starting cell {cell_id} ===", flush=True)
            cell_result = run_cell(engine, k, smoke_set, tokenizer, val_examples, test_examples)
            cells[cell_id] = cell_result
            out = {"node": "DOE-3R-SCREENING", "n_cells_total": len(ENGINES) * len(BUDGETS),
                   "n_cells_complete": len(cells), "cells": list(cells.values()),
                   "elapsed_seconds": time.time() - t0}
            json.dump(out, open(results_path, "w", encoding="utf-8"), indent=2)
            print(f"[{cell_id}] DONE. val_FAR={cell_result['validation']['false_accept_rate']} "
                  f"test_FAR={cell_result['test']['false_accept_rate']}", flush=True)

    print("ALL CELLS COMPLETE. wrote:", results_path, flush=True)


if __name__ == "__main__":
    main()
