#!/usr/bin/env python3
"""DOE-N1 frozen analysis (PREREGISTRATION.md). Run once after all arms are evaluated.
Usage: python doe_n1_analyze.py RESULTS_DIR [OUT_DIR]  -> RESULTS.csv, RESULTS.json, EFFECTS.json, PHASE_DIAGRAMS/
"""
import csv
import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("S_STAR", "SF2", "T_LOCAL", "T_GLOBAL")
FOCAL = ("SF2", "S_STAR")
F = "ABCDEFG"
MES, B, SEED = 0.05, 10000, 20261008
CHAINS = {"AxB": "AB", "AxC": "AC", "BxE": "BE", "CxF": "CF", "ExG": "EG", "AxE": "AE", "BxF": "BF"}
PHASE = (("B", "A", "distance x density"), ("B", "C", "distance x contradiction"),
         ("D", "C", "distractors x contradiction"), ("E", "G", "path dependence x dynamic state"))


def load(res):
    cells = list(csv.DictReader(open(HERE / "DESIGN_MATRIX.csv")))
    sc, tw, meta = {}, {}, {}
    for a in ARMS:
        sc[a] = {r["scenario_id"]: r for r in map(json.loads, open(res / f"N1_{a}_test_scores.jsonl"))}
        tw[a] = {r["twin_of"]: r for r in map(json.loads, open(res / f"N1_{a}_twins_scores.jsonl"))}
        meta[a] = json.load(open(res / f"N1_{a}_train_meta.json"))
    return cells, sc, tw, meta


def correct(r):
    return float(r["pred"] == r["label"])


