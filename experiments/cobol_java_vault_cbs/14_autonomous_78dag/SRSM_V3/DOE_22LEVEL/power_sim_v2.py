#!/usr/bin/env python3
"""DOE-22LEVEL power simulation V2 (owner policy after 2892d67; run once). Synthetic pair outcomes only.

Same generative model as power_sim.py (u_i ~ N(0, 0.15) shared latent difficulty, e_mk ~ N(0, sd_seed) training-
seed shift), distant region only (9 levels >= 1000; the distant-region estimand is the confirmatory one).
Per seed k: d_k = mean over far levels and pairs of w_SF2 - w_T_GLOBAL (paired seeds, common latents).
Classification (STATISTICAL_ANALYSIS_PLAN.md v0.3), one comparator:
  DIRECTIONAL_CONFIRMED          t-interval (df = S - 1) LB > 0  AND  #seeds with d_k > 0 >= ceil(2S/3)
  PRACTICALLY_RELEVANT           DIRECTIONAL_CONFIRMED and pooled point >= 0.05
  DIRECTIONAL_BELOW_MES          DIRECTIONAL_CONFIRMED and pooled point < 0.05
  STRONG_PRACTICAL_CONFIRMATION  LB > 0.05 (and the direction criterion)
Grid: seeds {5, 6, 8, 10} x pairs/level {100, 200, 400} x true dAUC {0.03, 0.05, 0.08} (+ 0 for type I, added)
      x between-seed SD {0.01, 0.02, 0.04}. 2000 replicates, rng seed 20263301.
Selection rule (frozen before running): at dAUC 0.05, SD 0.02, pairs 200: the smallest seed count with
P(DIRECTIONAL_CONFIRMED) >= 0.80. Pairs change from 200 only if no seed count in the grid reaches 0.80 at 200 and
one does at 400 (then the smallest seed count at 400). If none reaches 0.80: INFEASIBLE_IN_GRID, reported.
Output: POWER_SIMULATION_RESULTS_V2.json (refuses to overwrite).
"""
import itertools
import json
import math
from pathlib import Path

import numpy as np

LEVELS_FAR = 9
SD_LATENT, AUC0, REPS = 0.15, 0.80, 2000
T975 = {4: 2.776, 5: 2.571, 7: 2.365, 9: 2.262}


def sim(rng, seeds, n, delta, sd, chunk=250):
    ds = []
    for _ in range(REPS // chunk):                                     # chunked to bound memory
        u = rng.normal(0, SD_LATENT, (chunk, 1, LEVELS_FAR, n))
        def w(a):
            e = rng.normal(0, sd, (chunk, seeds, 1, 1))
            p = np.clip(a + u + e, 0.01, 0.99)
            return (rng.random(p.shape) < p).mean(axis=(2, 3))        # [chunk, seeds]
        ds.append(w(AUC0 + delta) - w(AUC0))
    d = np.concatenate(ds)
    est = d.mean(1)
    half = T975[seeds - 1] * d.std(1, ddof=1) / math.sqrt(seeds)
    lb = est - half
    consistent = (d > 0).sum(1) >= math.ceil(2 * seeds / 3)
    dc = (lb > 0) & consistent
    return {"P(DIRECTIONAL_CONFIRMED)": float(dc.mean()),
            "P(PRACTICALLY_RELEVANT)": float((dc & (est >= 0.05)).mean()),
            "P(DIRECTIONAL_BELOW_MES)": float((dc & (est < 0.05)).mean()),
            "P(STRONG_PRACTICAL_CONFIRMATION)": float(((lb > 0.05) & consistent).mean()),
            "direction_threshold": math.ceil(2 * seeds / 3)}


def main():
    out = Path(__file__).with_name("POWER_SIMULATION_RESULTS_V2.json")
    if out.exists():
        raise SystemExit("STOP: V2 results exist (run once)")
    rng = np.random.default_rng(20263301)
    rows = []
    for seeds, n, delta, sd in itertools.product((5, 6, 8, 10), (100, 200, 400), (0.0, 0.03, 0.05, 0.08), (0.01, 0.02, 0.04)):
        rows.append({"seeds": seeds, "pairs_per_level": n, "delta": delta, "sd_seed": sd, **sim(rng, seeds, n, delta, sd)})
    key = lambda s, n: next(r for r in rows if (r["seeds"], r["pairs_per_level"], r["delta"], r["sd_seed"]) == (s, n, 0.05, 0.02))
    choice = None
    for n in (200, 400):
        ok = [s for s in (5, 6, 8, 10) if key(s, n)["P(DIRECTIONAL_CONFIRMED)"] >= 0.80]
        if ok:
            choice = {"seeds": min(ok), "pairs_per_level": n, "power": key(min(ok), n)["P(DIRECTIONAL_CONFIRMED)"]}
            break
    J = {"artifact": "DOE_22LEVEL_POWER_SIMULATION_V2", "reps": REPS, "rng_seed": 20263301, "sd_latent": SD_LATENT,
         "auc_comparator": AUC0, "far_levels": LEVELS_FAR, "rows": rows,
         "target": {"delta": 0.05, "sd_seed": 0.02, "criterion": "P(DIRECTIONAL_CONFIRMED) >= 0.80"},
         "selection": choice or "INFEASIBLE_IN_GRID"}
    out.write_text(json.dumps(J, indent=1) + "\n")
    for r in rows:
        if r["delta"] in (0.0, 0.05) and r["sd_seed"] == 0.02:
            print(r["seeds"], r["pairs_per_level"], r["delta"], round(r["P(DIRECTIONAL_CONFIRMED)"], 3), round(r["P(PRACTICALLY_RELEVANT)"], 3), round(r["P(STRONG_PRACTICAL_CONFIRMATION)"], 3))
    print("SELECTION", J["selection"])


if __name__ == "__main__":
    main()
