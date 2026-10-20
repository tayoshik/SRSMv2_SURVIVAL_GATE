#!/usr/bin/env python3
"""DOE-N2 draft: alias audit of candidate test designs (no data, no model).

Required: the 2FIs B×C (distance × contradiction), E×G (history dependence × state transition) and
A×D (evidence density × hard distractor) must not be aliased with each other, with any main effect,
or (preferably) with any other 2FI.
Candidates: N1 2^(7-3) fraction (reference), N1 + targeted foldover on B, 2^(6-2) best generators,
2^(6-1) Res VI, full 2^6. F (completeness) is a within-cell factor in N2, so the N2 designs use six
between-cell factors A B C D E G.
Usage: python alias_audit_n2.py [N1_DESIGN_MATRIX.csv]  -> prints JSON
"""
import csv
import itertools
import json
import sys

import numpy as np

REQ = ("BC", "EG", "AD")


def cols(rows, factors):
    X = {f: np.array([2 * r[f] - 1 for r in rows], float) for f in factors}
    for a, b in itertools.combinations(factors, 2):
        X[a + b] = X[a] * X[b]
    return X


def audit(rows, factors):
    X = cols(rows, factors)
    main = list(factors)
    twofi = ["".join(p) for p in itertools.combinations(factors, 2)]
    out = {"n_cells": len(rows)}
    worst = {}
    for r in REQ:
        r = "".join(sorted(r, key=factors.index))
        others_main = max(abs(np.corrcoef(X[r], X[m])[0, 1]) if X[m].std() and X[r].std() else 0 for m in main)
        others_2fi = {t: abs(np.corrcoef(X[r], X[t])[0, 1]) for t in twofi if t != r}
        hit = sorted([t for t, v in others_2fi.items() if v > 1e-9], key=lambda t: -others_2fi[t])
        worst[r] = {"max_abs_corr_main": round(float(others_main), 3),
                    "aliased_2fi": {t: round(float(others_2fi[t]), 3) for t in hit},
                    "aliased_with_other_required": [t for t in hit if t in ["".join(sorted(q, key=factors.index)) for q in REQ]]}
    out["required_2fi"] = worst
    out["ok_required_mutually_clear"] = all(not v["aliased_with_other_required"] for v in worst.values())
    out["ok_required_clear_of_main"] = all(v["max_abs_corr_main"] < 1e-9 for v in worst.values())
    out["ok_required_clear_of_all_2fi"] = all(not v["aliased_2fi"] for v in worst.values())
    return out


def fraction(base, gens):
    """Two-level fraction: base factors full factorial; generated factor = product of listed base factors."""
    rows = []
    for lv in itertools.product((0, 1), repeat=len(base)):
        r = dict(zip(base, lv))
        s = {f: 2 * r[f] - 1 for f in base}
        for g, word in gens.items():
            r[g] = (int(np.prod([s[w] for w in word])) + 1) // 2
        rows.append(r)
    return rows


def main():
    res = {}
    if len(sys.argv) > 1:
        n1 = [{k: int(v) for k, v in r.items() if k in "ABCDEFG"} for r in csv.DictReader(open(sys.argv[1])) if r["kind"] == "fraction"]
        res["N1_2^(7-3)_resIV_16cells"] = audit(n1, "ABCDEFG")
        fold = n1 + [{**r, "B": 1 - r["B"]} for r in n1]
        res["N1_plus_foldover_on_B_32cells"] = audit(fold, "ABCDEFG")
    F6 = "ABCDEG"
    best = None
    for g1, g2 in itertools.combinations(["".join(c) for k in (2, 3, 4) for c in itertools.combinations("ABCD", k)], 2):
        rows = fraction("ABCD", {"E": g1, "G": g2})
        a = audit(rows, F6)
        score = (a["ok_required_mutually_clear"], a["ok_required_clear_of_main"],
                 -sum(len(v["aliased_2fi"]) for v in a["required_2fi"].values()))
        if best is None or score > best[0]:
            best = (score, {"generators": {"E": g1, "G": g2}, **a})
    res["best_2^(6-2)_16cells"] = best[1]
    res["2^(6-1)_resVI_32cells_I=ABCDEG"] = audit(fraction("ABCDE", {"G": "ABCDE"}), F6)
    res["full_2^6_64cells"] = audit([dict(zip(F6, lv)) for lv in itertools.product((0, 1), repeat=6)], F6)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
