#!/usr/bin/env python3
"""DOE-22LEVEL power V2b — REPORTING ONLY (owner, after 87466d7): power vs T_GLOBAL, vs T_GLOBAL_PM and joint.
Does NOT revisit the frozen configuration (6 seeds, 224 pairs / level, MES 0.05, 4 / 6 direction criterion).

Model as power_sim_v2.py, with three arms sharing the latent difficulty u_i and the SF2 seed shifts:
SF2 (AUC 0.80 + delta), T_GLOBAL and T_GLOBAL_PM (both 0.80, independent seed shifts).
DIRECTIONAL_CONFIRMED vs a comparator: per-seed t-interval LB > 0 and >= 4 / 6 per-seed differences > 0.
Joint = both comparators confirmed in the same replicate (as SAP v0.3 requires).
Grid: pairs {200 (as simulated for selection), 224 (actual design)} x delta {0, 0.03, 0.05, 0.08} x SD {0.01, 0.02, 0.04};
6 seeds; 2000 replicates; rng 20263302. Output POWER_SIMULATION_RESULTS_V2B_JOINT.json (refuses to overwrite).
"""
import itertools
import json
import math
from pathlib import Path

import numpy as np

S, FAR, SD_LATENT, AUC0, REPS, T975 = 6, 9, 0.15, 0.80, 2000, 2.571


def confirmed(d):
    est = d.mean(1)
    lb = est - T975 * d.std(1, ddof=1) / math.sqrt(S)
    return (lb > 0) & ((d > 0).sum(1) >= 4), est


def run(rng, n, delta, sd, chunk=250):
    out = {"tg": [], "pm": [], "joint": [], "tg_rel": [], "pm_rel": [], "joint_rel": []}
    for _ in range(REPS // chunk):
        u = rng.normal(0, SD_LATENT, (chunk, 1, FAR, n))
        def w(a):
            p = np.clip(a + u + rng.normal(0, sd, (chunk, S, 1, 1)), 0.01, 0.99)
            return (rng.random(p.shape) < p).mean(axis=(2, 3))
        sf2, tg, pm = w(AUC0 + delta), w(AUC0), w(AUC0)
        c1, e1 = confirmed(sf2 - tg)
        c2, e2 = confirmed(sf2 - pm)
        out["tg"].append(c1); out["pm"].append(c2); out["joint"].append(c1 & c2)
        out["tg_rel"].append(c1 & (e1 >= 0.05)); out["pm_rel"].append(c2 & (e2 >= 0.05))
        out["joint_rel"].append(c1 & c2 & (e1 >= 0.05) & (e2 >= 0.05))
    return {k: float(np.concatenate(v).mean()) for k, v in out.items()}


def main():
    out = Path(__file__).with_name("POWER_SIMULATION_RESULTS_V2B_JOINT.json")
    if out.exists():
        raise SystemExit("STOP: exists (run once)")
    rng = np.random.default_rng(20263302)
    rows = []
    for n, delta, sd in itertools.product((200, 224), (0.0, 0.03, 0.05, 0.08), (0.01, 0.02, 0.04)):
        r = run(rng, n, delta, sd)
        rows.append({"seeds": S, "pairs_per_level": n, "delta": delta, "sd_seed": sd,
                     "P(DC vs T_GLOBAL)": r["tg"], "P(DC vs T_GLOBAL_PM)": r["pm"], "P(DC joint)": r["joint"],
                     "P(PRACTICALLY_RELEVANT joint)": r["joint_rel"]})
        print(json.dumps(rows[-1]), flush=True)
    out.write_text(json.dumps({"artifact": "DOE_22LEVEL_POWER_V2B_JOINT", "reporting_only": True, "reps": REPS,
                               "rng_seed": 20263302, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
