#!/usr/bin/env python3
"""DOE-L learnability gate, Stage-1 selection, rescue ranking and branch decision (PREREGISTRATION.md; frozen before
any DOE-L training). Pure functions + a CLI. Inputs: RESULTS/L_<tag>_devval_scores.jsonl + L_<tag>_train_meta.json.

Pair-AUC (L1) = share of DEV_VAL latent twin pairs in the FAR population (32 MF B=1 + 16 FFD cells, 1,920 pairs)
with s(present) > s(missing), ties 1/2; s = 1 - (1 - p_yes) * p_open_given_not_yes. 95% CI: bootstrap over pairs
(B = 2000, seed 20263000). L2 = largest predicted-class fraction over all DEV_VAL items.
LEARNABLE            pair-AUC >= 0.65, CI LB > 0.55, L2 < 0.90, best checkpoint non-trivial
MARGINALLY_LEARNABLE pair-AUC >= 0.60, CI LB > 0.52, L2 < 0.90, best checkpoint non-trivial (and not LEARNABLE)
NOT_LEARNABLE        otherwise
Non-trivial best checkpoint: best chunk later than the first final-stage validation point, or (if it is that first
point) its validation accuracy >= validation majority + 0.05.
Usage: python doe_l_gate.py classify TAG | stage1 | report
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
R = HERE / "RESULTS"
AUC_L, LB_L, AUC_M, LB_M, FRAC_MAX, NONTRIV_MARGIN = 0.65, 0.55, 0.60, 0.52, 0.90, 0.05
B_BOOT, BOOT_SEED = 2000, 20263000
CLASSES = ("LEARNABLE", "MARGINALLY_LEARNABLE", "NOT_LEARNABLE")


def _load(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def s_of(r):
    return 1.0 - (1.0 - r["p_yes"]) * r["p_open_given_not_yes"]


def pair_scores(rows, population="far"):
    d = {}
    for r in rows:
        if r.get("population") == population:
            d.setdefault(r["latent_id"], {})[r["twin_role"]] = s_of(r)
    pairs = [(v["present"], v["missing"]) for v in d.values() if set(v) == {"present", "missing"}]
    return np.array(pairs, float)


def pair_auc(pairs, rng=None):
    w = (pairs[:, 0] > pairs[:, 1]) + 0.5 * (pairs[:, 0] == pairs[:, 1])
    point = float(w.mean())
    rng = rng or np.random.default_rng(BOOT_SEED)
    boots = w[rng.integers(0, len(w), (B_BOOT, len(w)))].mean(1)
    return point, [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]


def max_class_fraction(rows):
    return max(np.mean([r["pred"] == v for r in rows]) for v in ("YES", "NO", "INSUFFICIENT_EVIDENCE"))


def nontrivial(meta):
    if meta["best_chunk"] > meta["first_final_stage_chunk"]:
        return True
    return meta["best_val_acc"] >= meta["val_majority"] + NONTRIV_MARGIN


def classify(rows, meta):
    auc, ci = pair_auc(pair_scores(rows, "far"))
    frac = float(max_class_fraction(rows))
    nt = nontrivial(meta)
    if auc >= AUC_L and ci[0] > LB_L and frac < FRAC_MAX and nt:
        c = "LEARNABLE"
    elif auc >= AUC_M and ci[0] > LB_M and frac < FRAC_MAX and nt:
        c = "MARGINALLY_LEARNABLE"
    else:
        c = "NOT_LEARNABLE"
    near = pair_scores(rows, "near")
    return {"class": c, "pair_auc_far": auc, "ci95": ci, "max_class_fraction": frac, "best_checkpoint_nontrivial": nt,
            "pair_auc_near_report": pair_auc(near)[0] if len(near) else None, "train_seconds": meta["train_seconds"]}


def result(tag, res=None):
    res = Path(res) if res else R
    return classify(_load(res / f"L_{tag}_devval_scores.jsonl"), json.load(open(res / f"L_{tag}_train_meta.json", encoding="utf-8")))


def stage1_select(results):
    """results: {pid: classify-dict}. Top two by (passes LEARNABLE, pair-AUC desc, compute cost asc)."""
    key = lambda kv: (kv[1]["class"] != "LEARNABLE", -kv[1]["pair_auc_far"], kv[1]["train_seconds"])
    return [pid for pid, _ in sorted(results.items(), key=key)[:2]]


def rescue_rank(results, protocols, k=4):
    """Rank the rescue-space protocols (other half fraction) by the Stage-1 main-effects model of pair-AUC."""
    s1 = [p for p in results if protocols[p]["fraction"].startswith("screening")]
    X = np.array([[protocols[p]["coded"][f] for f in "ABCD"] for p in s1], float)
    y = np.array([results[p]["pair_auc_far"] for p in s1])
    eff = X.T @ y / len(y)                          # half-effects (orthogonal +-1 columns)
    cand = [p for p in protocols if protocols[p]["fraction"].startswith("rescue")]
    pred = {p: float(y.mean() + np.dot(eff, [protocols[p]["coded"][f] for f in "ABCD"])) for p in cand}
    return sorted(cand, key=lambda p: -pred[p])[:k], {"half_effects": dict(zip("ABCD", eff.tolist())), "predicted": pred}


def arch_class(class_list):
    """Final per-architecture class = best class reached over its protocols (Stage 2 + rescue)."""
    if "LEARNABLE" in class_list:
        return "LEARNABLE"
    if "MARGINALLY_LEARNABLE" in class_list:
        return "MARGINALLY_LEARNABLE"
    return "NOT_LEARNABLE_WITHIN_SEARCH_BUDGET"


def branch(final):
    """final: {arch: class}. DOE-C needs all three LEARNABLE."""
    if final.get("T_GLOBAL") == "NOT_LEARNABLE_WITHIN_SEARCH_BUDGET" or final.get("SF2") == "NOT_LEARNABLE_WITHIN_SEARCH_BUDGET":
        return "CAPABILITY_COMPARISON_BLOCKED_BY_LEARNABILITY"
    if all(final.get(a) == "LEARNABLE" for a in ("SF2", "T_GLOBAL", "T_GLOBAL_PM")):
        return "DOE_C_ELIGIBLE"
    return "DOE_C_NOT_ELIGIBLE_MARGINAL_LEARNABILITY"


def common_protocol(stage2):
    """stage2: {pid: {arch: class}} -> first protocol with all three LEARNABLE, else None."""
    for pid, d in stage2.items():
        if all(d.get(a) == "LEARNABLE" for a in ("SF2", "T_GLOBAL", "T_GLOBAL_PM")):
            return pid
    return None


if __name__ == "__main__":
    if sys.argv[1] == "classify":
        print(json.dumps(result(sys.argv[2]), indent=1))
