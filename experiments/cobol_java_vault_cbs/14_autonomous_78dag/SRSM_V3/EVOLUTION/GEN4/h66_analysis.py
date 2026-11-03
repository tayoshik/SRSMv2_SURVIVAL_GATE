#!/usr/bin/env python3
"""H66 analysis (H66 card sections 2-3). Inference only; per-run definitions are the h74_analysis functions, pointed at RESULTS_H66.
Usage (WSL venv): python h66_analysis.py          -> GEN4/RESULTS_H66/H66_ANALYSIS.json (refuses overwrite)
                  python h66_analysis.py --check  -> read the 12,000-update baseline and test branch(), write nothing"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import torch

import h74_analysis as A

RES12 = A.RES
RES = A.HERE / "RESULTS_H66"
OUT = RES / "H66_ANALYSIS.json"
CELLS = ["D1", "D3", "D5"]
SEEDS = [1, 2, 3, 4, 5]


def baseline():
    runs = json.loads((A.OUT).read_text())["runs"]
    return {c: {r["seed"]: r["primary"]["class"] for r in runs[c]} for c in CELLS}


def branch(k24):
    if k24 >= 10:
        return "B1", "BUDGET_TRUNCATION_SIGNAL"
    if k24 >= 6:
        return "B2", "PARTIAL_BUDGET_EFFECT"
    return "B3", "NO_BUDGET_EFFECT_SIGNAL"


def pairing(c, s):
    a = json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"][:24]
    b = json.loads((RES12 / f"H68_{c}_s{s}.json").read_text())["curve"]
    assert [x["step"] for x in a] == [x["step"] for x in b]
    return max(abs(x["far_auc"] - y["far_auc"]) for x, y in zip(a, b))


def learned_by(curve, step):
    return any(c["step"] <= step and c["far_auc"] >= 0.65 and c["far_max_pred_share"] < 0.90 for c in curve)


def main():
    base = baseline()
    k12 = sum(v == "LEARNABLE" for c in CELLS for v in base[c].values())
    assert k12 == 4, k12
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in (5, 6, 9, 10)] == ["B3", "B2", "B2", "B1"]
        print("CHECK OK", base, flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in CELLS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    torch.set_num_threads(6)
    A.RES = RES
    runs = {c: [A.analyse(c, s) for s in SEEDS] for c in CELLS}
    kc = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in runs.items()}
    k24 = sum(kc.values())
    bc, bl = branch(k24)
    flags = [["CELL_MAJORITY_AT_24K", c] for c in CELLS if kc[c] >= 4]
    flags += [["LEARNED_RUN_LOST", c, r["seed"]] for c in CELLS for r in runs[c] if base[c][r["seed"]] == "LEARNABLE" and r["primary"]["class"] != "LEARNABLE"]
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H66_BUDGET_CARD.md", "runs": runs, "summary": {c: A.summary(rs) for c, rs in runs.items()},
           "k12_of_15": k12, "k24_of_15": k24, "k24_by_cell": kc, "class_at_12k": base, "branch": bc, "label": bl, "flags": flags,
           "pairing_max_abs_auc_diff": {f"{c}_s{s}": pairing(c, s) for c in CELLS for s in SEEDS},
           "cumulative_learnable_ckpt": {str(t): sum(learned_by(v, t) for v in curves.values()) for t in range(1000, 24001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H66/H68_{c}_s{s}.pt": A.GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, kc, flush=True)


if __name__ == "__main__":
    main()
