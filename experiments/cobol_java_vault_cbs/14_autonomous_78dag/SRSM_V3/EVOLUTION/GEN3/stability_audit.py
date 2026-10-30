#!/usr/bin/env python3
"""GEN3 EXPLORATORY_STABILITY_AUDIT analysis (STABILITY_AUDIT_PLAN.md, frozen before any audit run).

Candidate H28 READOUT vs parent SF2, paired seeds 1-6 (seed 1 = frozen run 2b, verdict 82b584d).
STABILITY_MECHANISM_CANDIDATE requires all four:
  1. R_sigma = SD_cand / SD_SF2 <= 0.67   (sample SD over 6 seeds of TEST far accuracy)
  2. mean far-evidence AUC (cand) - mean far-evidence AUC (SF2) >= -0.02
     (3-class macro one-vs-rest AUC, score_c = logit_c - logsumexp_{j!=c} logit_j, ties 1/2)
  3. collapse rate (cand) <= collapse rate (SF2); collapse = best val acc <= realised val majority + 0.05
  4. SD_cand < SD_SF2 in >= 5 of the 6 leave-one-seed-out sets
Bootstrap: R_sigma by paired resampling of seed indices; per-seed far AUC by resampling items
(each item is an independent latent scenario); 2,000 resamples, seed 20263501.
Exploratory: never changes the frozen PASS / FAIL, never promotes alone.
Output STABILITY_AUDIT_RESULTS.json (refuses to overwrite).
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
RES = HERE / "RESULTS"
SEEDS = [1, 2, 3, 4, 5, 6]
ARMS = {"READOUT": "READOUT", "SF2": "SF2"}
VAL_MAJORITY = 0.349          # realised validation majority share (labels 698 / 656 / 646 of 2,000)
COLLAPSE = VAL_MAJORITY + 0.05
B, BSEED = 2000, 20263501


def auc(score, pos):
    """Mann-Whitney AUC with ties counted 1/2; None if a class is empty (AUC_UNDEFINED)."""
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return None
    order = np.argsort(score, kind="mergesort")
    s = score[order]
    ranks = np.empty(len(s))
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[i:j + 1] = (i + j) / 2 + 1
        i = j + 1
    r = np.empty(len(s)); r[order] = ranks
    return float((r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def far_auc(L, y):
    aucs = []
    for c in range(3):
        others = np.delete(L, c, axis=1)
        m = others.max(1, keepdims=True)
        lse = (m + np.log(np.exp(others - m).sum(1, keepdims=True)))[:, 0]
        a = auc(L[:, c] - lse, y == c)
        if a is None:
            return None, c
        aucs.append(a)
    return float(np.mean(aucs)), aucs


def load(arm, seed):
    r = json.loads((RES / f"MT_SUBJ_{arm}_s{seed}.json").read_text())
    d = json.loads((RES / f"MT_SUBJ_{arm}_s{seed}_test_logits.json").read_text())
    return r, np.array(d["logits"], dtype=float), np.array(d["y"]), np.array(d["far"], dtype=bool)


def main():
    out_path = HERE / "STABILITY_AUDIT_RESULTS.json"
    if out_path.exists():
        raise SystemExit("STOP: exists (run once)")
    rng = np.random.default_rng(BSEED)
    per = {}
    for arm in ARMS:
        rows = []
        for s in SEEDS:
            r, L, y, far = load(arm, s)
            Lf, yf = L[far], y[far]
            pred = L.argmax(1)
            a, cls = far_auc(Lf, yf)
            row = {"seed": s, "best_val": r["best_val"], "collapsed": r["best_val"] <= COLLAPSE,
                   "far_acc": r["test"]["acc_far"], "near_acc": r["test"]["acc_near"], "acc": r["test"]["acc"],
                   "far_auc": a if a is not None else "AUC_UNDEFINED",
                   "far_auc_per_class": cls if a is not None else f"class {cls} empty",
                   "confusion_far": [[int(((yf == t) & (pred[far] == p)).sum()) for p in range(3)] for t in range(3)],
                   "pred_fraction_far": [float((pred[far] == p).mean()) for p in range(3)]}
            if a is not None:       # item bootstrap of the per-seed far AUC
                bs = []
                for _ in range(B):
                    idx = rng.integers(0, len(yf), len(yf))
                    v, _c = far_auc(Lf[idx], yf[idx])
                    if v is not None:
                        bs.append(v)
                row["far_auc_item_boot95"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
            rows.append(row)
            print(arm, s, row["far_acc"], row["far_auc"], flush=True)
        per[arm] = rows

    def col(arm, k):
        return np.array([r[k] for r in per[arm]], dtype=float)

    fc, fs = col("READOUT", "far_acc"), col("SF2", "far_acc")
    sd_c, sd_s = fc.std(ddof=1), fs.std(ddof=1)
    r_sigma = float(sd_c / sd_s) if sd_s > 0 else None
    boot, undefined = [], 0
    for _ in range(B):
        idx = rng.integers(0, 6, 6)
        a, b = fc[idx].std(ddof=1), fs[idx].std(ddof=1)
        if b > 0:
            boot.append(a / b)
        else:
            undefined += 1
    loo = []
    for k in range(6):
        m = [i for i in range(6) if i != k]
        a, b = fc[m].std(ddof=1), fs[m].std(ddof=1)
        loo.append({"left_out_seed": SEEDS[k], "sd_cand": float(a), "sd_sf2": float(b),
                    "ratio": float(a / b) if b > 0 else None, "cand_lower": bool(a < b),
                    "mean_cand": float(fc[m].mean()), "mean_sf2": float(fs[m].mean())})
    auc_c = [r["far_auc"] for r in per["READOUT"]]
    auc_s = [r["far_auc"] for r in per["SF2"]]
    auc_defined = all(isinstance(v, float) for v in auc_c + auc_s)
    d_auc = float(np.mean(auc_c) - np.mean(auc_s)) if auc_defined else "AUC_UNDEFINED"
    coll_c = float(np.mean([r["collapsed"] for r in per["READOUT"]]))
    coll_s = float(np.mean([r["collapsed"] for r in per["SF2"]]))
    c1 = r_sigma is not None and r_sigma <= 0.67
    c2 = auc_defined and d_auc >= -0.02
    c3 = coll_c <= coll_s
    c4 = sum(x["cand_lower"] for x in loo) >= 5
    summary = {
        "candidate": "H28 READOUT (CAND_SF2_010)", "parent": "SF2", "seeds": SEEDS,
        "status": "EXPLORATORY_STABILITY_AUDIT", "frozen_verdict_commit": "82b584d",
        "mean_far_acc": {"READOUT": float(fc.mean()), "SF2": float(fs.mean())},
        "sd_far_acc": {"READOUT": float(sd_c), "SF2": float(sd_s)},
        "worst_seed_far_acc": {"READOUT": float(fc.min()), "SF2": float(fs.min())},
        "R_sigma": r_sigma, "R_sigma_boot95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
        "R_sigma_boot_undefined": undefined,
        "mean_far_auc": {"READOUT": float(np.mean(auc_c)) if auc_defined else None,
                         "SF2": float(np.mean(auc_s)) if auc_defined else None},
        "sd_far_auc": {"READOUT": float(np.std(auc_c, ddof=1)) if auc_defined else None,
                       "SF2": float(np.std(auc_s, ddof=1)) if auc_defined else None},
        "delta_mean_far_auc": d_auc,
        "collapse_threshold_best_val": COLLAPSE, "val_majority_realised": VAL_MAJORITY,
        "collapse_count": {"READOUT": int(coll_c * 6), "SF2": int(coll_s * 6)},
        "collapse_rate": {"READOUT": coll_c, "SF2": coll_s},
        "leave_one_seed_out": loo,
        "criteria": {"1_R_sigma_le_0.67": c1, "2_delta_far_auc_ge_-0.02": c2,
                     "3_collapse_rate_le_SF2": c3, "4_loo_ge_5_of_6": c4},
        "STABILITY_MECHANISM_CANDIDATE": bool(c1 and c2 and c3 and c4),
    }
    out_path.write_text(json.dumps({"summary": summary, "per_seed": per}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
