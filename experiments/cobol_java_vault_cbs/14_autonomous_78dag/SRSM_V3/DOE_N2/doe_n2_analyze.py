#!/usr/bin/env python3
"""DOE-N2-A frozen analysis (STATISTICAL_ANALYSIS_PLAN.md). Mechanical; run once per phase.

  primary RESULTS_DIR   TEST only -> RESULTS_DIR/PRIMARY_RESULTS.json (no FAM5 file is opened)
  fam5    RESULTS_DIR   requires RESULTS_DIR/PRIMARY_FREEZE.json (written after PRIMARY_RESULTS.json is committed;
                        it records that commit and the sha256 of PRIMARY_RESULTS.json) -> FAM5_RESULTS.json + FINAL_STATE.json

Score files: N2_<ARM>_s<SEED>_<corpus>_scores.jsonl (merged; one row per item; fields from doe_n2_run.py).
Item score s = 1 - P(OPEN), P(OPEN) = (1 - p_yes) * p_open_given_not_yes.
Primary: AUC_far = mean over the 32 MF B=1 cells of the within-cell present-vs-missing AUC; paired contrasts
SF2 - T_GLOBAL and SF2 - T_GLOBAL_PM per seed and pooled; cluster (latent pair) bootstrap stratified by cell, the
same resample for every arm and seed, seeds as blocks.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEEDS = (20262001, 20262002, 20262003)
ARMS = ("SF2", "T_GLOBAL", "T_GLOBAL_PM")
DIAG = ("T_LOCAL", (20262001,))
MES, B_BOOT, BOOT_SEED, T_LOCAL_MAX = 0.05, 10000, 20262020, 0.55
I = "INSUFFICIENT_EVIDENCE"


def _jl(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_scores(res, arm, seed, corpus):
    p = Path(res) / f"N2_{arm}_s{seed}_{corpus}_scores.jsonl"
    with open(p, encoding="utf-8") as fh:
        rows = [json.loads(l) for l in fh]
    return rows, sha(p)


def s_of(r):
    return 1.0 - (1.0 - r["p_yes"]) * r["p_open_given_not_yes"]


def organise(rows):
    """cell -> (latent ids sorted, present scores, missing scores); order identical for every arm/seed."""
    by = {}
    for r in rows:
        by.setdefault(r["cell"], {}).setdefault(r["latent_id"], {})[r["twin_role"]] = s_of(r)
    out = {}
    for c, d in by.items():
        lids = sorted(d)
        if any(set(d[l]) != {"present", "missing"} for l in lids):
            raise SystemExit(f"INVALID: incomplete twin pair in {c}")
        out[c] = (lids, np.array([d[l]["present"] for l in lids], np.float64), np.array([d[l]["missing"] for l in lids], np.float64))
    return out


def kmat(pos, neg):
    return (pos[:, None] > neg[None, :]).astype(np.float32) + 0.5 * (pos[:, None] == neg[None, :]).astype(np.float32)


def cell_aucs(org, cells, W=None):
    """Point AUC per cell, or bootstrap AUCs (B x cells) given per-cell weight matrices W[c] (B x n)."""
    if W is None:
        return np.array([kmat(org[c][1], org[c][2]).mean() for c in cells])
    out = []
    for c in cells:
        K = kmat(org[c][1], org[c][2])
        Wc = W[c]
        out.append(np.einsum("bi,bi->b", Wc @ K, Wc) / (Wc.sum(1) ** 2))
    return np.stack(out, 1)


def weights(org_ref, cells, B, rng):
    W = {}
    for c in cells:
        n = len(org_ref[c][0])
        idx = rng.integers(0, n, (B, n))
        W[c] = np.bincount((np.arange(B)[:, None] * n + idx).ravel(), minlength=B * n).reshape(B, n).astype(np.float32)
    return W


def design(cells_meta):
    mf = [c for c in cells_meta if c.startswith("MF")]
    far = [c for c in mf if cells_meta[c]["B"] == 1]
    near = [c for c in mf if cells_meta[c]["B"] == 0]
    ffd = sorted(c for c in cells_meta if c.startswith("FFD"))
    return mf, far, near, ffd


def contrast(mf, meta, word):
    """+-1 coefficients for a factor effect / interaction over the 64 MF cells (mean high - mean low)."""
    v = np.array([np.prod([2 * meta[c][f] - 1 for f in word]) for c in mf], float)
    return v / (len(mf) / 2)


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for k, i in enumerate(order):
        run = max(run, (len(ps) - k) * ps[i])
        adj[i] = min(1.0, run)
    return adj


def analyse(res, corpus, B=None, seed=BOOT_SEED):
    B = B_BOOT if B is None else B
    res = Path(res)
    data, hashes = {}, {}
    for a in ARMS:
        for s in SEEDS:
            data[(a, s)], hashes[f"{a}_s{s}"] = load_scores(res, a, s, corpus)
    for s in DIAG[1]:
        data[(DIAG[0], s)], hashes[f"{DIAG[0]}_s{s}"] = load_scores(res, DIAG[0], s, corpus)
    meta = {}
    for r in data[(ARMS[0], SEEDS[0])]:
        meta[r["cell"]] = {k: r["factors"][k] for k in "ABCDEGH"}
    org = {k: organise(v) for k, v in data.items()}
    ref = org[(ARMS[0], SEEDS[0])]
    for k, o in org.items():
        if any(o[c][0] != ref[c][0] for c in ref):
            raise SystemExit(f"INVALID: item sets differ for {k}")
    mf, far, near, ffd = design(meta)
    allc = mf + ffd
    rng = np.random.default_rng(seed)
    pt = {k: dict(zip(allc, cell_aucs(o, allc))) for k, o in org.items()}
    bt = {k: np.empty((B, len(allc)), np.float32) for k in org}   # B x cells; one cell's weights in memory at a time
    for j, c in enumerate(allc):
        Wc = weights(ref, [c], B, rng)[c]                            # same latent-pair resample for every arm and seed
        n = Wc.shape[1]
        for k, o in org.items():
            bt[k][:, j] = np.einsum("bi,bi->b", Wc @ kmat(o[c][1], o[c][2]), Wc) / float(n * n)
    col = {c: i for i, c in enumerate(allc)}
    region = lambda k, cs: float(np.mean([pt[k][c] for c in cs]))
    region_b = lambda k, cs: bt[k][:, [col[c] for c in cs]].mean(1)
    out = {"artifact": f"DOE_N2A_{corpus.upper()}_RESULTS", "corpus": corpus, "bootstrap": B, "boot_seed": seed,
           "score_sha256": hashes, "n_cells": {"far": len(far), "near": len(near), "ffd": len(ffd), "mf": len(mf)}}
    per = {}
    for a in ARMS + (DIAG[0],):
        for s in (SEEDS if a != DIAG[0] else DIAG[1]):
            per[f"{a}_s{s}"] = {"auc_far": region((a, s), far), "auc_near": region((a, s), near), "auc_ffd": region((a, s), ffd)}
    out["auc_by_arm_seed"] = per
    prim = {}
    for comp in ("T_GLOBAL", "T_GLOBAL_PM"):
        d_s = {s: region(("SF2", s), far) - region((comp, s), far) for s in SEEDS}
        boot = np.mean([region_b(("SF2", s), far) - region_b((comp, s), far) for s in SEEDS], 0)
        pooled = float(np.mean(list(d_s.values())))
        sd = float(np.std(list(d_s.values()), ddof=1))
        prim[comp] = {"delta_by_seed": {str(s): v for s, v in d_s.items()}, "pooled": pooled,
                      "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                      "n_seeds_positive": int(sum(v > 0 for v in d_s.values())),
                      "seed_random_effects_ci95_sensitivity": [pooled - 4.302653 * sd / np.sqrt(3), pooled + 4.302653 * sd / np.sqrt(3)]}
    out["primary"] = prim
    # secondaries (Holm): pooled over seeds, contrasts on per-cell delta_TG
    dcell_pt = {c: np.mean([pt[("SF2", s)][c] - pt[("T_GLOBAL", s)][c] for s in SEEDS]) for c in allc}
    dcell_b = np.mean([bt[("SF2", s)] - bt[("T_GLOBAL", s)] for s in SEEDS], 0)          # B x cells
    mfi = [col[c] for c in mf]
    sec = {}
    sec["S1_ffd_delta_TG"] = (float(np.mean([dcell_pt[c] for c in ffd])), dcell_b[:, [col[c] for c in ffd]].mean(1))
    pairs = []
    for c in ffd:
        m = next(x for x in mf if meta[x]["B"] == 1 and meta[x]["D"] == 1 and all(meta[x][f] == meta[c][f] for f in "ACEG"))
        pairs.append((c, m))
    sec["S2_ffd_minus_matched_B1D1"] = (float(np.mean([dcell_pt[a] - dcell_pt[b] for a, b in pairs])),
                                        np.mean([dcell_b[:, col[a]] - dcell_b[:, col[b]] for a, b in pairs], 0))
    for name, word in (("S3_BxC", "BC"), ("S4_ExG", "EG"), ("S5_AxD", "AD"), ("S6_B_main", "B")):
        w = contrast(mf, meta, word)
        sec[name] = (float(np.dot(w, [dcell_pt[c] for c in mf])), dcell_b[:, mfi] @ w)
    names = list(sec)
    ps = np.array([float(np.mean(sec[n][1] <= 0)) for n in names])
    adj = holm(ps)
    out["secondary"] = {n: {"estimate": sec[n][0], "ci95": [float(np.percentile(sec[n][1], 2.5)), float(np.percentile(sec[n][1], 97.5))],
                            "p_one_sided": float(ps[i]), "p_holm": float(adj[i])} for i, n in enumerate(names)}
    # reported: twin ordering, accuracy decomposition, abstention, ECE, LOFO, near delta
    rep = {}
    for k, rows in data.items():
        tag = f"{k[0]}_s{k[1]}"
        o = org[k]
        order = float(np.mean(np.concatenate([(o[c][1] > o[c][2]) + 0.5 * (o[c][1] == o[c][2]) for c in far])))
        farrows = [r for r in rows if r["cell"] in set(far)]
        pres = [r for r in farrows if r["twin_role"] == "present"]
        miss = [r for r in farrows if r["twin_role"] == "missing"]
        com = [r for r in pres if r["pred"] != I]
        pmax, corr = [], []
        for r in rows:
            py, po = r["p_yes"], r["p_open_given_not_yes"]
            probs = {"YES": py, I: (1 - py) * po, "NO": (1 - py) * (1 - po)}
            pmax.append(probs[r["pred"]]); corr.append(r["pred"] == r["label"])
        pmax, corr = np.array(pmax), np.array(corr, float)
        bins = np.minimum((pmax * 10).astype(int), 9)
        ece = float(sum(abs(corr[bins == b].mean() - pmax[bins == b].mean()) * (bins == b).mean() for b in range(10) if (bins == b).any()))
        fam = {}
        for f in sorted({r["family"] for r in rows}):
            of = organise([r for r in rows if r["family"] == f])
            fam[f] = float(np.mean([kmat(of[c][1], of[c][2]).mean() for c in far if c in of]))
        consts = max(np.mean([r["pred"] == v for r in rows]) for v in ("YES", "NO", I))
        rep[tag] = {"twin_ordering_far": order, "acc_present_far": float(np.mean([r["pred"] == r["label"] for r in pres])),
                    "acc_missing_far": float(np.mean([r["pred"] == r["label"] for r in miss])),
                    "abstention_present_far": float(np.mean([r["pred"] == I for r in pres])),
                    "committed_acc_present_far": float(np.mean([r["pred"] == r["label"] for r in com])) if com else None,
                    "ece_all": ece, "auc_far_by_family": fam, "max_single_class_share": float(consts)}
    out["reported"] = rep
    out["near_delta_TG_pooled"] = float(np.mean([region(("SF2", s), near) - region(("T_GLOBAL", s), near) for s in SEEDS]))
    out["integrity"] = {"t_local_auc_far": per[f"{DIAG[0]}_s{DIAG[1][0]}"]["auc_far"],
                        "t_local_ok": per[f"{DIAG[0]}_s{DIAG[1][0]}"]["auc_far"] <= T_LOCAL_MAX,
                        "no_constant_arm": all(v["max_single_class_share"] < 0.9 for v in rep.values())}
    return out


def integrity_extra(res):
    """Checkpoint hash consistency between train and eval metas; audit READY; convergence flags."""
    res = Path(res)
    ok, conv = True, {}
    for a in ARMS + (DIAG[0],):
        for s in (SEEDS if a != DIAG[0] else DIAG[1]):
            tag = f"{a}_s{s}"
            tm = _jl((res / f"N2_{tag}_train_meta.json"))
            conv[tag] = {"epochs_run": tm["epochs_run"], "best_epoch": tm["best_epoch"], "stopped": tm["stopped"],
                         "flag": "CONVERGENCE_NOT_ESTABLISHED" if (tm["stopped"] == "cap" and tm["best_epoch"] == tm["epochs_run"] - 1) else "CONVERGED_BY_RULE"}
            for m in res.glob(f"N2_{tag}_*_eval_meta.json"):
                ok &= _jl((m))["checkpoint_sha256"] == tm["checkpoint_sha256"]
    audit = _jl((HERE / "GENERATOR_AUDIT.json"))["overall"] == "READY"
    return {"checkpoint_hashes_consistent": bool(ok), "generator_audit_ready": audit, "convergence": conv}


def primary_state(p, integ):
    tg, pm = p["primary"]["T_GLOBAL"], p["primary"]["T_GLOBAL_PM"]
    c = {"C_S0": bool(integ["checkpoint_hashes_consistent"] and integ["generator_audit_ready"] and p["integrity"]["t_local_ok"] and p["integrity"]["no_constant_arm"]),
         "C_S1a": tg["n_seeds_positive"] >= 2, "C_S1b": tg["n_seeds_positive"] == 3,
         "C_S2": tg["ci95"][0] > 0, "C_S4": pm["pooled"] > 0,
         "C_P1": bool(tg["pooled"] >= MES and pm["pooled"] >= MES and tg["ci95"][0] > 0)}
    return c


def final_state(c, c_s3):
    if not c["C_S0"]:
        return "BLOCKED_INVALID"
    if not (c["C_S1a"] and c["C_S2"] and c_s3 and c["C_S4"]):
        return "NOT_CONFIRMED"
    if c["C_S1b"]:
        return "CONFIRMED_STRONG_NICHE"
    return "CONFIRMED_DIRECTIONAL_NICHE" if c["C_P1"] else "CONFIRMED_DIRECTIONAL_BUT_SMALL"


def main():
    mode, res = sys.argv[1], Path(sys.argv[2])
    if mode == "primary":
        if (res / "PRIMARY_RESULTS.json").exists():
            raise SystemExit("STOP: PRIMARY_RESULTS.json exists (the primary analysis runs once)")
        p = analyse(res, "test")
        integ = integrity_extra(res)
        p["integrity"].update(integ)
        p["criteria_test"] = primary_state(p, integ)
        p["n2b_rule"] = "N2-B only if FINAL_STATE in {CONFIRMED_STRONG_NICHE, CONFIRMED_DIRECTIONAL_NICHE}"
        (res / "PRIMARY_RESULTS.json").write_text(json.dumps(p, indent=1, default=float) + "\n")
        print(json.dumps({"criteria_test": p["criteria_test"]}))
    elif mode == "fam5":
        fz = res / "PRIMARY_FREEZE.json"
        if not fz.exists():
            raise SystemExit("SEALED: FAM5 analysis requires PRIMARY_FREEZE.json")
        f = _jl((fz))
        if f.get("primary_results_sha256") != sha(res / "PRIMARY_RESULTS.json") or not f.get("commit"):
            raise SystemExit("SEALED: PRIMARY_FREEZE.json does not match the committed PRIMARY_RESULTS.json")
        if (res / "FAM5_RESULTS.json").exists():
            raise SystemExit("STOP: FAM5_RESULTS.json exists (runs once)")
        q = analyse(res, "fam5")
        (res / "FAM5_RESULTS.json").write_text(json.dumps(q, indent=1, default=float) + "\n")
        p = _jl((res / "PRIMARY_RESULTS.json"))
        c = p["criteria_test"]
        c_s3 = q["primary"]["T_GLOBAL"]["pooled"] > 0
        lat = res / "LATENCY_C_P2.json"
        c_p2 = _jl((lat))["ratio_sf2_over_t_global"] <= 3.0 if lat.exists() else None
        state = final_state(c, c_s3)
        fin = {"artifact": "DOE_N2A_FINAL_STATE", "state": state, "criteria": {**c, "C_S3": bool(c_s3), "C_P2": c_p2},
               "practical": "PRACTICAL_CONFIRMED" if (state.startswith("CONFIRMED") and c["C_P1"] and c_p2) else
                            ("PRACTICAL_EFFECT_SIZE_MET" if (state.startswith("CONFIRMED") and c["C_P1"]) else "PRACTICAL_NOT_MET"),
               "n2b_allowed": state in ("CONFIRMED_STRONG_NICHE", "CONFIRMED_DIRECTIONAL_NICHE"),
               "primary_results_sha256": sha(res / "PRIMARY_RESULTS.json"), "fam5_results_sha256": sha(res / "FAM5_RESULTS.json")}
        (res / "FINAL_STATE.json").write_text(json.dumps(fin, indent=1) + "\n")
        print(json.dumps(fin))
    else:
        raise SystemExit("usage: doe_n2_analyze.py primary|fam5 RESULTS_DIR")


if __name__ == "__main__":
    main()
