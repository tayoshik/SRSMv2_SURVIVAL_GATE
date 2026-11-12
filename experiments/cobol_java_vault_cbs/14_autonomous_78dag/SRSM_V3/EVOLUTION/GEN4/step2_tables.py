#!/usr/bin/env python3
"""Step 2 tables (STEP2_READING.md). No forward: reads RESULTS_L1C/L1_CONFIRM_EVAL_A.json and RESULTS_RL051/dump_*.json.gz.
(1) near disc H/P1, H/P2: point, 95 % bounds, denominators (rows with a non-zero denominator), label by the fixed table;
(2) C_m chance values: exact expectation and SD per (context, query) under a uniform random answer;
(3) triple: observed vs independence p^18 vs query-block model (product over queries of P(all 6 correct | query));
(4) H/P2 and H/P1 identical-prediction rates (definition below) and s32 far error destinations with chance base rates."""
from __future__ import annotations

import gzip
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("H", "P1", "P2")
RUNS = ["shiftqkv_s30", "shiftqkv_s31", "shiftqkv_s32", "shiftqkv_s33", "tg_s30", "tg_s31"]


def label(d1, d2, p2, ident):
    a, b = d1 >= 0.90, d2 >= 0.90
    if a and b:
        return "NEAR_BOTH_LETTERS"
    if a:
        return "NEAR_LETTER1_WEAK" + ("+NEAR_LETTER1_IGNORED" if 0.49 <= p2 <= 0.51 and ident >= 0.95 else "")
    return "NEAR_LETTER2_WEAK" if b else "NEAR_BOTH_WEAK"


def denom(rec, a, b):
    return sum(1 for e in rec for q in (a, b) if e["q"][q]["cnt"][q] + e["q"][q]["cnt"][b if q == a else a])


def ident(rec, a, b):
    return sum(e["q"][a]["pred_role"] == e["q"][b]["pred_role"] for e in rec) / len(rec)


def chance_cm():
    """Uniform random answer: each of 6 permutations follows exactly one role (labels of the 3 roles are a permutation)."""
    vals = []
    for seq in itertools.product(range(3), repeat=6):
        c = [seq.count(r) for r in range(3)]
        vals.append(c[0] / 6 - max(c[1], c[2]) / 6)
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))
    return {"mean": m, "sd_per_context": sd, "P(all 6 follow q)": (1 / 3) ** 6}


def main():
    A = json.loads((HERE / "RESULTS_L1C/L1_CONFIRM_EVAL_A.json").read_text())
    out = {"chance_C_m": chance_cm()}
    print("CHANCE", out["chance_C_m"])
    for k in RUNS:
        rec = json.load(gzip.open(HERE / f"RESULTS_RL051/dump_{k}.json.gz", "rt"))
        o = {}
        for band in ("far", "near"):
            r = [e for e in rec if e["band"] == band]
            n = len(r)
            S = A["runs"][k][band]
            t = {"disc_H_P1": S["disc_H_P1"], "disc_H_P2": S["disc_H_P2"],
                 "denom_H_P1": denom(r, "H", "P1"), "denom_H_P2": denom(r, "H", "P2"), "max_denom": 2 * n,
                 "ident_H_P2": ident(r, "H", "P2"), "ident_H_P1": ident(r, "H", "P1"), "ident_P1_P2": ident(r, "P1", "P2")}
            if band == "near":
                t["label"] = label(S["disc_H_P1"]["lo"], S["disc_H_P2"]["lo"], S["disc_H_P2"]["point"], t["ident_H_P2"])
            # triple
            p = sum(e["q"][q]["cnt"][q] for e in r for q in ROLES) / (18 * n)
            pq = {q: sum(e["q"][q]["cnt"][q] == 6 for e in r) / n for q in ROLES}
            t["triple"] = {"observed": sum(all(e["q"][q]["cnt"][q] == 6 for q in ROLES) for e in r) / n, "n": n,
                           "acc_per_prediction": p, "independent_p18": p ** 18, "all6_by_query": pq,
                           "query_block_product": pq["H"] * pq["P1"] * pq["P2"]}
            # error destinations with chance base rate (uniform over the 2 wrong roles)
            err = {q: {o2: sum(e["q"][q]["pred_role"].count(o2) for e in r) for o2 in ROLES if o2 != q} for q in ROLES}
            t["errors_to_role"] = {q: dict(v, share_first=round(list(v.values())[0] / max(1, sum(v.values())), 3), chance_share=0.5)
                                   for q, v in err.items()}
            o[band] = t
        out[k] = o
        for band in ("far", "near"):
            t = o[band]
            print(k, band, "dP1 %.3f [%.3f,%.3f] n=%d  dP2 %.3f [%.3f,%.3f] n=%d /%d" % (
                t["disc_H_P1"]["point"], t["disc_H_P1"]["lo"], t["disc_H_P1"]["hi"], t["denom_H_P1"],
                t["disc_H_P2"]["point"], t["disc_H_P2"]["lo"], t["disc_H_P2"]["hi"], t["denom_H_P2"], t["max_denom"]),
                  t.get("label", ""), "ident H=P2 %.3f H=P1 %.3f P1=P2 %.3f" % (t["ident_H_P2"], t["ident_H_P1"], t["ident_P1_P2"]))
            tr = t["triple"]
            print("   triple obs %.3f  p=%.4f p^18 %.3f  block %.3f  all6 %s" % (tr["observed"], tr["acc_per_prediction"], tr["independent_p18"],
                  tr["query_block_product"], {q: round(v, 3) for q, v in tr["all6_by_query"].items()}), "err", t["errors_to_role"])
    (HERE / "RESULTS_RL051/STEP2_TABLES.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
