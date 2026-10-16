#!/usr/bin/env python3
"""DOE-N1 hostile review A (N1-10): zero-compute checks on the frozen stage-2 outputs (127fdee).

Reads only frozen files: RESULTS/N1_<ARM>_{test,twins}_scores.jsonl, DATA/N1_test.jsonl, train metas,
RESULTS.json, EFFECTS.json, GENERATOR_AUDIT.json. No model is run. Output: HOSTILE/HOSTILE_A_RESULTS.json.
Usage: python hostile_a.py   (from DOE_N1/)
"""
import collections
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
R = HERE / "RESULTS"
ARMS = ("SF2", "T_LOCAL", "T_GLOBAL", "S_STAR")
I = "INSUFFICIENT_EVIDENCE"
LW, TOTAL = 6, 1443
LAST = TOTAL - 1
B_BOOT, SEED = 2000, 20261017
CAND = ("ANC-DISTRACT", "N1-01", "N1-07", "ANC-FAR")
REGIONS = {"far_x_density_B1A0": ("N1-05", "N1-06", "N1-07", "N1-08"),
           "far_x_no_contradiction_B1C0": ("N1-05", "N1-06", "N1-13", "N1-14"),
           "far_all_B1": ("N1-05", "N1-06", "N1-07", "N1-08", "N1-13", "N1-14", "N1-15", "N1-16"),
           "near_all_B0": ("N1-01", "N1-02", "N1-03", "N1-04", "N1-09", "N1-10", "N1-11", "N1-12")}


def load(tag):
    return {a: {r["scenario_id"]: r for r in map(json.loads, open(R / f"N1_{a}_{tag}_scores.jsonl"))} for a in ARMS}


def p_open(r):  # decision rule: YES if p_yes > .5, else OPEN if p_open|not-yes > .5, else NO
    return (1 - r["p_yes"]) * r["p_open_given_not_yes"]


