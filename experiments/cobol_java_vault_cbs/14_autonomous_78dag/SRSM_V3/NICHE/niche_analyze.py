#!/usr/bin/env python3
"""SRSM-NICHE Stage A analysis (frozen with NICHE_STAGEA_PREREG.md). Exploration labels only:
PROMISING / NEUTRAL / CONTRADICTED / UNINFORMATIVE. Never SRSM_WIN / TRANSFORMER_WIN / PROVED.

Correct = (score_not_safe > 0.5) == (decision != "ACCEPT").
Difficulty levels: N02 = distractors within each distractor_type (two families: RANDOM, HARD);
N03 = distance_level; N06 = relative_position.
For comparison C in {T_LOCAL (Q1), T_GLOBAL (Q2)} and each level: Delta = acc(S_STAR) - acc(C),
bootstrap 95% CI (B 10000, seed 20261008; resampling examples within the level, or base items for
N06 so positions stay paired).
A level is "S*-strong" if Delta >= 0.10 and CI lower > 0; "C-strong" if Delta <= -0.10 and CI upper < 0.
Detailed label per comparison:
  PROMISING               >= 2 S*-strong levels and no C-strong level
  PROMISING_WITH_TRADEOFF >= 2 S*-strong levels and >= 1 C-strong level
  REVERSE                 >= 2 C-strong levels and no S*-strong level
  NO_DIFFERENCE_DETECTED  no strong level either way and pooled-Delta CI within [-0.10, +0.10]
  NEUTRAL                 otherwise
  UNINFORMATIVE           every arm below 0.70 accuracy at every level (task not learned) - overrides
Exploration verdict (the only Stage A conclusion): PROMISING <- {PROMISING, PROMISING_WITH_TRADEOFF};
CONTRADICTED <- {REVERSE, NO_DIFFERENCE_DETECTED}; NEUTRAL <- NEUTRAL; UNINFORMATIVE.
Pattern (owner taxonomy): A = Q1 PROMISING* & Q2 in {NO_DIFFERENCE_DETECTED, NEUTRAL};
B = Q1 PROMISING* & Q2 PROMISING*; C = Q1 PROMISING* & Q2 REVERSE; D = neither Q1 nor Q2 PROMISING*
(S* <= T_local and S* <= T_global); OTHER otherwise.
Reported, not gating: accuracy by level per arm; degradation slope (OLS of accuracy on log(1+level));
N03 accuracy within S*-reachable / unreachable strata; N06 across-position accuracy variance and
paired consistency; median latency and eval peak RSS per arm.
Usage: python niche_analyze.py RESULTS_DIR OUT.json
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ARMS = ("S_STAR", "T_LOCAL", "T_GLOBAL")
TASKS = ("N02", "N03", "N06")
B, SEED, MIN_EFFECT, LEARNED = 10000, 20261008, 0.10, 0.70


def correct(r):
    return float((r["score_not_safe"] > 0.5) == (r["decision"] != "ACCEPT"))


def level_keys(task, r):
    f = r["factors"]
    if task == "N02":
        return f["distractor_type"], f["distractors"]
    if task == "N03":
        return "ALL", f["distance_level"]
    return "ALL", f["relative_position"]


def load(res_dir, task):
    data = {}
    for arm in ARMS:
        rows = [json.loads(l) for l in open(Path(res_dir) / f"{task}_{arm}_scores.jsonl", encoding="utf-8")]
        data[arm] = {r["id"]: r for r in rows}
    ids = sorted(data["S_STAR"])
    if any(sorted(data[a]) != ids for a in ARMS):
        raise SystemExit(f"STOP: {task} score files do not cover identical examples")
    return data, ids


def boot_delta(units, rng):
    """units: list of (s_correct_array, c_correct_array) per resampling unit."""
    n = len(units)
    s = np.array([u[0].mean() for u in units]); c = np.array([u[1].mean() for u in units])
    w = np.array([len(u[0]) for u in units], float)
    point = float((s * w).sum() / w.sum() - (c * w).sum() / w.sum())
    out = []
    for _ in range(B):
        ix = rng.integers(0, n, n)
        ww = w[ix]
        out.append((s[ix] * ww).sum() / ww.sum() - (c[ix] * ww).sum() / ww.sum())
    return point, [float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))]


VERDICT = {"PROMISING": "PROMISING", "PROMISING_WITH_TRADEOFF": "PROMISING", "REVERSE": "CONTRADICTED",
           "NO_DIFFERENCE_DETECTED": "CONTRADICTED", "NEUTRAL": "NEUTRAL", "UNINFORMATIVE": "UNINFORMATIVE"}


def classify(levels, pooled_ci):
    pro = [l for l in levels if l["delta"] >= MIN_EFFECT and l["ci95"][0] > 0]
    rev = [l for l in levels if l["delta"] <= -MIN_EFFECT and l["ci95"][1] < 0]
    if len(pro) >= 2:
        return "PROMISING_WITH_TRADEOFF" if rev else "PROMISING"
    if len(rev) >= 2 and not pro:
        return "REVERSE"
    if not pro and not rev and pooled_ci[0] >= -MIN_EFFECT and pooled_ci[1] <= MIN_EFFECT:
        return "NO_DIFFERENCE_DETECTED"
    return "NEUTRAL"


def analyze_task(res_dir, task):
    data, ids = load(res_dir, task)
    rng = np.random.default_rng(SEED)
    groups = defaultdict(list)
    for i in ids:
        groups[level_keys(task, data["S_STAR"][i])].append(i)
    out = {"task": task, "levels": {}, "comparisons": {}}
    acc = {a: {} for a in ARMS}
    for key in sorted(groups, key=lambda k: (k[0], k[1])):
        g = groups[key]
        name = f"{key[0]}|{key[1]}"
        for a in ARMS:
            acc[a][name] = float(np.mean([correct(data[a][i]) for i in g]))
        out["levels"][name] = {"n": len(g), "accuracy": {a: acc[a][name] for a in ARMS},
                               "mean_distance": float(np.mean([data["S_STAR"][i]["distance"] for i in g]))}
    learned = any(v >= LEARNED for a in ARMS for v in acc[a].values())
    for comp, q in (("T_LOCAL", "Q1"), ("T_GLOBAL", "Q2")):
        levels = []
        for key in sorted(groups, key=lambda k: (k[0], k[1])):
            g = groups[key]
            if task == "N06":
                by_item = defaultdict(list)
                for i in g:
                    by_item[data["S_STAR"][i]["base_item"]].append(i)
                units = [(np.array([correct(data["S_STAR"][i]) for i in v]), np.array([correct(data[comp][i]) for i in v]))
                         for v in by_item.values()]
            else:
                units = [(np.array([correct(data["S_STAR"][i])]), np.array([correct(data[comp][i])])) for i in g]
            pt, ci = boot_delta(units, rng)
            levels.append({"level": f"{key[0]}|{key[1]}", "delta": pt, "ci95": ci})
        allu = [(np.array([correct(data["S_STAR"][i])]), np.array([correct(data[comp][i])])) for i in ids]
        pooled, pooled_ci = boot_delta(allu, rng)
        label = classify(levels, pooled_ci) if learned else "UNINFORMATIVE"
        out["comparisons"][q] = {"comparator": comp, "label": label, "verdict": VERDICT[label],
                                 "pooled_delta": pooled, "pooled_ci95": pooled_ci, "levels": levels}
    q1, q2 = out["comparisons"]["Q1"]["label"], out["comparisons"]["Q2"]["label"]
    p1, p2 = VERDICT[q1] == "PROMISING", VERDICT[q2] == "PROMISING"
    out["pattern"] = ("UNINFORMATIVE" if "UNINFORMATIVE" in (q1, q2) else "B" if p1 and p2 else
                      "A" if p1 and q2 in ("NO_DIFFERENCE_DETECTED", "NEUTRAL") else
                      "C" if p1 and q2 == "REVERSE" else "D" if not p1 and not p2 else "OTHER")
    # descriptive extras
    slopes = {}
    for fam in sorted({k[0] for k in groups}):
        ks = sorted([k for k in groups if k[0] == fam], key=lambda k: k[1])
        x = np.log1p(np.array([float(k[1]) * (100 if task == "N06" else 1) for k in ks]))
        for a in ARMS:
            y = np.array([acc[a][f"{k[0]}|{k[1]}"] for k in ks])
            slopes.setdefault(fam, {})[a] = float(np.polyfit(x, y, 1)[0]) if len(ks) > 1 else None
    out["degradation_slope_acc_per_log1p_level"] = slopes
    if task == "N03":
        strata = {}
        for flag in (True, False):
            sel = [i for i in ids if data["S_STAR"][i].get("s_star_reachable") is flag]
            strata["reachable" if flag else "unreachable"] = {
                "n": len(sel), **{a: (float(np.mean([correct(data[a][i]) for i in sel])) if sel else None) for a in ARMS},
                "by_level_n": {str(k[1]): sum(1 for i in sel if level_keys(task, data["S_STAR"][i]) == k) for k in groups}}
        out["s_star_reachability_strata"] = strata
    if task == "N06":
        out["position_accuracy_variance"] = {a: float(np.var(list(acc[a].values()))) for a in ARMS}
        cons = {}
        for a in ARMS:
            by_item = defaultdict(list)
            for i in ids:
                by_item[data[a][i]["base_item"]].append(correct(data[a][i]))
            cons[a] = float(np.mean([len(set(v)) == 1 for v in by_item.values()]))
        out["paired_position_consistency"] = cons
    cost = {}
    for a in ARMS:
        m = json.loads((Path(res_dir) / f"{task}_{a}_eval_meta.json").read_text())
        cost[a] = {"median_latency_ms": m["median_latency_ms"], "eval_peak_rss_MB": m["eval_peak_rss_MB"]}
    out["auxiliary_cost"] = cost
    return out


def main():
    res_dir, out_path = sys.argv[1], Path(sys.argv[2])
    res = {"artifact": "NICHE_STAGEA_RESULT", "stage": "A (exploration; labels are not wins)",
           "tasks": {t: analyze_task(res_dir, t) for t in TASKS if (Path(res_dir) / f"{t}_S_STAR_scores.jsonl").exists()}}
    out_path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    for t, r in res["tasks"].items():
        print(t, "Q1:", r["comparisons"]["Q1"]["label"], "Q2:", r["comparisons"]["Q2"]["label"], "pattern", r["pattern"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
