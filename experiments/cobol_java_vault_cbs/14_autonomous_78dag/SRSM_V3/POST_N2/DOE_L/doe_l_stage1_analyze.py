#!/usr/bin/env python3
"""DOE-L Stage-1 analysis (T_GLOBAL sentinel, 8 Resolution-IV cells, seed 20263001). Mechanical; run once after all 8
cells are trained and evaluated on DEV_VAL. Uses only doe_l_gate.py (frozen). No TEST / FAM5 involved.
Output: STAGE1_RESULTS.json = per-cell classification and metrics, main effects of A-D on far pair-AUC (Res IV: clear
of 2FIs) with the three 2FI chains (AB=CD, AC=BD, AD=BC) reported only, the two selected protocols for Stage 2,
and the preregistered rescue ranking (used only if rescue is triggered).
Usage: python doe_l_stage1_analyze.py
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doe_l_gate as G  # noqa: E402

P = json.load(open(HERE / "TRAINING_PROTOCOLS.json", encoding="utf-8"))
SEED = P["seeds"]["stage1_sentinel"]
CELLS = [p for p, v in P["protocols"].items() if v["fraction"].startswith("screening")]


def main():
    out = HERE / "STAGE1_RESULTS.json"
    if out.exists():
        raise SystemExit("STOP: STAGE1_RESULTS.json exists (runs once)")
    res = {p: G.result(f"T_GLOBAL_s{SEED}_{p}") for p in CELLS}
    X = np.array([[P["protocols"][p]["coded"][f] for f in "ABCD"] for p in CELLS], float)
    y = np.array([res[p]["pair_auc_far"] for p in CELLS])
    main_eff = {f: float(2 * X[:, i] @ y / len(y)) for i, f in enumerate("ABCD")}          # high - low
    chains = {"AB=CD": float(2 * (X[:, 0] * X[:, 1]) @ y / len(y)), "AC=BD": float(2 * (X[:, 0] * X[:, 2]) @ y / len(y)),
              "AD=BC": float(2 * (X[:, 0] * X[:, 3]) @ y / len(y))}
    sel = G.stage1_select(res)
    rescue, info = G.rescue_rank(res, P["protocols"])
    J = {"artifact": "DOE_L_STAGE1_RESULTS", "arch": "T_GLOBAL", "seed": SEED, "cells": res,
         "main_effects_pair_auc_far": main_eff, "two_factor_chains_reported_only": chains,
         "n_learnable": sum(r["class"] == "LEARNABLE" for r in res.values()),
         "selected_for_stage2": sel, "rescue_ranking_preregistered": {"top4": rescue, **info},
         "note": "learnability screening only; not an architecture comparison"}
    out.write_text(json.dumps(J, indent=1) + "\n")
    print(json.dumps({"selected_for_stage2": sel, "n_learnable": J["n_learnable"]}))


if __name__ == "__main__":
    main()