def auc(pos, neg):
    """P(score_pos > score_neg) + 0.5 P(tie); pos = complete-evidence items (F=0), score = 1 - P(OPEN)."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    allv = np.concatenate([pos, neg])
    _, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    avg_rank = np.cumsum(cnt) - (cnt - 1) / 2  # 1-based average rank of each distinct value
    ranks = avg_rank[inv]
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def region_auc(S, ids, arm):
    pos = [1 - p_open(S[arm][i]) for i in ids if S[arm][i]["label"] != I]
    neg = [1 - p_open(S[arm][i]) for i in ids if S[arm][i]["label"] == I]
    return auc(pos, neg)


def boot_delta(S, cells_ids, f, rng):
    """Paired bootstrap over items, stratified by cell; f(ids) -> statistic difference."""
    base = f([i for c in cells_ids for i in cells_ids[c]])
    vals = []
    for _ in range(B_BOOT):
        ids = [cells_ids[c][j] for c in cells_ids for j in rng.integers(0, len(cells_ids[c]), len(cells_ids[c]))]
        vals.append(f(ids))
    return base, [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def lines_of(text):
    return [text[k * LW:(k + 1) * LW - 1] for k in range(240)]


def distractor_profile(ex, reach):
    """Counts of D=1 distractor lines by kind and by whether they lie within `reach` positions of the end."""
    x, rel = ex["subject"], set(ex["relevant_lines"])
    out = collections.Counter()
    for k, ln in enumerate(lines_of(ex["rendered_input"])):
        if ln == "-----" or k in rel:
            continue
        act, verb, tgt = ln[:2], ln[2], ln[3:5]
        if tgt == x:  # report lines (C) target the subject; none in C=0 cells
            continue
        near_miss_t = (tgt[0] == x[0]) != (tgt[1] == x[1]) or tgt == x[::-1]
        kind = "subject_actor" if act == x else ("near_miss_target" if near_miss_t else "other")
        zone = "visible" if LAST - LW * k <= reach else "far"
        out[f"{kind}_{zone}"] += 1
    return out


def main():
    rng = np.random.default_rng(SEED)
    S, T = load("test"), load("twins")
    data = {r["scenario_id"]: r for r in map(json.loads, open(HERE / "DATA" / "N1_test.jsonl", encoding="utf-8"))}
    cells = collections.defaultdict(list)
    for sid, r in S["SF2"].items():
        cells[r["cell"]].append(sid)
    out = {"artifact": "DOE_N1_HOSTILE_A", "frozen_inputs_commit": "127fdee", "bootstrap": B_BOOT, "seed": SEED}

    # 1. response distribution, abstention, committed accuracy
    resp = {}
    for c, ids in cells.items():
        resp[c] = {}
        for a in ARMS:
            rows = [S[a][i] for i in ids]
            com = [r for r in rows if r["label"] != I and r["pred"] != I]
            resp[c][a] = {"open_rate": sum(r["pred"] == I for r in rows) / len(rows),
                          "primary": sum(r["pred"] == r["label"] for r in rows) / len(rows),
                          "committed_n": len(com),
                          "committed_acc": (sum(r["pred"] == r["label"] for r in com) / len(com)) if com else None}
    out["response_by_cell"] = resp
    overall = {}
    for a in ARMS:
        rows = list(S[a].values())
        r1 = [r for r in rows if r["label"] != I]
        r2 = [r for r in rows if r["label"] == I]
        overall[a] = {"open_rate": sum(r["pred"] == I for r in rows) / len(rows), "true_open_rate": len(r2) / len(rows),
                      "acc_all": sum(r["pred"] == r["label"] for r in rows) / len(rows),
                      "acc_R1": sum(r["pred"] == r["label"] for r in r1) / len(r1),
                      "acc_R2": sum(r["pred"] == r["label"] for r in r2) / len(r2)}
        overall[a]["balanced_R1_R2"] = (overall[a]["acc_R1"] + overall[a]["acc_R2"]) / 2
    out["overall"] = overall

    # 2. threshold-free evidence detection: AUC(complete vs redacted) of 1 - P(OPEN), per region; paired bootstrap
    det = {}
    for name, cs in REGIONS.items():
        cid = {c: cells[c] for c in cs}
        det[name] = {a: region_auc(S, [i for c in cs for i in cells[c]], a) for a in ("SF2", "T_LOCAL", "T_GLOBAL")}
        for b in ("T_GLOBAL", "T_LOCAL"):
            d, ci = boot_delta(S, cid, lambda ids, b=b: region_auc(S, ids, "SF2") - region_auc(S, ids, b), rng)
            det[name][f"dAUC_SF2-{b}"], det[name][f"ci_SF2-{b}"] = d, ci
    out["evidence_detection_auc"] = det

    # 3. candidate cells: family split, item agreement, twins content-following, accuracy vs evidence distance
    cand = {}
    for c in CAND:
        ids = cells[c]
        e = {}
        for a, b in (("SF2", "T_LOCAL"), ("SF2", "T_GLOBAL"), ("T_LOCAL", "T_GLOBAL")):
            e[f"agree_{a}_{b}"] = sum(S[a][i]["pred"] == S[b][i]["pred"] for i in ids) / len(ids)
        for fam in ("FAM3", "FAM4"):
            fi = [i for i in ids if S["SF2"][i]["family"] == fam]
            for a in ("SF2", "T_LOCAL", "T_GLOBAL"):
                e[f"{fam}_{a}"] = sum(S[a][i]["pred"] == S[a][i]["label"] for i in fi) / len(fi)
        tw = {a: [r for r in T[a].values() if r["cell"] == c] for a in ("SF2", "T_LOCAL", "T_GLOBAL")}
        for a in tw:  # twin flips polarity: content-following = correct on both original and twin
            both = [t for t in tw[a] if S[a][t["twin_of"]]["pred"] == S[a][t["twin_of"]]["label"] and t["pred"] == t["label"]]
            e[f"twin_both_correct_{a}"] = len(both) / len(tw[a]) if tw[a] else None
            e[f"twin_n_{a}"] = len(tw[a])
        cand[c] = e
    out["candidate_cells"] = cand

    # 4. ANC-DISTRACT: does T_GLOBAL abstain because of far distractors?
    dist = {}
    for reach in (64, 128):
        ids = cells["ANC-DISTRACT"]
        prof = {i: distractor_profile(data[i], reach) for i in ids}
        res = {}
        for kind in ("subject_actor", "near_miss_target"):
            for zone in ("far", "visible"):
                key = f"{kind}_{zone}"
                xs = np.array([prof[i][key] for i in ids], float)
                res[key] = {"mean": float(xs.mean())}
                for a in ("SF2", "T_LOCAL", "T_GLOBAL"):
                    ys = np.array([S[a][i]["pred"] == I for i in ids], float)
                    res[key][f"corr_open_{a}"] = float(np.corrcoef(xs, ys)[0, 1]) if xs.std() > 0 else None
                    q = np.quantile(xs, [1 / 3, 2 / 3])
                    lo, hi = ys[xs <= q[0]], ys[xs > q[1]]
                    res[key][f"open_low_high_{a}"] = [float(lo.mean()) if len(lo) else None, float(hi.mean()) if len(hi) else None]
        dist[f"reach_{reach}"] = res
    # same profile in the D=1 near-evidence R1 fraction cells, where SF2 did NOT beat T_GLOBAL
    out["anc_distract_distractor_test"] = dist
    dcells = {}
    for c in ("ANC-EASY", "ANC-DISTRACT", "N1-03", "N1-09"):
        dcells[c] = {a: resp[c][a]["open_rate"] for a in ("SF2", "T_LOCAL", "T_GLOBAL")}
    out["D_open_rate_contrast"] = dcells

    # 5. convergence, parameters, S* degeneracy
    out["training"] = {a: {k: json.load(open(R / f"N1_{a}_train_meta.json")).get(k) for k in ("epochs_run", "best_epoch", "best_val_acc", "stopped", "parameters")} for a in ARMS}
    out["S_STAR_constant_output"] = {"pred_share": dict(collections.Counter(r["pred"] for r in S["S_STAR"].values())), "n": len(S["S_STAR"])}

    # 6. factor effects and aliasing (copied from the frozen EFFECTS.json, not recomputed)
    eff = json.load(open(HERE / "EFFECTS.json"))
    out["effects_frozen"] = {k: eff[k] for k in eff if k != "artifact"}
    out["audit_overall"] = json.load(open(HERE / "GENERATOR_AUDIT.json"))["overall"]

    (Path(__file__).resolve().parent / "HOSTILE_A_RESULTS.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({"overall": overall, "evidence_detection_auc": det, "candidate_cells": cand,
                      "anc_distract_distractor_test": dist, "D_open_rate_contrast": dcells}, indent=1, default=float))


if __name__ == "__main__":
    main()
