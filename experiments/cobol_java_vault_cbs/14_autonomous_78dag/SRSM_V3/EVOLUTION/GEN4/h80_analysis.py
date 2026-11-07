#!/usr/bin/env python3
"""H80 analysis (H80 card sections 1-3). Inference only; per-run definitions are the h74_analysis functions, pointed at RESULTS_H80.
Usage (WSL venv): python h80_analysis.py          -> GEN4/RESULTS_H80/H80_ANALYSIS.json (refuses overwrite)
                  python h80_analysis.py --check  -> test branch(), write nothing"""
from __future__ import annotations

import json
import random
import sys

import torch

import h74_analysis as A
import ld_h80 as E
from h66_analysis import learned_by
from h81_analysis import digests

D, G, GC, T = E.D, A.G, A.GC, E.T
RES81 = A.HERE / "RESULTS_H81"
RES = A.HERE / "RESULTS_H80"
OUT = RES / "H80_ANALYSIS.json"
CELLS, SEEDS = D.CELLS, D.SEEDS
N_OLD = 131072


def branch(k_d3):
    if k_d3 >= 4:
        return "U1", "UPDATES_SUFFICIENT_SIGNAL_D3"
    if k_d3 >= 2:
        return "U2", "REPETITION_INCONCLUSIVE_D3"
    return "U3", "REPETITION_DEPENDENCE_SIGNAL_D3"


def fp(items):
    return GC.fingerprint([(" ".join(t), y) for t, y, *_ in items])


def audit(cell):
    ref = {"dev": digests(t for t, *_ in D._make("dev", cell, T.N_DEV)), "test": digests(t for t, *_ in D._make("test", cell, T.N_TEST))}
    rng = random.Random(f"MTv3d-diag-{cell}")
    ref["diag"] = digests(G.example_v3(rng, cell, with_meta=True)[0][0] for _ in range(A.H.N_DIAG))
    out = {}
    for s in SEEDS:
        fresh = D.fresh_train(cell, s, T.N_TRAIN)
        side = json.loads((RES / f"H81_{cell}_s{s}_train_fp.json").read_text())
        assert side["n"] == T.N_TRAIN and side["fingerprint"] == fp(fresh), (cell, s)
        h81 = json.loads((RES81 / f"H81_{cell}_s{s}_train_fp.json").read_text())["fingerprint"]
        f = digests(t for t, *_ in fresh)
        out[s] = {"fingerprint": side["fingerprint"], "first_131072_equal_h81": fp(fresh[:N_OLD]) == h81, "n_unique": len(f)} | \
                 {f"overlap_{k}": len(f & v) for k, v in ref.items()}
    return out


def main():
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in (0, 1, 2, 3, 4, 5)] == ["U3", "U3", "U2", "U2", "U1", "U1"]
        print("CHECK OK", T.N_TRAIN, flush=True)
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
    h81 = json.loads((RES81 / "H81_ANALYSIS.json").read_text())["runs"]
    kc = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in runs.items()}
    bc, bl = branch(kc["D3"])
    flags = []
    if kc["D5"] >= 4:
        flags.append(["D5_U_MAJORITY"])
    if kc["D5"] == 0:
        flags.append(["D5_U_NONE"])
    flags += [["UNLOCALIZED_LEARNER", c, r["seed"]] for c in CELLS for r in runs[c] if r["primary"]["class"] == "LEARNABLE"
              and (r["secondary"]["class"] != "LOCALIZED" or r["secondary"]["main_acc_vs_variant_oracle"] < 0.80)]
    flags += [["DATA_OVERLAP", c, s] for c in CELLS for s, a in data[c].items() if a["overlap_dev"] or a["overlap_test"] or a["overlap_diag"]]
    paired = {c: {str(r["seed"]): {"h81": q["primary"]["class"], "h80": r["primary"]["class"],
                                   "h81_first_learnable": q["onset"]["first_learnable_ckpt"], "h80_first_learnable": r["onset"]["first_learnable_ckpt"]}
                  for r, q in zip(runs[c], h81[c])} for c in CELLS}
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H80_UPDATES_REPETITION_CARD.md", "runs": runs, "summary": {c: A.summary(rs) for c, rs in runs.items()},
           "k_by_cell": kc, "branch": bc, "label": bl, "flags": flags, "data_audit": data, "paired_with_h81": paired,
           "cumulative_learnable_ckpt": {str(t): sum(learned_by(v, t) for v in curves.values()) for t in range(1000, 24001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H80/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, kc, flush=True)


if __name__ == "__main__":
    main()
