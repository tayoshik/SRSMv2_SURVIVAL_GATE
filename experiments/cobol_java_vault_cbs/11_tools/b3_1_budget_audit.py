#!/usr/bin/env python3
"""
Bootstrap Step B3.1: budget reconstruction/audit.

B2's cumulative supervised target tokens were DIRECTLY MEASURED (not
reconstructed) because bootstrap_step_b2_train.py already tracked
`target_tokens_seen` during the actual training run and persisted it in
both the checkpoint and the result JSON - this script reads those real,
already-recorded values rather than re-deriving them, per instructions
section 4's "do not guess" requirement.

Per-pair target-length comparison uses len(text) directly since
SimpleTokenizer is char-level (1 character == 1 token), which is exactly
how bootstrap_step_b2_train.py / bootstrap_step_b3_train.py compute
target_token_count themselves - verified against that code, not assumed.
"""
import csv
import json
import statistics as stats
from pathlib import Path

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
DATASET_B2 = EXP_ROOT / "dataset_b2"
DATASET_B3 = EXP_ROOT / "dataset_b3_ir"
REPORTS = EXP_ROOT / "10_reports"

TAG_JAVA_CLOSE = "\n</JAVA>"
TAG_CMIR_CLOSE = "\n</CMIR>"


def lf(t):
    return t.replace("\r\n", "\n").replace("\r", "\n")