def main():
    res = Path(sys.argv[1])
    OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE  # a scratch OUT is used only for fixture tests
    OUT.mkdir(parents=True, exist_ok=True)
    cells, sc, tw, meta = load(res)
    rng = np.random.default_rng(SEED)
    ids = {c["cell"]: sorted(k for k, r in sc["T_GLOBAL"].items() if r["cell"] == c["cell"]) for c in cells}
    fam = {c["cell"]: np.array([sc["T_GLOBAL"][k]["family"] == "FAM3" for k in ids[c["cell"]]]) for c in cells}
    X = {a: {c: np.array([correct(sc[a][k]) for k in ids[c]]) for c in ids} for a in ARMS}
    boot_idx = {c: rng.integers(0, len(ids[c]), size=(B, len(ids[c]))) for c in ids}
    bm = {a: {c: X[a][c][boot_idx[c]].mean(1) for c in ids} for a in ARMS}   # [B] per cell

    conv = {a: ("CONVERGENCE_NOT_ESTABLISHED" if (meta[a]["stopped"] == "cap" and meta[a]["best_epoch"] == meta[a]["epochs_run"] - 1)
                else "CONVERGED_BY_RULE") for a in ARMS}
    rows, out_cells = [], {}
    for c in cells:
        cid = c["cell"]
        incomplete = c["F"] == "1"
        rec = {"cell": cid, "kind": c["kind"], **{f: int(c[f]) for f in F},
               "primary": "R2_correct_OPEN" if incomplete else "R1_accuracy"}
        for a in ARMS:
            rec[a] = float(X[a][cid].mean())
        for foc in FOCAL:
            for comp in ("T_GLOBAL", "T_LOCAL"):
                d = bm[foc][cid] - bm[comp][cid]
                key = f"{foc}-{comp}"
                rec[f"d_{key}"] = rec[foc] - rec[comp]
                rec[f"ci_{key}"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
                rec[f"fam_{key}"] = {fn: float(X[foc][cid][m].mean() - X[comp][cid][m].mean())
                                     for fn, m in (("FAM3", fam[cid]), ("FAM4", ~fam[cid]))}
        for foc in FOCAL:
            d, ci = rec[f"d_{foc}-T_GLOBAL"], rec[f"ci_{foc}-T_GLOBAL"]
            uninf = max(rec[foc], rec["T_GLOBAL"]) < 0.60
            stable = all(v > 0 for v in rec[f"fam_{foc}-T_GLOBAL"].values())
            rec[f"label_{foc}"] = ("UNINFORMATIVE" if uninf else
                                   "PROMISING_PENDING_HOSTILE" if (d >= MES and stable) else
                                   f"{foc}-favored" if (d >= MES and ci[0] > 0) else
                                   "T_GLOBAL-favored" if (d <= -MES and ci[1] < 0) else "indistinguishable")
            rec[f"access_{foc}"] = ("ACCESS_ADVANTAGE" if rec[f"d_{foc}-T_LOCAL"] >= MES and abs(d) < MES else
                                    "REASONING_CANDIDATE" if d >= MES else "none")
        # secondary responses
        items = [sc["SF2"][k] for k in ids[cid]]
        for a in ARMS:
            rs = [sc[a][k] for k in ids[cid]]
            rec[f"R3_{a}"] = float(np.mean([r["pred"] == "YES" for r in rs if r["label"] != "YES"])) if any(r["label"] != "YES" for r in rs) else None
            if not incomplete:
                p = np.array([r["p_yes"] for r in rs]); y = np.array([r["label"] == "YES" for r in rs], float)
                bins = np.minimum((p * 10).astype(int), 9)
                rec[f"R4_{a}"] = float(sum(abs(p[bins == b].mean() - y[bins == b].mean()) * (bins == b).mean() for b in range(10) if (bins == b).any()))
                if c["E"] == "1":
                    rec[f"R5_{a}"] = float(np.mean([correct(sc[a][k]) * correct(tw[a][k]) for k in ids[cid] if k in tw[a]]))
                if c["G"] == "1":
                    rr = [correct(r) for r in rs if r["label"] == "NO"]
                    rec[f"R9_{a}"] = float(np.mean(rr)) if rr else None
                first = [correct(r) for r in rs if r["relevant_lines"][0] < np.median([x["relevant_lines"][0] for x in rs])]
                last = [correct(r) for r in rs if r["relevant_lines"][0] >= np.median([x["relevant_lines"][0] for x in rs])]
                rec[f"R6_{a}"] = float(np.mean(first) - np.mean(last)) if first and last else None
        del items
        rows.append(rec); out_cells[cid] = rec

    frac = [c for c in cells if c["kind"] == "fraction"]
    sign = {c["cell"]: {f: 1 if c[f] == "1" else -1 for f in F} for c in frac}

    def effect(term, foc, comp="T_GLOBAL", fam_mask=None):
        s = {cid: np.prod([sign[cid][t] for t in term]) for cid in sign}
        hi = np.mean([(out_cells[cid][foc] - out_cells[cid][comp]) for cid in sign if s[cid] > 0])
        lo = np.mean([(out_cells[cid][foc] - out_cells[cid][comp]) for cid in sign if s[cid] < 0])
        bd = np.mean([(bm[foc][cid] - bm[comp][cid]) * (1 if s[cid] > 0 else 0) for cid in sign], 0) * 2 - \
             np.mean([(bm[foc][cid] - bm[comp][cid]) * (1 if s[cid] < 0 else 0) for cid in sign], 0) * 2
        fams = {}
        for fn, use3 in (("FAM3", True), ("FAM4", False)):
            def dm(cid):
                m = fam[cid] if use3 else ~fam[cid]
                return X[foc][cid][m].mean() - X[comp][cid][m].mean()
            fams[fn] = float(np.mean([dm(c) for c in sign if s[c] > 0]) - np.mean([dm(c) for c in sign if s[c] < 0]))
        eff = hi - lo
        ci = [float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))]
        credible = eff >= MES and ci[0] > 0 and all(v > 0 for v in fams.values()) and \
            any(out_cells[c][f"d_{foc}-{comp}"] > 0 for c in sign if s[c] > 0)
        crossover = lo <= 0 and hi >= MES and all(v > 0 for v in fams.values())
        return {"effect": float(eff), "ci95": ci, "mean_d_high": float(hi), "mean_d_low": float(lo), "by_family": fams,
                "credible_signal": bool(credible), "monotone_crossover": bool(crossover and ci[0] > 0)}

    effects = {}
    for foc in FOCAL:
        effects[foc] = {"main": {f: effect(f, foc) for f in F},
                        "interaction_chains": {k: effect(v, foc) for k, v in CHAINS.items()},
                        "degradation_R7_R8": {a: {"D": float(np.mean([out_cells[c][a] for c in sign if sign[c]["D"] > 0]) - np.mean([out_cells[c][a] for c in sign if sign[c]["D"] < 0])),
                                                  "B": float(np.mean([out_cells[c][a] for c in sign if sign[c]["B"] > 0]) - np.mean([out_cells[c][a] for c in sign if sign[c]["B"] < 0]))} for a in ARMS}}

    # mechanical niche selection (pending hostile review)
    prom = sorted([r for r in rows if r["label_SF2"] == "PROMISING_PENDING_HOSTILE"], key=lambda r: -r["d_SF2-T_GLOBAL"])
    primary = prom[0]["cell"] if prom else None
    secondary = None
    for r in prom[1:]:
        if sum(r[f] != out_cells[primary][f] for f in F) >= 2:
            secondary = r["cell"]; break
    if primary and not secondary:
        cands = [(k, v) for grp in ("main", "interaction_chains") for k, v in effects["SF2"][grp].items() if v["credible_signal"] or v["monotone_crossover"]]
        secondary = max(cands, key=lambda kv: kv[1]["effect"])[0] if cands else None
    any_signal = bool(prom) or any(v["credible_signal"] or v["monotone_crossover"] for grp in ("main", "interaction_chains") for v in effects["SF2"][grp].values())
    verdict = "CANDIDATE_NICHE_PENDING_HOSTILE_REVIEW" if any_signal else "NO_CREDIBLE_SF2_SIGNAL__STOP_RULE"

    # phase diagrams (SVG)
    pd = OUT / "PHASE_DIAGRAMS"; pd.mkdir(exist_ok=True)
    phase = {}
    for fy, fx, title in PHASE:
        grid = {}
        for vy, vx in itertools.product((0, 1), repeat=2):
            cs = [c for c in sign if (sign[c][fy] > 0) == vy and (sign[c][fx] > 0) == vx]
            d = float(np.mean([out_cells[c]["d_SF2-T_GLOBAL"] for c in cs]))
            bd = np.mean([bm["SF2"][c] - bm["T_GLOBAL"][c] for c in cs], 0)
            lo, hi = float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))
            best = max(np.mean([out_cells[c]["SF2"] for c in cs]), np.mean([out_cells[c]["T_GLOBAL"] for c in cs]))
            lab = ("uninformative" if best < 0.60 else "SF2-favored" if d >= MES and lo > 0 else
                   "T_global-favored" if d <= -MES and hi < 0 else "indistinguishable")
            grid[f"{fy}{vy}{fx}{vx}"] = {"delta": d, "ci95": [lo, hi], "label": lab, "cells": cs}
        phase[title] = grid
        col = {"SF2-favored": "#9467bd", "T_global-favored": "#2ca02c", "indistinguishable": "#dddddd", "uninformative": "#ffffff"}
        s = ['<svg xmlns="http://www.w3.org/2000/svg" width="420" height="330" font-family="sans-serif" font-size="12">',
             '<rect width="420" height="330" fill="white"/>', f'<text x="10" y="20" font-size="14">Δ = SF2 − T_global: {title}</text>']
        for (vy, vx) in itertools.product((0, 1), repeat=2):
            g = grid[f"{fy}{vy}{fx}{vx}"]
            x0, y0 = 90 + 150 * vx, 50 + 120 * (1 - vy)
            s.append(f'<rect x="{x0}" y="{y0}" width="145" height="115" fill="{col[g["label"]]}" stroke="#333"/>')
            s.append(f'<text x="{x0 + 8}" y="{y0 + 40}">Δ {g["delta"]:+.3f}</text>')
            s.append(f'<text x="{x0 + 8}" y="{y0 + 60}">[{g["ci95"][0]:+.3f}, {g["ci95"][1]:+.3f}]</text>')
            s.append(f'<text x="{x0 + 8}" y="{y0 + 80}">{g["label"]}</text>')
        s += [f'<text x="150" y="310">{fx}=0</text>', f'<text x="300" y="310">{fx}=1</text>',
              f'<text x="20" y="110">{fy}=1</text>', f'<text x="20" y="230">{fy}=0</text>', "</svg>"]
        (pd / f"{fy}x{fx}.svg").write_text("\n".join(s), encoding="utf-8")

    lc = OUT / "LEARNING_CURVES"; lc.mkdir(exist_ok=True)
    for a in ARMS:
        (lc / f"{a}.json").write_text(json.dumps({k: meta[a][k] for k in ("curve", "epochs_run", "best_epoch", "best_val_acc", "stopped")}, indent=1) + "\n")
    keys = ["cell", "kind", *F, "primary", *ARMS, "d_SF2-T_GLOBAL", "d_SF2-T_LOCAL", "d_S_STAR-T_GLOBAL", "label_SF2", "label_S_STAR", "access_SF2"]
    with open(OUT / "RESULTS.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(keys)
        for r in rows:
            w.writerow([round(r[k], 4) if isinstance(r[k], float) else r[k] for k in keys])
    (OUT / "RESULTS.json").write_text(json.dumps({"artifact": "DOE_N1_RESULTS", "convergence": conv, "cells": out_cells,
                                                   "phase_diagrams": phase, "niche_primary": primary, "niche_secondary": secondary,
                                                   "verdict": verdict}, indent=1) + "\n")
    (OUT / "EFFECTS.json").write_text(json.dumps({"artifact": "DOE_N1_EFFECTS", "alias_note": "Resolution IV; chains AB=CD=-EF, AC=BD=FG, BE=-AF=-CG, CF=AG=-DE, EG=-BC=-AD",
                                                   "effects": effects}, indent=1) + "\n")
    print(json.dumps({"verdict": verdict, "primary": primary, "secondary": secondary, "convergence": conv}))


if __name__ == "__main__":
    main()
