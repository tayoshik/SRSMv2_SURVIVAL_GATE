#!/usr/bin/env python3
"""DOE-N1 hostile review B: survival criteria for the surviving far-evidence candidate (HOSTILE_REVIEW_A.md §7),
frozen before any B result.

Candidate: far x no-contradiction (informative R2 cells N1-06, N1-14) + far-region threshold-free detection.
  C1 original test   Δprimary(SF2 − T_GLOBAL_PM) > 0 in N1-06 and in N1-14
  C2 original test   far-region (all B=1 cells) ΔAUC(SF2 − T_GLOBAL_PM), 95% CI lower bound > 0
  C3 fresh corpus    direction kept for SF2 vs T_GLOBAL and SF2 vs T_GLOBAL_PM: Δprimary > 0 in N1-06 and N1-14,
                     far ΔAUC point estimate > 0
  C4 paired seed S2  (original test) Δprimary(SF2_S2 − T_GLOBAL_S2) > 0 in N1-06 and N1-14, far ΔAUC > 0
  context            T_LOCAL far AUC (must stay near chance: far evidence required)
Verdict: C1 or C2 fail -> PARAMETER_MATCH_CONFOUNDED; C3 or C4 fail -> NICHE_NOT_SUPPORTED;
all pass -> DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE; otherwise PENDING (missing results).
Usage: python b_analysis.py [--gate-b1]   (from DOE_N1/; --gate-b1 exits 3 if C1/C2 fail, for run_b.sh)
Fix 2026-10-18 (serialisation only, criteria unchanged): numpy bools cast to bool; the first run crashed
in json.dumps after writing its results file (see HOSTILE_B/DEVIATIONS.md).
"""
import json
import sys
from pathlib import Path

import numpy as np

N1 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hostile_a import I, REGIONS, auc, p_open  # noqa: E402

DIRS = {"orig": [N1 / "RESULTS", N1 / "HOSTILE_B" / "RESULTS"], "fresh": [N1 / "FRESH1" / "RESULTS"]}
CELLS = ("N1-06", "N1-14")
FAR = REGIONS["far_all_B1"]
B_BOOT, SEED = 2000, 20261017


def scores(corpus, arm):
    for d in DIRS[corpus]:
        p = d / f"N1_{arm}_test_scores.jsonl"
        if p.exists():
            return {r["scenario_id"]: r for r in map(json.loads, open(p))}
    return None


def prim(S, cell):
    rows = [r for r in S.values() if r["cell"] == cell]
    return sum(r["pred"] == r["label"] for r in rows) / len(rows)


def far_auc(S, ids):
    return auc([1 - p_open(S[i]) for i in ids if S[i]["label"] != I], [1 - p_open(S[i]) for i in ids if S[i]["label"] == I])


def compare(corpus, a, b, rng):
    Sa, Sb = scores(corpus, a), scores(corpus, b)
    if Sa is None or Sb is None:
        return None
    out = {f"d_{c}": prim(Sa, c) - prim(Sb, c) for c in CELLS}
    by_cell = {}
    for sid, r in Sa.items():
        if r["cell"] in FAR:
            by_cell.setdefault(r["cell"], []).append(sid)
    ids = [i for c in by_cell for i in by_cell[c]]
    out["far_dAUC"] = far_auc(Sa, ids) - far_auc(Sb, ids)
    vals = []
    for _ in range(B_BOOT):
        bi = [by_cell[c][j] for c in by_cell for j in rng.integers(0, len(by_cell[c]), len(by_cell[c]))]
        vals.append(far_auc(Sa, bi) - far_auc(Sb, bi))
    out["far_dAUC_ci"] = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]
    return out


def main():
    rng = np.random.default_rng(SEED)
    res = {"artifact": "DOE_N1_HOSTILE_B", "rule": "HOSTILE_REVIEW_A.md §7 (frozen before any B result)"}
    res["orig_SF2_vs_T_GLOBAL_PM"] = compare("orig", "SF2", "T_GLOBAL_PM", rng)
    res["fresh_SF2_vs_T_GLOBAL"] = compare("fresh", "SF2", "T_GLOBAL", rng)
    res["fresh_SF2_vs_T_GLOBAL_PM"] = compare("fresh", "SF2", "T_GLOBAL_PM", rng)
    res["orig_S2_SF2_vs_T_GLOBAL"] = compare("orig", "SF2_S2", "T_GLOBAL_S2", rng)
    res["fresh_S2_SF2_vs_T_GLOBAL"] = compare("fresh", "SF2_S2", "T_GLOBAL_S2", rng)  # reported, not a criterion
    for corpus in ("orig", "fresh"):
        S = scores(corpus, "T_LOCAL")
        if S is not None:
            ids = [i for i, r in S.items() if r["cell"] in FAR]
            res[f"{corpus}_T_LOCAL_far_auc"] = far_auc(S, ids)

    def dir_ok(x, ci=False):
        if x is None:
            return None
        cells_ok = all(x[f"d_{c}"] > 0 for c in CELLS)
        return bool(cells_ok and ((x["far_dAUC_ci"][0] > 0) if ci else (x["far_dAUC"] > 0)))
    o = res["orig_SF2_vs_T_GLOBAL_PM"]
    c1 = None if o is None else bool(all(o[f"d_{c}"] > 0 for c in CELLS))
    c2 = None if o is None else bool(o["far_dAUC_ci"][0] > 0)
    f1, f2 = dir_ok(res["fresh_SF2_vs_T_GLOBAL"]), dir_ok(res["fresh_SF2_vs_T_GLOBAL_PM"])
    c3 = None if (f1 is None or f2 is None) else (f1 and f2)
    c4 = dir_ok(res["orig_S2_SF2_vs_T_GLOBAL"])
    res["criteria"] = {"C1": c1, "C2": c2, "C3": c3, "C4": c4}
    if c1 is False or c2 is False:
        v = "PARAMETER_MATCH_CONFOUNDED"
    elif c3 is False or c4 is False:
        v = "NICHE_NOT_SUPPORTED"
    elif all(x is True for x in (c1, c2, c3, c4)):
        v = "DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE"
    else:
        v = "PENDING"
    res["verdict"] = v
    (Path(__file__).resolve().parent / "HOSTILE_B_RESULTS.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({"criteria": res["criteria"], "verdict": v}))
    if "--gate-b1" in sys.argv and (c1 is False or c2 is False):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