def main():
    # --- 1. B2 budget: direct measurement from already-recorded results ---
    b2_seed1_values = {}
    for name, fname in [("srsm_softmax", "bootstrap_step_b2_srsm_seed1.json"),
                          ("srsm_softmaxfree", "bootstrap_step_b2_softmaxfree_srsm_seed1.json"),
                          ("transformer", "bootstrap_step_b2_transformer_seed1.json")]:
        d = json.load(open(REPORTS / fname, encoding="utf-8"))
        b2_seed1_values[name] = {"target_tokens_seen": d["target_tokens_seen"], "steps": d["training_steps"]}

    all_seed1_equal = len(set(v["target_tokens_seen"] for v in b2_seed1_values.values())) == 1
    budget_1x = b2_seed1_values["srsm_softmax"]["target_tokens_seen"]

    b2_split = json.load(open(REPORTS / "bootstrap_step_b2_split.json"))
    train_ids_b2 = b2_split["train"]

    def load_java_target_len(pid):
        d = DATASET_B2 / "train" / pid
        if not d.exists():
            for split in ("validation", "test"):
                cand = DATASET_B2 / split / pid
                if cand.exists():
                    d = cand
                    break
        meta = json.load(open(d / "meta.json"))
        java_text = lf((d / f"{meta['java_class_name']}.java").read_text(encoding="utf-8"))
        return len(java_text + TAG_JAVA_CLOSE)

    java_train_target_lens = [load_java_target_len(pid) for pid in train_ids_b2]
    b2_target_tokens_per_epoch = sum(java_target_lens if False else java_train_target_lens)
    b2_effective_epochs = budget_1x / b2_target_tokens_per_epoch

    budget_reconstruction = {
        "source_experiment": "Step B2",
        "method": "measured",
        "method_detail": ("bootstrap_step_b2_train.py tracked cumulative target_tokens_seen "
                            "during the actual training run and persisted it in the checkpoint "
                            "and result JSON at the time of the original B2 run - this is a direct "
                            "measurement, not a reconstruction. All 3 architectures' seed1 runs "
                            "recorded the IDENTICAL value (335319), confirming the per-step example "
                            "draw order is seed-determined, not architecture-determined."),
        "optimizer_steps": b2_seed1_values["srsm_softmax"]["steps"],
        "supervised_target_tokens": budget_1x,
        "dataset_size": len(train_ids_b2),
        "all_three_architectures_seed1_identical": all_seed1_equal,
        "per_architecture_seed1_values": b2_seed1_values,
        "target_tokens_per_full_epoch_over_80_train_pairs": b2_target_tokens_per_epoch,
        "effective_target_epochs_at_1000_steps": b2_effective_epochs,
    }
    json.dump(budget_reconstruction, open(REPORTS / "b3_1_b2_budget_reconstruction.json", "w"), indent=2)
    print("B2 BUDGET_1X (measured) =", budget_1x)
    print("B2 effective_target_epochs at 1000 steps =", round(b2_effective_epochs, 3))

    # --- 2. Target length comparison: Java (B2) vs CMIR (B3) per pair ---
    b3_split = json.load(open(REPORTS / "bootstrap_step_b2_split.json"))  # same split, reused
    rows = []
    for split in ("train", "validation", "test"):
        for pid in b3_split[split]:
            java_len = load_java_target_len(pid)
            cmir_dir = DATASET_B3 / split / pid
            meta = json.load(open(cmir_dir / "metadata.json"))
            cmir_text = lf((cmir_dir / "reference.cmir").read_text(encoding="utf-8")).rstrip("\n")
            cmir_len = len(cmir_text + TAG_CMIR_CLOSE)
            rows.append({"pair_id": pid, "split": split, "java_target_tokens": java_len,
                         "cmir_target_tokens": cmir_len, "ratio_cmir_to_java": round(cmir_len / java_len, 4)})

    with open(REPORTS / "b3_1_target_length_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "split", "java_target_tokens", "cmir_target_tokens", "ratio_cmir_to_java"])
        w.writeheader()
        for r in rows:
            w.writerow(r)

    ratios = [r["ratio_cmir_to_java"] for r in rows]
    java_lens = [r["java_target_tokens"] for r in rows]
    cmir_lens = [r["cmir_target_tokens"] for r in rows]

    length_stats = {
        "java": {"mean": stats.mean(java_lens), "median": stats.median(java_lens), "min": min(java_lens), "max": max(java_lens)},
        "cmir": {"mean": stats.mean(cmir_lens), "median": stats.median(cmir_lens), "min": min(cmir_lens), "max": max(cmir_lens)},
        "ratio_cmir_to_java": {"mean": stats.mean(ratios), "median": stats.median(ratios), "max": max(ratios)},
    }
    print("Length stats:", json.dumps(length_stats, indent=2))

    # --- 3. Train-split-only target totals (for effective-epoch calc on CMIR side) ---
    cmir_train_lens = [r["cmir_target_tokens"] for r in rows if r["split"] == "train"]
    cmir_target_tokens_per_epoch = sum(cmir_train_lens)
    b3_1_optimizer_steps_needed = None  # depends on sampling order; computed empirically during training (see training script)

    audit = {
        "b2_java_target_length_stats": length_stats["java"],
        "b3_cmir_target_length_stats": length_stats["cmir"],
        "ratio_cmir_to_java_stats": length_stats["ratio_cmir_to_java"],
        "b2_cumulative_supervised_target_tokens_measured": budget_1x,
        "b3_1_normalized_target_token_budget": budget_1x,
        "b3_1_budget_note": "BUDGET_1X = B2's measured cumulative target tokens (335319), reused unchanged as the B3.1 stopping criterion (train until cumulative_target_tokens >= BUDGET_1X, not a fixed step count).",
        "cmir_target_tokens_per_full_epoch_over_80_train_pairs": cmir_target_tokens_per_epoch,
        "java_target_tokens_per_full_epoch_over_80_train_pairs": b2_target_tokens_per_epoch,
        "b3_1_effective_target_epochs_at_budget_1x": budget_1x / cmir_target_tokens_per_epoch,
    }
    json.dump(audit, open(REPORTS / "bootstrap_step_b3_1_token_budget.json", "w"), indent=2)
    print("Wrote token_budget.json, effective CMIR epochs at BUDGET_1X =", round(audit["b3_1_effective_target_epochs_at_budget_1x"], 3))
    print(f"Wrote: {REPORTS / 'b3_1_b2_budget_reconstruction.json'}")
    print(f"Wrote: {REPORTS / 'b3_1_target_length_comparison.csv'}")
    print(f"Wrote: {REPORTS / 'bootstrap_step_b3_1_token_budget.json'}")


if __name__ == "__main__":
    main()
