#!/usr/bin/env python3
"""ARH Stage A analysis (frozen with ARH_STAGE_A_PREREGISTRATION.md). Exploration labels only.

Correct = (pred == label) over the 3-way answer {YES, NO, INSUFFICIENT_EVIDENCE}.
Statistical unit = independent scenario; for E04 the unit is the 3-rendering history SET.
Levels: E01/E06 distance_level; E02 incongruent_utterances; E05 distractors within distractor_type;
E09 total_length_level; E04 evidence-distance bins of the set (<300, 300-450, >450 positions).
Per level and comparison (Q1 S_STAR vs T_LOCAL; Q2 S_STAR vs T_GLOBAL): Delta of the task's primary
metric (accuracy; E04 = set-level counterfactual consistency, i.e. all 3 histories correct), bootstrap
95% CI over units (B 10000, seed 20261008). Detailed labels / verdicts exactly as NICHE Stage A
(niche_analyze.classify: S*-strong = Delta >= 0.10 & CI lower > 0, >= 2 strong levels, ...).
Additional gate for a PROMISING verdict: leave-one-query-dimension-out - removing any single query
dimension (scenario family) must keep the pooled Delta > 0; otherwise SCENARIO_FAMILY_DEPENDENT
(verdict NEUTRAL).  UNINFORMATIVE if no arm reaches 0.70 at any level.
Renewal dependence (E01/E04/E09): accuracy per arm within S*-reachable / unreachable strata; a Q1
PROMISING verdict whose S*-advantage vanishes in the unreachable stratum (Delta_unreachable < 0.10)
is tagged PROMISING_SPARSE_ACCESS (no semantic long-range selection claim).
Reported: false certainty (YES/NO on INSUFFICIENT items), abstention precision/recall (E06),
degradation slopes (OLS of accuracy on log level / log(1+level)), cost (latency, eval peak RSS).
Overall: ARH_STAGE_A_PROMISING if any task has Q2 verdict PROMISING; ARH_STAGE_A_MIXED if no Q2
PROMISING but >= 1 Q1 PROMISING; ARH_STAGE_A_NOT_SUPPORTED otherwise.
Usage: python arh_analyze.py RESULTS_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "NICHE"))
import niche_analyze as NA  # noqa: E402  (frozen criteria; pure numpy)

ARMS = ("S_STAR", "SF2", "T_LOCAL", "T_GLOBAL")
FOCAL = ("S_STAR", "SF2")
TASKS = ("E01", "E02", "E04", "E05", "E06", "E09")
B, SEED, MIN_EFFECT, LEARNED = 10000, 20261008, 0.10, 0.70


def level(task, r):
    f = r["factors"]
    if task in ("E01", "E06"):
        return "ALL", f["distance_level"]
    if task == "E02":
        return "ALL", f["incongruent_utterances"]
    if task == "E05":
        return f["distractor_type"], f["distractors"]
    if task == "E09":
        return "ALL", f["total_length_level"]
    d = r["distance"]
    return "ALL", 0 if d < 300 else 1 if d <= 450 else 2


def load(res_dir, task):
    data = {}
    for a in ARMS:
        with open(Path(res_dir) / f"{task}_{a}_scores.jsonl", encoding="utf-8") as fh:
            data[a] = {r["id"]: r for r in map(json.loads, fh)}
    ids = sorted(data["S_STAR"])
    if any(sorted(data[a]) != ids for a in ARMS):
        raise SystemExit(f"STOP: {task} score files differ in coverage")
    return data, ids


def units(task, data, ids):
    """-> list of (unit_key, level_key, query_dim, {arm: metric value})."""
    out = []
    if task == "E04":
        sets = defaultdict(list)
        for i in ids:
            sets[data["S_STAR"][i]["base_item"]].append(i)
        for b, members in sorted(sets.items()):
            lv = level(task, data["S_STAR"][min(members)])
            vals = {a: float(all(data[a][i]["pred"] == data[a][i]["label"] for i in members)) for a in ARMS}
            out.append((b, lv, "ANGER", vals))
        return out
    for i in ids:
        r = data["S_STAR"][i]
        out.append((i, level(task, r), r["query_dim"], {a: float(data[a][i]["pred"] == data[a][i]["label"]) for a in ARMS}))
    return out


def analyze_task(res_dir, task):
    data, ids = load(res_dir, task)
    U = units(task, data, ids)
    rng = np.random.default_rng(SEED)
    lv_keys = sorted({u[1] for u in U}, key=lambda k: (k[0], k[1]))
    out = {"task": task, "n_units": len(U), "levels": {}, "comparisons": {}}
    acc = {a: {} for a in ARMS}
    for k in lv_keys:
        g = [u for u in U if u[1] == k]
        name = f"{k[0]}|{k[1]}"
        for a in ARMS:
            acc[a][name] = float(np.mean([u[3][a] for u in g]))
        out["levels"][name] = {"n_units": len(g), "metric": {a: acc[a][name] for a in ARMS}}
    learned = any(v >= LEARNED for a in ARMS for v in acc[a].values())
    for focal in FOCAL:
        sfx = "" if focal == "S_STAR" else "-SF2"
        for comp, q in (("T_LOCAL", "Q1" + sfx), ("T_GLOBAL", "Q2" + sfx)):
            levels = []
            for k in lv_keys:
                g = [u for u in U if u[1] == k]
                pt, ci = NA.boot_delta([(np.array([u[3][focal]]), np.array([u[3][comp]])) for u in g], rng)
                levels.append({"level": f"{k[0]}|{k[1]}", "delta": pt, "ci95": ci})
            pooled, pooled_ci = NA.boot_delta([(np.array([u[3][focal]]), np.array([u[3][comp]])) for u in U], rng)
            label = NA.classify(levels, pooled_ci) if learned else "UNINFORMATIVE"
            lodo = {}
            for dim in sorted({u[2] for u in U}):
                keep = [u for u in U if u[2] != dim]
                lodo[dim] = float(np.mean([u[3][focal] - u[3][comp] for u in keep])) if keep else None
            verdict = NA.VERDICT[label]
            if verdict == "PROMISING" and any(v is None or v <= 0 for v in lodo.values()):
                label, verdict = "SCENARIO_FAMILY_DEPENDENT", "NEUTRAL"
            out["comparisons"][q] = {"focal": focal, "comparator": comp, "label": label, "verdict": verdict,
                                     "pooled_delta": pooled, "pooled_ci95": pooled_ci, "levels": levels,
                                     "leave_one_query_dim_out_delta": lodo}
    if task in ("E01", "E04", "E09"):
        out["renewal_strata"] = {}
        for focal, flag_key in (("S_STAR", "s_star_reachable"), ("SF2", "sf2_reachable")):
            strata = {}
            for flag in (True, False):
                sel = [i for i in ids if data[focal][i].get(flag_key) is flag]
                strata["reachable" if flag else "unreachable"] = {
                    "n": len(sel), **{a: (float(np.mean([data[a][i]["pred"] == data[a][i]["label"] for i in sel])) if sel else None)
                                      for a in ARMS}}
            out["renewal_strata"][focal] = strata
            q1 = out["comparisons"]["Q1" + ("" if focal == "S_STAR" else "-SF2")]
            un = strata["unreachable"]
            if q1["verdict"] == "PROMISING" and un["n"] and (un[focal] - un["T_LOCAL"]) < MIN_EFFECT:
                q1["tag"] = "PROMISING_SPARSE_ACCESS"
    if task == "E06":
        ab = {}
        for a in ARMS:
            ins = [i for i in ids if data[a][i]["label"] == "INSUFFICIENT_EVIDENCE"]
            pred_ins = [i for i in ids if data[a][i]["pred"] == "INSUFFICIENT_EVIDENCE"]
            tp = sum(data[a][i]["pred"] == "INSUFFICIENT_EVIDENCE" for i in ins)
            ab[a] = {"false_certainty": 1 - tp / len(ins) if ins else None, "abstention_recall": tp / len(ins) if ins else None,
                     "abstention_precision": tp / len(pred_ins) if pred_ins else None}
        out["abstention"] = ab
    slopes = {}
    for fam in sorted({k[0] for k in lv_keys}):
        ks = sorted([k for k in lv_keys if k[0] == fam], key=lambda k: k[1])
        x = np.log1p(np.array([float(k[1]) for k in ks]))
        for a in ARMS:
            y = np.array([acc[a][f"{k[0]}|{k[1]}"] for k in ks])
            slopes.setdefault(fam, {})[a] = float(np.polyfit(x, y, 1)[0]) if len(ks) > 1 else None
    out["degradation_slope_metric_per_log1p_level"] = slopes
    out["pattern"] = {}
    for focal, sfx in (("S_STAR", ""), ("SF2", "-SF2")):
        q1v, q2v = out["comparisons"]["Q1" + sfx]["verdict"], out["comparisons"]["Q2" + sfx]["verdict"]
        q2l = out["comparisons"]["Q2" + sfx]["label"]
        out["pattern"][focal] = ("UNINFORMATIVE" if "UNINFORMATIVE" in (q1v, q2v) else "B" if q1v == q2v == "PROMISING" else
                                 "A" if q1v == "PROMISING" and q2l in ("NO_DIFFERENCE_DETECTED", "NEUTRAL") else
                                 "C" if q1v == "PROMISING" and q2l == "REVERSE" else
                                 "D" if q1v != "PROMISING" and q2v != "PROMISING" else "OTHER")
    out["auxiliary_cost"] = {a: {k: json.loads((Path(res_dir) / f"{task}_{a}_eval_meta.json").read_text())[k]
                                 for k in ("median_latency_ms", "eval_peak_rss_MB")} for a in ARMS}
    return out


def main():
    res_dir, out_path = sys.argv[1], Path(sys.argv[2])
    tasks = {t: analyze_task(res_dir, t) for t in TASKS if (Path(res_dir) / f"{t}_S_STAR_scores.jsonl").exists()}
    q2 = [f"{t}:{q}" for t, r in tasks.items() for q in ("Q2", "Q2-SF2") if r["comparisons"][q]["verdict"] == "PROMISING"]
    q1 = [f"{t}:{q}" for t, r in tasks.items() for q in ("Q1", "Q1-SF2") if r["comparisons"][q]["verdict"] == "PROMISING"]
    overall = "ARH_STAGE_A_PROMISING" if q2 else "ARH_STAGE_A_MIXED" if q1 else "ARH_STAGE_A_NOT_SUPPORTED"
    res = {"artifact": "ARH_STAGE_A_RESULT", "stage": "A (exploration; labels are not wins; hostile review required)",
           "overall_before_hostile_review": overall, "q2_promising": q2, "q1_promising": q1, "tasks": tasks}
    out_path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    for t, r in tasks.items():
        print(t, {q: c["label"] for q, c in r["comparisons"].items()}, "pattern", r["pattern"])
    print("OVERALL (before hostile review)", overall)
    return 0


if __name__ == "__main__":
    sys.exit(main())
