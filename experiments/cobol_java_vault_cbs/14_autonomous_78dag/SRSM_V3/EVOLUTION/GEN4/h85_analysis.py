#!/usr/bin/env python3
"""H85 analysis (H85 card sections 4-5). Inference only; per-run frozen definitions are the h74_analysis functions with the 2L generator,
pointed at RESULTS_H85; new: main accuracy by queried role and the H84-style query-letter ablation on far DIAG items.
Usage (WSL venv): python h85_analysis.py          -> GEN4/RESULTS_H85/H85_ANALYSIS.json (refuses overwrite)
                  python h85_analysis.py --check  -> test branch() and the DIAG role / ablation construction, write nothing"""
from __future__ import annotations

import hashlib
import json
import random
import sys

import numpy as np
import torch

import h68_analysis as H
import h74_analysis as A
import ld_h85 as E
from h66_analysis import learned_by

G2, GC, T = E.G2, A.GC, E.T
H.G = A.G = G2
RES = A.HERE / "RESULTS_H85"
OUT = RES / "H85_ANALYSIS.json"
CELLS, SEEDS = E.CELLS, E.SEEDS
LETTERS = sorted(set("".join(G2.IDS)))
ACC_H_MIN, NONE_MAX = 0.80, 0.40


def digests(token_lists):
    """As h81_analysis.digests (not imported: importing it loads ld_h81, which patches ld_h68)."""
    return {hashlib.sha256(" ".join(t).encode()).digest() for t in token_lists}


def branch(k2_d3):
    if k2_d3 >= 4:
        return "Q1", "TWO_LETTER_REGIME_D3"
    if k2_d3 >= 2:
        return "Q2", "TWO_LETTER_INCONCLUSIVE_D3"
    return "Q3", "TWO_LETTER_NOT_REACHED_D3"


def diag(cell):
    """The DIAG items h74_analysis.analyse draws (same RNG name, 2L generator), with meta."""
    rng = random.Random(f"MTv3d-diag-{cell}")
    return [G2.example_v3(rng, cell, with_meta=True) for _ in range(H.N_DIAG)]


def ablations(items):
    rng = random.Random("H85-qablate")
    out = {"KEEP_1": [], "KEEP_2": [], "NONE": []}
    for (t, *_), meta in items:
        q = G2.query(t)
        used = set("".join(G2.row_ids(t, s)[2] for s in meta["centre_slots"]))
        free = [c for c in LETTERS if c not in used]
        r1, r2 = rng.choice(free), rng.choice(free)
        out["KEEP_1"].append(A.with_query(t, (q[0], r2)))
        out["KEEP_2"].append(A.with_query(t, (r1, q[1])))
        out["NONE"].append(A.with_query(t, (r1, r2)))
    return out


def far_items(cell):
    return [e for e in diag(cell) if e[0][3]]


def measure(cell, seed, items, abl):
    net = A.load(cell, seed)
    y = np.array([e[0][1] for e in items]); role = np.array([e[1]["role"] for e in items])
    with torch.no_grad():
        ok = A.infer(net, [e[0][0] for e in items])[0].argmax(1) == y
        res = {"full": A.prop(ok), "by_role": {r: A.prop(ok[role == r]) for r in G2.ROLES}}
        res["ablation"] = {k: A.prop(A.infer(net, v)[0].argmax(1) == y) for k, v in abl.items()}
    return res


def audit(cell):
    ref = {"dev": digests(t for t, *_ in E.make("dev", cell, T.N_DEV)), "test": digests(t for t, *_ in E.make("test", cell, T.N_TEST)),
           "diag": digests(e[0][0] for e in diag(cell))}
    out = {}
    for s in SEEDS:
        fresh = E.fresh_train(cell, s)
        side = json.loads((RES / f"H85_{cell}_s{s}_train_fp.json").read_text())
        assert side["n"] == T.N_TRAIN and side["fingerprint"] == GC.fingerprint([(" ".join(t), y) for t, y, *_ in fresh]), (cell, s)
        f = digests(t for t, *_ in fresh)
        out[s] = {"fingerprint": side["fingerprint"], "n_unique": len(f)} | {f"overlap_{k}": len(f & v) for k, v in ref.items()}
    return out


def check():
    assert [branch(k)[0] for k in (0, 1, 2, 3, 4, 5)] == ["Q3", "Q3", "Q2", "Q2", "Q1", "Q1"]
    for cell in CELLS:
        items = far_items(cell)
        abl = ablations(items)
        for i, ((t, *_), meta) in enumerate(items[:2000]):
            q = G2.query(t)
            assert G2.query(abl["KEEP_1"][i])[0] == q[0] and G2.query(abl["KEEP_2"][i])[1] == q[1]
            cent = {G2.row_ids(t, s)[2] for s in meta["centre_slots"]}
            assert not set(G2.query(abl["NONE"][i])) & set("".join(cent)) and abl["NONE"][i][:-2] == t[:-2]
        roles = {r: sum(e[1]["role"] == r for e in items) for r in G2.ROLES}
        print("CHECK", cell, len(items), roles, flush=True)
    print("CHECK OK", flush=True)


def main():
    if "--check" in sys.argv:
        check()
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in CELLS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    torch.set_num_threads(6)
    data = {c: audit(c) for c in CELLS}
    A.RES = RES
    runs = {c: [A.analyse(c, s) for s in SEEDS] for c in CELLS}
    for c in CELLS:
        items = far_items(c)
        abl = ablations(items)
        for r in runs[c]:
            r["two_letter"] = measure(c, r["seed"], items, abl)
            r["TWO_LETTER"] = r["primary"]["class"] == "LEARNABLE" and r["two_letter"]["by_role"]["H"]["p"] >= ACC_H_MIN
    k = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in runs.items()}
    k2 = {c: sum(r["TWO_LETTER"] for r in rs) for c, rs in runs.items()}
    bc, bl = branch(k2["D3"])
    flags = [["ONE_LETTER_PLATEAU", c, r["seed"]] for c in CELLS for r in runs[c] if r["primary"]["class"] == "LEARNABLE" and not r["TWO_LETTER"]]
    if k2["D5"] >= 4:
        flags.append(["D5_2L_MAJORITY"])
    if k2["D5"] == 0:
        flags.append(["D5_2L_NONE"])
    flags += [["UNLOCALIZED_LEARNER", c, r["seed"]] for c in CELLS for r in runs[c] if r["TWO_LETTER"]
              and (r["secondary"]["class"] != "LOCALIZED" or r["secondary"]["main_acc_vs_variant_oracle"] < 0.80)]
    flags += [["QUERY_FREE_ROUTE", c, r["seed"]] for c in CELLS for r in runs[c] if r["two_letter"]["ablation"]["NONE"]["p"] >= NONE_MAX]
    flags += [["DATA_OVERLAP", c, s] for c in CELLS for s, a in data[c].items() if a["overlap_dev"] or a["overlap_test"] or a["overlap_diag"]]
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H85_TWO_LETTER_CARD.md", "generator": G2.VERSION, "runs": runs, "summary": {c: A.summary(rs) for c, rs in runs.items()},
           "k_learnable_by_cell": k, "k2_two_letter_by_cell": k2, "branch": bc, "label": bl, "flags": flags, "data_audit": data,
           "cumulative_learnable_ckpt": {str(t): sum(learned_by(v, t) for v in curves.values()) for t in range(1000, 24001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H85/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, k, k2, flush=True)


if __name__ == "__main__":
    main()
