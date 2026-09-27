#!/usr/bin/env python3
"""Ad-hoc root-cause investigation (Section 10/28 discipline: audit
infrastructure/data correlation BEFORE assuming architecture weakness).

Reconstructs the exact epoch-0 train smoke_set (same seed/filter as
n28_train_structured.py main()) and correlates each example's index with
its epoch-0 loss (parsed from the training log) to see whether high loss
concentrates in specific decision/construct-family/program categories,
rather than being uniformly "hard examples."
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n28_train_structured import load_corpus  # noqa: E402
import random

LOG_PATH = "/tmp/n28_clean_train.log"


def main():
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    max_len_env = 1500
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    smoke_set = examples[:581]

    losses_by_idx = {}
    with open(LOG_PATH) as f:
        for line in f:
            m = re.match(r"  epoch=0 ex=(\d+) loss=([\d.]+)", line)
            if m:
                losses_by_idx[int(m.group(1))] = float(m.group(2))
            if line.startswith("epoch=0 mean_loss"):
                break

    rows = []
    for i, ex in enumerate(smoke_set):
        if i not in losses_by_idx:
            continue
        rows.append({
            "idx": i, "loss": losses_by_idx[i], "decision": ex.get("decision"),
            "construct_family": ex.get("construct_family"), "operation": ex.get("operation"),
            "source_path": ex.get("source_path"), "open_reason": ex.get("open_reason"),
            "example_id": ex.get("example_id"),
        })

    rows.sort(key=lambda r: -r["loss"])
    print("=== TOP 20 HIGHEST-LOSS EXAMPLES (epoch 0) ===")
    for r in rows[:20]:
        print(r)

    print("\n=== mean loss by decision ===")
    by_decision = {}
    for r in rows:
        by_decision.setdefault(r["decision"], []).append(r["loss"])
    for k, v in by_decision.items():
        print(k, "n=", len(v), "mean=", sum(v)/len(v), "max=", max(v))

    print("\n=== mean loss by construct_family ===")
    by_fam = {}
    for r in rows:
        by_fam.setdefault(r["construct_family"], []).append(r["loss"])
    for k, v in sorted(by_fam.items(), key=lambda kv: -sum(kv[1])/len(kv[1])):
        print(k, "n=", len(v), "mean=", round(sum(v)/len(v), 4), "max=", round(max(v), 4))

    print("\n=== mean loss by source_path ===")
    by_prog = {}
    for r in rows:
        by_prog.setdefault(r["source_path"], []).append(r["loss"])
    for k, v in sorted(by_prog.items(), key=lambda kv: -sum(kv[1])/len(kv[1])):
        print(k, "n=", len(v), "mean=", round(sum(v)/len(v), 4), "max=", round(max(v), 4))

    high = [r for r in rows if r["loss"] > 1.0]
    print(f"\n=== {len(high)}/{len(rows)} examples with loss > 1.0 ===")
    by_fam_high = {}
    for r in high:
        by_fam_high[r["construct_family"]] = by_fam_high.get(r["construct_family"], 0) + 1
    print("high-loss construct_family counts:", by_fam_high)
    by_decision_high = {}
    for r in high:
        by_decision_high[r["decision"]] = by_decision_high.get(r["decision"], 0) + 1
    print("high-loss decision counts:", by_decision_high)


if __name__ == "__main__":
    main()
