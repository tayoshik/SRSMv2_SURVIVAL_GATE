#!/usr/bin/env python3
"""Survival Gate pair-axis analysis (frozen with the SG07 preregistration).

Inputs: a frozen pair dataset and the six score files (S*/T* x seeds 20260927/28/29).
Metric (identical to H-DOM22 T05-T08): pairwise ranking accuracy, win = s(neg) > s(pos), tie 0.5.
Delta = acc_SRSM - acc_Transformer (positive favours SRSM). delta_margin = 0.05.

Primary (gating) analysis = TEST split, unit = one independent base mutation pair:
  1. screening seed 20260927: paired bootstrap over units (B 10000, seed 20261006, frozen
     h_dom22_metrics functions), bootstrap sign p vs margin, Holm across the Survival-Gate pair
     family {T07X, T06X, T10X} (axes not yet run enter with p = 1, i.e. Bonferroni until all
     three exist), classification with h_dom22_metrics.classify;
  2. replication: seeds 20260928 and 20260929 point estimates must exceed +margin (SRSM) or be
     below -margin (Transformer) - the frozen H-DOM22 seed_policy;
  3. dominant-program rule: for EVERY seed, Delta with the dominant test program (most units;
     ties alphabetical) removed must keep the claimed sign (>0 for SRSM_WIN, <0 for
     TRANSFORMER_WIN); otherwise the win is reported as PROGRAM_CONCENTRATION_DEPENDENT.
Reported, not gating: leave-one-program-out for every program and seed; program-cluster
bootstrap (resample programs; low cluster count); validation-split secondary corroboration.

Usage: python sg07_analyze.py AXIS DATASET.jsonl SCORE_DIR OUT.json [--family-p AXIS=P ...]
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import h_dom22_metrics as m  # noqa: E402

SEEDS = (20260927, 20260928, 20260929)
ROLES = ("S_star", "T_star")
FAMILY = ("T07X", "T06X", "T10X")
MARGIN, ALPHA, B, BSEED, MIN_UNITS = 0.05, 0.05, 10000, 20261006, 10


def load_scores(score_dir, units):
    s = {}
    ids = [u["unit_id"] for u in units]
    for role in ROLES:
        for seed in SEEDS:
            rows = [json.loads(l) for l in open(Path(score_dir) / f"scores_{role}_seed{seed}.jsonl", encoding="utf-8")]
            body = {r["unit_id"]: r for r in rows[1:]}
            if sorted(body) != sorted(ids):
                raise SystemExit(f"STOP: score file {role}/{seed} does not cover exactly the dataset units")
            s[(role, seed)] = (np.array([body[i]["score_pos"] for i in ids]), np.array([body[i]["score_neg"] for i in ids]))
    return s


def acc(sp, sn, idx):
    return m.pairwise_accuracy(sp[idx], sn[idx])


def delta(scores, seed, idx):
    (sps, sns), (spt, snt) = scores[("S_star", seed)], scores[("T_star", seed)]
    a, b = acc(sps, sns, idx), acc(spt, snt, idx)
    return None if a is None or b is None else a - b


def split_analysis(units, scores, split, holm_entry=None):
    idx_all = np.array([i for i, u in enumerate(units) if u["split"] == split])
    progs = [units[i]["program"] for i in idx_all]
    counts = Counter(progs)
    out = {"split": split, "n_units": len(idx_all), "units_by_program": dict(counts.most_common()), "seeds": {}}
    if len(idx_all) == 0:
        return out
    dominant = sorted(counts, key=lambda p: (-counts[p], p))[0]
    out["dominant_program"] = dominant
    for seed in SEEDS:
        def dfn(ix, _seed=seed):
            return delta(scores, _seed, idx_all[ix])
        samples = m.paired_bootstrap(dfn, len(idx_all), B, BSEED)
        pt = dfn(np.arange(len(idx_all)))
        (sps, sns), (spt, snt) = scores[("S_star", seed)], scores[("T_star", seed)]
        level = holm_entry["level"] if holm_entry else ALPHA
        lo, hi = m.percentile_ci(samples, 1.0 - level)
        lopo = {}
        for p in sorted(counts):
            keep = np.array([i for i in idx_all if units[i]["program"] != p])
            lopo[p] = delta(scores, seed, keep) if len(keep) else None
        prog_list = sorted(counts)
        rng = np.random.default_rng(BSEED)
        cl = []
        for _ in range(B):
            pick = rng.integers(0, len(prog_list), len(prog_list))
            ix = np.concatenate([idx_all[[k for k, pp in enumerate(progs) if pp == prog_list[j]]] for j in pick])
            d = delta(scores, seed, ix)
            if d is not None:
                cl.append(d)
        cl = np.array(cl)
        out["seeds"][str(seed)] = {
            "acc_srsm": acc(sps, sns, idx_all), "acc_transformer": acc(spt, snt, idx_all), "delta": pt,
            "ci": [lo, hi], "ci_level": 1.0 - level, "p_sign_vs_margin": m.bootstrap_sign_p(samples, MARGIN),
            "relation": ("> +margin" if pt > MARGIN else "< -margin" if pt < -MARGIN else "within margin"),
            "lopo_delta": lopo, "lopo_delta_without_dominant": lopo[dominant],
            "program_cluster_ci95": list(m.percentile_ci(cl, 0.95)), "program_clusters": len(prog_list),
            "samples": samples}
    return out


def main():
    axis, dataset, score_dir, out_path = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    family_p = {a: 1.0 for a in FAMILY}
    for arg in sys.argv[5:]:
        if arg.startswith("--family-p"):
            continue
        k, v = arg.split("=")
        family_p[k] = float(v)
    units = [json.loads(l) for l in open(dataset, encoding="utf-8")]
    scores = load_scores(score_dir, units)
    pre = split_analysis(units, scores, "test")                       # p-value for Holm
    p_axis = pre["seeds"]["20260927"]["p_sign_vs_margin"] if pre["n_units"] else 1.0
    family_p[axis] = p_axis
    holm = m.holm(family_p, ALPHA)
    prim = split_analysis(units, scores, "test", holm[axis])
    sec = split_analysis(units, scores, "validation", holm[axis])
    s0 = prim["seeds"]["20260927"]
    n_ok = prim["n_units"] >= MIN_UNITS
    cand = m.classify(s0["delta"], s0["samples"], MARGIN, holm[axis]["level"], holm[axis]["rejected"], n_ok, True)
    replicated = None
    if cand["status"] == "SRSM_WIN":
        replicated = all(prim["seeds"][str(s)]["delta"] > MARGIN for s in SEEDS[1:])
    elif cand["status"] == "TRANSFORMER_WIN":
        replicated = all(prim["seeds"][str(s)]["delta"] < -MARGIN for s in SEEDS[1:])
    final = m.classify(s0["delta"], s0["samples"], MARGIN, holm[axis]["level"], holm[axis]["rejected"], n_ok, replicated)
    status, detail = final["status"], final.get("reason", final["status"])
    if status in ("SRSM_WIN", "TRANSFORMER_WIN"):
        sign = 1 if status == "SRSM_WIN" else -1
        lopo_dom = {s: prim["seeds"][str(s)]["lopo_delta_without_dominant"] for s in SEEDS}
        bad = [s for s in SEEDS if lopo_dom[s] is None or not (sign * lopo_dom[s] > 0)]
        if bad:
            status, detail = "PROGRAM_CONCENTRATION_DEPENDENT", f"{final['status']} criteria met but removing " \
                f"{prim['dominant_program']} reverses/zeroes the sign at seeds {bad}"
    for part in (prim, sec):
        for v in part["seeds"].values():
            v.pop("samples", None)
    out = {"artifact": f"SG_{axis}_RESULT", "axis": axis, "status": status, "detail": detail,
           "screening_classification": cand, "replicated": replicated, "holm": holm, "margin": MARGIN,
           "primary_test": prim, "secondary_validation": sec,
           "notes": ["validation is secondary corroboration only; its ecosystem influenced champion selection",
                     "program-cluster intervals rest on very few clusters (low-cluster-count evidence)"]}
    out_path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"axis": axis, "status": status, "detail": detail,
                      "test_delta_by_seed": {k: round(v["delta"], 4) for k, v in prim["seeds"].items()}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
