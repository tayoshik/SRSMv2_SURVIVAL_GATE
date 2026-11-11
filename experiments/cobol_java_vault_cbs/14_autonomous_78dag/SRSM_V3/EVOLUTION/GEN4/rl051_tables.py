#!/usr/bin/env python3
"""Descriptive tables from RESULTS_RL051/dump_*.json.gz (no forward). For the step-2 reading (owner 2026-11-12).
Per run and band: disc H/P1, H/P2; rate of contexts where the H and P2 queries give identical predictions on all 6 permutations
(the structural source of disc = 0.500), likewise H/P1; C_m by query; by distance bin of the queried row; by permutation index;
margin quantiles; error destinations. Writes RESULTS_RL051/TABLES.json and prints a compact text version."""
from __future__ import annotations

import gzip
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE / "RESULTS_RL051"
ROLES = ("H", "P1", "P2")
RUNS = ["shiftqkv_s30", "shiftqkv_s31", "shiftqkv_s32", "shiftqkv_s33", "tg_s30", "tg_s31"]


def cm(cnt, q):
    return cnt[q] / 6 - max(cnt[o] / 6 for o in ROLES if o != q)


def disc(rec, a, b):
    v = []
    for e in rec:
        for q in (a, b):
            o = b if q == a else a
            c = e["q"][q]["cnt"]
            if c[q] + c[o]:
                v.append(c[q] / (c[q] + c[o]))
    return sum(v) / len(v)


def table(rec):
    n = len(rec)
    t = {"n": n, "disc_H_P1": disc(rec, "H", "P1"), "disc_H_P2": disc(rec, "H", "P2"),
         "identical_preds_H_P2": sum(e["q"]["H"]["pred_role"] == e["q"]["P2"]["pred_role"] for e in rec) / n,
         "identical_preds_H_P1": sum(e["q"]["H"]["pred_role"] == e["q"]["P1"]["pred_role"] for e in rec) / n,
         "C_m_by_query": {q: sum(cm(e["q"][q]["cnt"], q) for e in rec) / n for q in ROLES}}
    bins = {}
    for e in rec:
        for q in ROLES:
            d = e["dist"][q]
            b = f"{(d // 8) * 8}-{(d // 8) * 8 + 7}"
            bins.setdefault(b, []).append(e["q"][q]["cnt"][q] / 6)
    t["acc_by_distance_of_queried_row"] = {b: [round(sum(v) / len(v), 3), len(v)] for b, v in sorted(bins.items(), key=lambda x: int(x[0].split("-")[0]))}
    t["acc_by_perm"] = [round(sum(e["q"][q]["pred_role"][j] == q for e in rec for q in ROLES) / (3 * n), 3) for j in range(6)]
    m = sorted(x for e in rec for q in ROLES for x in e["q"][q]["margin"])
    t["margin_q"] = {k: round(m[int(p * (len(m) - 1))], 3) for k, p in (("p05", .05), ("p25", .25), ("p50", .5), ("p75", .75), ("p95", .95))}
    t["margin_negative_rate"] = round(sum(x < 0 for x in m) / len(m), 4)
    err = {q: {o: 0 for o in ROLES if o != q} for q in ROLES}
    for e in rec:
        for q in ROLES:
            for p in e["q"][q]["pred_role"]:
                if p != q:
                    err[q][p] += 1
    t["errors_to_role"] = err
    return t


def main():
    out = {}
    for k in RUNS:
        rec = json.load(gzip.open(D / f"dump_{k}.json.gz", "rt"))
        out[k] = {b: table([e for e in rec if e["band"] == b]) for b in ("far", "near")}
        for b in ("far", "near"):
            t = out[k][b]
            print(k, b, "dH/P1 %.3f dH/P2 %.3f identH=P2 %.3f identH=P1 %.3f" % (t["disc_H_P1"], t["disc_H_P2"], t["identical_preds_H_P2"], t["identical_preds_H_P1"]),
                  "Cm", {q: round(v, 3) for q, v in t["C_m_by_query"].items()}, "margin", t["margin_q"], "neg", t["margin_negative_rate"])
            print("   dist", t["acc_by_distance_of_queried_row"], "perm", t["acc_by_perm"], "err", t["errors_to_role"])
    (D / "TABLES.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
