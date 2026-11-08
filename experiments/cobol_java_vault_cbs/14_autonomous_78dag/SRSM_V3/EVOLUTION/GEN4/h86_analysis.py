#!/usr/bin/env python3
"""H86 analysis (H86 card sections 1-3). Inference only; per-run measures are the h85_analysis ones (frozen h74_analysis definitions
plus role accuracy and query-letter ablation), pointed at RESULTS_H86; adds the H85 path comparison and per-run transitions.
Usage (WSL venv): python h86_analysis.py          -> GEN4/RESULTS_H86/H86_ANALYSIS.json (refuses overwrite)
                  python h86_analysis.py --check  -> test branch() and transition(), write nothing"""
from __future__ import annotations

import json
import sys

import torch

import h85_analysis as B
import ld_h86  # noqa: F401  (sets STEPS 48,000 and RESULTS_H86 on the shared ld_h68 module)

A, G2, GC = B.A, B.G2, B.GC
RES85 = B.RES
RES = A.HERE / "RESULTS_H86"
OUT = RES / "H86_ANALYSIS.json"
CELLS, SEEDS = B.CELLS, B.SEEDS
N_PAIRED = 48


def branch(k2_d3):
    if k2_d3 >= 4:
        return "R1", "TWO_LETTER_WITH_BUDGET_D3"
    if k2_d3 >= 2:
        return "R2", "TWO_LETTER_PARTIAL_WITH_BUDGET_D3"
    return "R3", "ONE_LETTER_PERSISTS_D3"


def transition(l24, t24, l48, t48):
    if t48 and not t24:
        return "TO_TWO_LETTER"
    if l24 and not l48:
        return "REGRESSED"
    if l48 and not t48:
        return "ONE_LETTER_PERSISTS" if l24 else "NEW_ONE_LETTER"
    if not l24 and not l48:
        return "STILL_NONE"
    return "TWO_LETTER_BOTH"


def strip(c):
    return {k: v for k, v in c.items() if k != "s"}


def path_match(cell, seed):
    a = json.loads((RES / f"H68_{cell}_s{seed}.json").read_text())["curve"][:N_PAIRED]
    b = json.loads((RES85 / f"H68_{cell}_s{seed}.json").read_text())["curve"][:N_PAIRED]
    diff = max(abs(x[k] - y[k]) for x, y in zip(a, b) for k in strip(x) if isinstance(x[k], float))
    return {"n": len(a), "steps_equal": [c["step"] for c in a] == [c["step"] for c in b], "max_abs_diff": diff,
            "match": len(a) == len(b) == N_PAIRED and [strip(c) for c in a] == [strip(c) for c in b]}


def main():
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in (0, 1, 2, 3, 4, 5)] == ["R3", "R3", "R2", "R2", "R1", "R1"]
        assert transition(True, False, True, True) == "TO_TWO_LETTER" and transition(True, False, True, False) == "ONE_LETTER_PERSISTS"
        assert transition(False, False, True, False) == "NEW_ONE_LETTER" and transition(False, False, False, False) == "STILL_NONE"
        assert transition(True, False, False, False) == "REGRESSED"
        print("CHECK OK", B.T.STEPS, B.T.RES.name, flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in CELLS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    torch.set_num_threads(6)
    B.RES = RES
    data = {c: B.audit(c) for c in CELLS}
    A.RES = RES
    runs = {c: [A.analyse(c, s) for s in SEEDS] for c in CELLS}
    h85 = json.loads((RES85 / "H85_ANALYSIS.json").read_text())["runs"]
    for c in CELLS:
        items = B.far_items(c)
        abl = B.ablations(items)
        for r, q in zip(runs[c], h85[c]):
            r["two_letter"] = B.measure(c, r["seed"], items, abl)
            r["TWO_LETTER"] = r["primary"]["class"] == "LEARNABLE" and r["two_letter"]["by_role"]["H"]["p"] >= B.ACC_H_MIN
            r["path_vs_h85"] = path_match(c, r["seed"])
            r["transition"] = transition(q["primary"]["class"] == "LEARNABLE", q["TWO_LETTER"], r["primary"]["class"] == "LEARNABLE", r["TWO_LETTER"])
            r["h85_24k"] = {"class": q["primary"]["class"], "TWO_LETTER": q["TWO_LETTER"], "acc_H": q["two_letter"]["by_role"]["H"]["p"],
                            "full": q["two_letter"]["full"]["p"]}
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
    flags += [["QUERY_FREE_ROUTE", c, r["seed"]] for c in CELLS for r in runs[c] if r["two_letter"]["ablation"]["NONE"]["p"] >= B.NONE_MAX]
    flags += [["PATH_MISMATCH", c, r["seed"]] for c in CELLS for r in runs[c] if not r["path_vs_h85"]["match"]]
    flags += [["DATA_OVERLAP", c, s] for c in CELLS for s, a in data[c].items() if a["overlap_dev"] or a["overlap_test"] or a["overlap_diag"]]
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H86_2L_BUDGET_CARD.md", "generator": G2.VERSION, "runs": runs, "summary": {c: A.summary(rs) for c, rs in runs.items()},
           "k_learnable_by_cell": k, "k2_two_letter_by_cell": k2, "branch": bc, "label": bl, "flags": flags, "data_audit": data,
           "transitions": {c: {str(r["seed"]): r["transition"] for r in runs[c]} for c in CELLS},
           "cumulative_learnable_ckpt": {str(t): sum(B.learned_by(v, t) for v in curves.values()) for t in range(1000, 48001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H86/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, k, k2, flush=True)


if __name__ == "__main__":
    main()
