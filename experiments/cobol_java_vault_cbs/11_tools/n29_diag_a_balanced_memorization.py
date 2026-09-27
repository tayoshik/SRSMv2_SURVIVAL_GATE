#!/usr/bin/env python3
"""N29-DIAG-A - Tiny Balanced Memorization Test (Supplemental Instruction
Section 6).

Question: can the CURRENT architecture memorize a tiny, perfectly
balanced decision problem at all? This is a capacity/implementation
sanity check, NOT a generalization test - if this fails, the collapse
is almost certainly an implementation/representation problem, not
"needs more data." If it succeeds, the earlier collapse is more likely
a training-dynamics/loss/data-distribution issue specific to the
imbalanced regime.

Uses 12 ACCEPT + 12 OPEN + 12 CORRECT (fixed seed, real verified
examples only - the expanded N26 corpus, D024, has 117 CORRECT and 29
OPEN in train, so 12-of-each is available without needing "all
available" fallback). Trains for many epochs on this tiny set (pure
memorization, not meant to generalize - never evaluated on held-out
data). Reuses n28_train_structured.py's UNCHANGED training_step
(unweighted, matching Diagnostic A's intent to test capacity, not any
particular loss-engineering fix).
"""
import json
import random
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402
from n28_train_structured import load_corpus, build_vocab, training_step  # noqa: E402
from n29_structured_eval import evaluate_split  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_DIAG_A_result.json"
MAX_LEN = 1500  # matches every other experiment's proven-safe cap (SRSMConfigPresets.tiny()'s position-embedding table does not support longer sequences)
N_PER_CLASS = 12
N_EPOCHS = 60  # many epochs - pure memorization test, not meant to generalize


def main():
    torch.manual_seed(20260927)
    examples = load_corpus()
    train_examples = [e for e in examples if e.get("split") == "train" and len(e["rendered_input"]) <= MAX_LEN]

    rng = random.Random(20260927)
    by_decision = {"ACCEPT": [], "OPEN": [], "CORRECT": []}
    for e in train_examples:
        if e.get("decision") in by_decision:
            by_decision[e["decision"]].append(e)
    for k in by_decision:
        rng.shuffle(by_decision[k])

    counts_available = {k: len(v) for k, v in by_decision.items()}
    print(f"available (train, <={MAX_LEN} chars): {counts_available}", flush=True)
    balanced_set = []
    actual_counts = {}
    for k, pool in by_decision.items():
        n = min(N_PER_CLASS, len(pool))
        actual_counts[k] = n
        balanced_set.extend(pool[:n])
    rng.shuffle(balanced_set)
    print(f"balanced_set_size={len(balanced_set)} actual_counts={actual_counts} "
          f"(requested {N_PER_CLASS} per class)", flush=True)

    tokenizer = build_vocab([ex["rendered_input"] for ex in balanced_set])
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    epoch_losses = []
    for epoch in range(N_EPOCHS):
        losses = []
        for ex in balanced_set:
            loss = training_step(model, optimizer, tokenizer, ex, max_len=MAX_LEN)
            if loss is not None:
                losses.append(loss)
        mean_loss = sum(losses) / len(losses) if losses else None
        epoch_losses.append(mean_loss)
        if epoch % 10 == 0 or epoch == N_EPOCHS - 1:
            print(f"epoch={epoch} mean_loss={mean_loss}", flush=True)

    model.eval()
    train_result = evaluate_split(model, tokenizer, balanced_set, MAX_LEN)

    result = {
        "node": "N29-DIAG-A", "experiment_id": "N29-DIAG-A",
        "purpose": "capacity/implementation sanity check - NOT a generalization test",
        "requested_per_class": N_PER_CLASS, "actual_counts": actual_counts,
        "balanced_set_size": len(balanced_set), "epochs": N_EPOCHS,
        "epoch_losses_every_10": epoch_losses[::10] + [epoch_losses[-1]],
        "final_epoch_loss": epoch_losses[-1],
        "memorization_result": {
            "decision_accuracy": train_result["field_accuracy"]["decision"],
            "false_accept_rate": train_result["false_accept_rate"],
            "false_accept_count": train_result["false_accept_count"],
            "known_incorrect_count": train_result["known_incorrect_count"],
            "open_recall": train_result["open_recall"],
            "open_tp": train_result["open_tp"], "open_fn": train_result["open_fn"],
            "decision_confusion_matrix": train_result["decision_confusion_matrix"],
        },
        "interpretation": (
            "PASS (architecture has at least local capacity)" if train_result["field_accuracy"]["decision"] > 0.9
            else "FAIL (suspect implementation/representation/task-formulation - Branch D of Section 12)"
        ),
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
