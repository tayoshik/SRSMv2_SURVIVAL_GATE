#!/usr/bin/env python3
"""DOE-22LEVEL power simulation (POWER_SIMULATION.md). No model is trained or evaluated: synthetic pair outcomes only.

Pair outcome w = 1[s(present) > s(missing)] for one latent twin pair, one model, one seed (ties ignored here).
P(w = 1) = clip(AUC_m(d) + u_i + e_ms, 0.01, 0.99); u_i ~ N(0, SD_LATENT) latent difficulty shared by all models
and seeds (common evaluation set), e_ms ~ N(0, sd_seed) a per-(model, seed) shift (training-seed variance).
Estimators as STATISTICAL_ANALYSIS_PLAN.md v0.2 (revised after simulation run 1, see POWER_SIMULATION.md §4):
  dfar     mean over d >= 1000 of AUC_SF2 - AUC_T_GLOBAL; CI = t interval over per-seed estimates (df = S - 1)
  psi_L    T_LOCAL breakdown = midpoint crossing of a two-breakpoint (plateau - decline - plateau) segmented fit
  psi_G    T_GLOBAL degradation point = single-breakpoint segmented fit
  D*       crossover of fitted SF2 and T_GLOBAL curves, reported only if dfar LB > 0
Usage: python power_sim.py [REPS]  -> POWER_SIMULATION_RESULTS.json
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
T975 = {2: 4.303, 4: 2.776}  # t quantiles (df = seeds - 1); scipy unavailable on this host

LEVELS = np.array([20, 40, 60, 80, 120, 160, 240, 320, 400, 500, 600, 700, 800, 900, 1000, 1050, 1100, 1150,
                   1200, 1250, 1300, 1400], float)
FAR = LEVELS >= 1000
SD_LATENT = 0.15
GRID = np.arange(20, 1401, 5, dtype=float)


def hats(knot_sets):
    """Projection matrices of continuous piecewise-linear fits for every knot set: [P, 22, 22]."""
    H = []
    for ks in knot_sets:
        X = np.column_stack([np.ones_like(LEVELS), LEVELS] + [np.clip(LEVELS - k, 0, None) for k in ks])
        H.append(X @ np.linalg.pinv(X))
    return np.array(H)


K1 = [(k,) for k in np.arange(30, 1391, 10.0)]
K2 = [(a, b) for a, b in itertools.combinations(np.arange(30, 1391, 10.0), 2)]
H1, H2 = hats(K1), hats(K2)


def best(H, ks, y):
    fit = H @ y                                        # [P, 22]
    i = int(((fit - y) ** 2).sum(1).argmin())
    return ks[i], fit[i]


def ramp(d, d0, d1, a0, a1):
    return a0 + (a1 - a0) * np.clip((d - d0) / (d1 - d0), 0, 1)


def curves(delta, tg_degrades):
    tl = ramp(LEVELS, 61, 120, 0.80, 0.50)
    tg = ramp(LEVELS, 900, 1400, 0.80, 0.70) if tg_degrades else np.full_like(LEVELS, 0.80)
    return {"T_LOCAL": tl, "T_GLOBAL": tg, "SF2": tg + ramp(LEVELS, 900, 1000, 0.0, delta)}


def one(rng, auc, n, seeds, sd_seed):
    u = rng.normal(0, SD_LATENT, (len(LEVELS), n))
    W = {}
    for m, a in auc.items():
        p = np.clip(a[None, :, None] + u[None] + rng.normal(0, sd_seed, (seeds, 1, 1)), 0.01, 0.99)
        W[m] = (rng.random(p.shape) < p).mean(axis=2)  # [seeds, levels] level means per seed
    per_seed = (W["SF2"] - W["T_GLOBAL"])[:, FAR].mean(1)
    est = float(per_seed.mean())
    half = float(T975[seeds - 1] * per_seed.std(ddof=1) / np.sqrt(seeds))
    mean = {m: w.mean(0) for m, w in W.items()}
    # T_LOCAL breakdown: two-breakpoint fit, midpoint between the fitted near plateau and the fitted far level
    (k1, k2), f = best(H2, K2, mean["T_LOCAL"])
    top, bot = f[0], f[-1]
    mid = (top + bot) / 2
    below = np.nonzero(f < mid)[0]
    if len(below) and below[0] > 0:
        j = below[0]
        psi_l = float(LEVELS[j - 1] + (mid - f[j - 1]) * (LEVELS[j] - LEVELS[j - 1]) / (f[j] - f[j - 1]))
    else:
        psi_l = float("nan")
    (psi_g,), _ = best(H1, K1, mean["T_GLOBAL"])
    _, fs = best(H1, K1, mean["SF2"])
    _, fg = best(H1, K1, mean["T_GLOBAL"])
    diff = np.interp(GRID, LEVELS, fs - fg)
    dstar = None
    if est - half > 0:
        pos = diff > 0
        for i in range(1, len(GRID)):
            if pos[i:].all() and not pos[i - 1]:
                dstar = float(GRID[i]); break
    return {"dfar": est, "lb": est - half, "psi_local": psi_l, "psi_tg": float(psi_g), "dstar": dstar}


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    rng = np.random.default_rng(20263300)
    res = {"reps": reps, "sd_latent": SD_LATENT, "scenarios": []}
    for n, seeds, sd_seed, tg_deg, delta in itertools.product((100, 200), (3, 5), (0.01, 0.02, 0.04), (False, True),
                                                              (0.0, 0.03, 0.05, 0.08, 0.10)):
        rs = [one(rng, curves(delta, tg_deg), n, seeds, sd_seed) for _ in range(reps)]
        a = lambda k: np.array([r[k] for r in rs], float)
        lb, est, pl = a("lb"), a("dfar"), a("psi_local")
        ds = [r["dstar"] for r in rs if r["dstar"] is not None]
        s = {"pairs_per_level": n, "seeds": seeds, "sd_seed": sd_seed, "t_global_degrades": tg_deg, "delta_far": delta,
             "P(LB>0)": float((lb > 0).mean()), "P(LB>0 and est>=0.05)": float(((lb > 0) & (est >= 0.05)).mean()),
             "dfar_sd": float(est.std()), "psi_local_median": float(np.nanmedian(pl)),
             "psi_local_p05_p95": [float(x) for x in np.nanpercentile(pl, [5, 95])],
             "P(D* reported)": len(ds) / reps,
             "D*_median_p05_p95": [float(x) for x in np.percentile(ds, [50, 5, 95])] if ds else None}
        if tg_deg:
            s["psi_tg_median_p05_p95"] = [float(x) for x in np.percentile(a("psi_tg"), [50, 5, 95])]
        res["scenarios"].append(s)
        print(json.dumps({k: s[k] for k in ("pairs_per_level", "seeds", "sd_seed", "t_global_degrades", "delta_far",
                                            "P(LB>0)", "P(LB>0 and est>=0.05)", "psi_local_median", "P(D* reported)")}), flush=True)
    res["truth"] = {"psi_local_midpoint": 90.5, "T_GLOBAL_degradation_onset_if_degrades": 900, "SF2_advantage_onset": 900}
    Path(__file__).with_name("POWER_SIMULATION_RESULTS.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
