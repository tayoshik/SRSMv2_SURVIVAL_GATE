#!/usr/bin/env python3
"""H81 analysis (H81 card sections 1-3). Inference only; per-run definitions are the h74_analysis functions, pointed at RESULTS_H81.
Usage (WSL venv): python h81_analysis.py          -> GEN4/RESULTS_H81/H81_ANALYSIS.json (refuses overwrite)
                  python h81_analysis.py --check  -> test branch() and audit D3 seed 6 training items, write nothing"""
from __future__ import annotations

import hashlib
import json
import random
import sys

import torch

import h74_analysis as A
import ld_h81 as D
from h66_analysis import learned_by

G, GC, T = A.G, A.GC, D.T
RES = A.HERE / "RESULTS_H81"
OUT = RES / "H81_ANALYSIS.json"
H66 = A.HERE / "RESULTS_H66" / "H66_ANALYSIS.json"
CELLS, SEEDS = D.CELLS, D.SEEDS


def branch(k_d3):
    if k_d3 >= 4:
        return "C1", "FRESH_SEED_CONFIRMED_D3"
    if k_d3 >= 2:
        return "C2", "PARTIAL_FRESH_SEED_SUPPORT_D3"
    return "C3", "NOT_CONFIRMED_D3"


def digests(token_lists):
    return {hashlib.sha256(" ".join(t).encode()).digest() for t in token_lists}


def audit(cell, seeds, check_sidecar=True):
    ref = {"original_train": digests(t for t, *_ in D._make("train", cell, T.N_TRAIN)),
           "dev": digests(t for t, *_ in D._make("dev", cell, T.N_DEV)),
           "test": digests(t for t, *_ in D._make("test", cell, T.N_TEST))}
    rng = random.Random(f"MTv3d-diag-{cell}")
    ref["diag"] = digests(G.example_v3(rng, cell, with_meta=True)[0][0] for _ in range(A.H.N_DIAG))
    out = {}
    for s in seeds:
        fresh = D.fresh_train(cell, s)
        fp = GC.fingerprint([(" ".join(t), y) for t, y, *_ in fresh])
        if check_sidecar:
            side = json.loads((RES / f"H81_{cell}_s{s}_train_fp.json").read_text())
            assert side["fingerprint"] == fp and side["train_rng"] == D.train_name(cell, s), (cell, s)
        f = digests(t for t, *_ in fresh)
        out[s] = {"fingerprint": fp, "n_unique": len(f)} | {f"overlap_{k}": len(f & v) for k, v in ref.items()}
    return out


def main():
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in (0, 1, 2, 3, 4, 5)] == ["C3", "C3", "C2", "C2", "C1", "C1"]
        print("CHECK OK", audit("D3", [6], check_sidecar=False), flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in CELLS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    torch.set_num_threads(6)
    data = {c: audit(c, SEEDS) for c in CELLS}
    A.RES = RES
    runs = {c: [A.analyse(c, s) for s in SEEDS] for c in CELLS}
    kc = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in runs.items()}
    bc, bl = branch(kc["D3"])
    flags = []
    if kc["D5"] >= 4:
        flags.append(["D5_MAJORITY"])
    if kc["D5"] == 0:
        flags.append(["D5_NONE"])
    flags += [["UNLOCALIZED_LEARNER", c, r["seed"]] for c in CELLS for r in runs[c] if r["primary"]["class"] == "LEARNABLE"
              and (r["secondary"]["class"] != "LOCALIZED" or r["secondary"]["main_acc_vs_variant_oracle"] < 0.80)]
    flags += [["DATA_OVERLAP", c, s] for c in CELLS for s, a in data[c].items() if a["overlap_dev"] or a["overlap_test"] or a["overlap_diag"]]
    h66 = json.loads(H66.read_text())["runs"]
    pooled = {c: {"k_of_10": kc[c] + sum(r["primary"]["class"] == "LEARNABLE" for r in h66[c]), "summary": A.summary(h66[c] + runs[c])} for c in CELLS}
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H81_FRESH_SEED_CARD.md", "runs": runs, "summary": {c: A.summary(rs) for c, rs in runs.items()},
           "k_by_cell": kc, "branch": bc, "label": bl, "flags": flags, "data_audit": data, "pooled_with_h66_descriptive": pooled,
           "cumulative_learnable_ckpt": {str(t): sum(learned_by(v, t) for v in curves.values()) for t in range(1000, 24001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H81/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, kc, flush=True)


if __name__ == "__main__":
    main()
