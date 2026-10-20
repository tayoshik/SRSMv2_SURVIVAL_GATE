#!/usr/bin/env python3
"""N1 / hostile-B addendum (zero-compute, found while drafting DOE-N2): global '?'-count shortcut for the far
completeness endpoint. Reports the count-only classifier AUC, and SF2 vs comparator AUC inside the only
count-matched stratum (3 '?' outside the query: F0 items whose non-decisive verb is redacted vs F1 items).
Paired bootstrap stratified by cell (2000, seed 20261020). Frozen verdicts are not changed."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; N1 = H.parent
sys.path.insert(0, str(H)); from hostile_a import auc, p_open, I, REGIONS
FAR = set(REGIONS["far_all_B1"])
def load(p): return {r["scenario_id"]: r for r in map(json.loads, open(p, encoding="utf-8"))}
def run(data, sa, sb):
    D, A, B = load(data), load(sa), load(sb)
    q = {k: v["rendered_input"].count("?") - 1 for k, v in D.items()}
    ids = [k for k in D if D[k]["cell"] in FAR]
    shortcut = auc([-q[k] for k in ids if D[k]["label"] != I], [-q[k] for k in ids if D[k]["label"] == I])
    st = [k for k in ids if q[k] == 3]
    cells = {}
    for k in st: cells.setdefault(D[k]["cell"], []).append(k)
    def d(sel):
        f = lambda S: auc([1 - p_open(S[k]) for k in sel if D[k]["label"] != I], [1 - p_open(S[k]) for k in sel if D[k]["label"] == I])
        return f(A) - f(B), f(A), f(B)
    base = d(st); rng = np.random.default_rng(20261020); bs = []
    for _ in range(2000):
        sel = [cells[c][j] for c in cells for j in rng.integers(0, len(cells[c]), len(cells[c]))]
        bs.append(d(sel)[0])
    return {"qcount_only_auc_far": shortcut, "matched_stratum_n": len(st), "auc_a": base[1], "auc_b": base[2],
            "d_auc": base[0], "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
R = N1 / "RESULTS"; BR = N1 / "HOSTILE_B" / "RESULTS"; FR = N1 / "FRESH1" / "RESULTS"
cases = {"orig_seed1_SF2_vs_T_GLOBAL": (N1 / "DATA/N1_test.jsonl", R / "N1_SF2_test_scores.jsonl", R / "N1_T_GLOBAL_test_scores.jsonl"),
         "orig_SF2_vs_T_GLOBAL_PM": (N1 / "DATA/N1_test.jsonl", R / "N1_SF2_test_scores.jsonl", BR / "N1_T_GLOBAL_PM_test_scores.jsonl"),
         "orig_seed2_SF2_vs_T_GLOBAL": (N1 / "DATA/N1_test.jsonl", BR / "N1_SF2_S2_test_scores.jsonl", BR / "N1_T_GLOBAL_S2_test_scores.jsonl"),
         "fresh_seed1_SF2_vs_T_GLOBAL": (N1 / "FRESH1/DATA/N1_test.jsonl", FR / "N1_SF2_test_scores.jsonl", FR / "N1_T_GLOBAL_test_scores.jsonl"),
         "fresh_seed2_SF2_vs_T_GLOBAL": (N1 / "FRESH1/DATA/N1_test.jsonl", FR / "N1_SF2_S2_test_scores.jsonl", FR / "N1_T_GLOBAL_S2_test_scores.jsonl"),
         "orig_T_LOCAL_vs_T_GLOBAL": (N1 / "DATA/N1_test.jsonl", R / "N1_T_LOCAL_test_scores.jsonl", R / "N1_T_GLOBAL_test_scores.jsonl")}
out = {k: run(*v) for k, v in cases.items()}
(N1 / "HOSTILE_B" / "QCOUNT_ADDENDUM.json").write_text(json.dumps(out, indent=1) + "\n")
for k, v in out.items(): print(k, {kk: (round(vv, 3) if isinstance(vv, float) else ([round(x, 3) for x in vv] if isinstance(vv, list) else vv)) for kk, vv in v.items()})
