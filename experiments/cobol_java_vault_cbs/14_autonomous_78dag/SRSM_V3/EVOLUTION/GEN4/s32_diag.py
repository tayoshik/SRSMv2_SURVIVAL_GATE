#!/usr/bin/env python3
"""s32 diagnosis (GEN4/S32_DIAG_CARD.md, frozen 2eee3d3 before the sealed logs were opened). Exploratory, no verdict.
D1 sealed loss logs; D2 group factors (no forward); D3 shift-zeroing forward intervention.
Usage (WSL venv): python s32_diag.py -> RESULTS_S32DIAG/S32_DIAG.json (refuses overwrite)"""
from __future__ import annotations

import gzip
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402

OUT = HERE / "RESULTS_S32DIAG"
RUNS = ["shiftqkv_s30", "shiftqkv_s31", "shiftqkv_s32", "shiftqkv_s33", "tg_s30", "tg_s31"]


# ------------------------------------------------------------------ D1
def slope(ys):
    n = len(ys); xs = list(range(n)); mx, my = sum(xs) / n, sum(ys) / n
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def d1():
    out = {}
    for k in RUNS:
        rec = [json.loads(l) for l in (HERE / f"RESULTS_L1C/sealed/L1_{k}.jsonl").read_text().splitlines() if l.strip()]
        main = {r["step"]: r["main"] for r in rec}
        first = next((s for s in sorted(main) if main[s] <= 0.10), None)
        o = {"n": len(rec), "first_main_le_0.10": first, "slope_40k_48k_per1k": slope([main[s] for s in range(40000, 48001, 1000)]),
             "main_24k": main[24000], "main_48k": main[48000], "aux_48k": rec[-1]["aux"],
             "main_curve_every4k": {s: round(main[s], 4) for s in range(4000, 48001, 4000)}}
        if "w_prev_norm" in rec[-1]:
            o["w_prev_norm_48k"] = rec[-1]["w_prev_norm"]
            o["w_prev_norm_every8k"] = {r["step"]: [round(x, 3) for x in r["w_prev_norm"]] for r in rec if r["step"] % 8000 == 0}
        out[k] = o
    ref = sorted(abs(out[f"shiftqkv_s{s}"]["slope_40k_48k_per1k"]) for s in (30, 31, 33))[1]
    s32 = out["shiftqkv_s32"]["slope_40k_48k_per1k"]
    out["s32_wording"] = "still improving at 48k" if s32 < 0 and abs(s32) > 3 * ref else "flat at 48k"
    out["ref_median_abs_slope"] = ref
    return out


# ------------------------------------------------------------------ D2
def chi2_sf(x, df):
    """Upper tail of chi-square via the regularized upper incomplete gamma (series / continued fraction)."""
    a, z = df / 2.0, x / 2.0
    if z <= 0:
        return 1.0
    if z < a + 1:
        s, t, n = 1.0 / a, 1.0 / a, 0
        while abs(t) > 1e-15 * abs(s) and n < 10000:
            n += 1; t *= z / (a + n); s += t
        return 1.0 - s * math.exp(-z + a * math.log(z) - math.lgamma(a))
    b, c, d = z + 1 - a, 1e300, 1 / (z + 1 - a)
    h = d
    for i in range(1, 10000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1 / d if d else 1e300
        c = b + an / c if c else 1e300
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return math.exp(-z + a * math.log(z) - math.lgamma(a)) * h


def chi2(levels, group):
    """levels: list of level labels; group: list of 0/1. Merges levels with < 20 into the neighbour (sorted order)."""
    keys = sorted(set(levels), key=lambda v: (isinstance(v, str), v))
    cnt = {k: [0, 0] for k in keys}
    for l, g in zip(levels, group):
        cnt[l][g] += 1
    merged, cur, lab = [], [0, 0], []
    for k in keys:
        cur = [cur[0] + cnt[k][0], cur[1] + cnt[k][1]]; lab.append(k)
        if sum(cur) >= 20:
            merged.append((lab, cur)); cur, lab = [0, 0], []
    if sum(cur):
        if merged:
            ml, mc = merged[-1]; merged[-1] = (ml + lab, [mc[0] + cur[0], mc[1] + cur[1]])
        else:
            merged.append((lab, cur))
    n = len(group); tot1 = sum(group); tot0 = n - tot1
    if len(merged) < 2 or tot1 == 0 or tot0 == 0:
        return {"levels": [[str(l), c] for l, c in merged], "p": None, "V": None}
    x = 0.0
    for _, (c0, c1) in merged:
        r = c0 + c1
        for obs, tot in ((c0, tot0), (c1, tot1)):
            e = r * tot / n
            x += (obs - e) ** 2 / e
    df = len(merged) - 1
    return {"levels": [[",".join(map(str, l)), {"n": c[0] + c[1], "share_group1": round(c[1] / (c[0] + c[1]), 3)}] for l, c in merged],
            "chi2": x, "df": df, "p": chi2_sf(x, df), "V": math.sqrt(x / n)}


def confirm_far_items():
    rng = random.Random("MTv3d2l-L1-confirm-eval")
    far, near = [], []
    while len(far) < 1000 or len(near) < 500:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, 1000) if ex[3] else (near, 500)
        if len(b) < cap:
            b.append((ex, meta))
    return far


def factors(ex, meta):
    t = ex[0]
    tg = lambda s: t[6 * s + 3] + t[6 * s + 4]  # noqa: E731
    cs = meta["centre_slots"]; hub = meta["hub"]
    cen = {tg(s): s for s in cs}
    p2 = next(c for c in cen if c != hub and c[1] == hub[1])
    sh, sp2 = cen[hub], cen[p2]
    band = G2.BANDS["D3"]
    dis = [s for s in range(30) if s not in cs]
    b = lambda d: (d // 8) * 8  # noqa: E731
    return {"F1_dist_H": b(G2.dist(sh)), "F2_dist_P2": b(G2.dist(sp2)), "F3_H_before_P2": int(sh < sp2), "F4_gap": abs(sh - sp2),
            "F5_dis_letter1": min(3, sum(tg(s)[0] == hub[0] for s in dis)), "F6_dis_letter2": min(3, sum(tg(s)[1] == hub[1] for s in dis)),
            "F7_inband_shares": int(any(set(tg(s)) & set(hub) for s in band if s not in cs)), "F8_H_verb": t[6 * sh + 2],
            "F9_letter1": hub[0], "F10_letter1_as_actor_in_band": int(any(hub[0] in (t[6 * s], t[6 * s + 1]) for s in band))}


def d2():
    items = confirm_far_items()
    fac = [factors(ex, m) for ex, m in items]
    out = {}
    for run in ("shiftqkv_s32", "shiftqkv_s33"):
        rec = [e for e in json.load(gzip.open(HERE / f"RESULTS_RL051/dump_{run}.json.gz", "rt")) if e["band"] == "far"]
        assert len(rec) == len(fac) and all(e["i"] == i for i, e in enumerate(rec))
        diff = [e["q"]["H"]["prob"]["H"] - e["q"]["H"]["prob"]["P2"] for e in rec]
        keep = [i for i, d in enumerate(diff) if d >= -0.2]
        defs = {"I_band": ([int(diff[i] <= 0.2) for i in keep], keep),
                "ident_H_P2": ([int(rec[i]["q"]["H"]["pred_role"] == rec[i]["q"]["P2"]["pred_role"]) for i in range(len(rec))], list(range(len(rec))))}
        r = {"excluded_diff_lt_-0.2": len(rec) - len(keep)}
        for dn, (g, idx) in defs.items():
            r[dn] = {"n": len(g), "group1": sum(g), "factors": {}}
            for f in fac[0]:
                res = chi2([fac[i][f] for i in idx], g)
                res["associated"] = bool(res["p"] is not None and res["p"] < 0.05 / 20 and res["V"] >= 0.10)
                r[dn]["factors"][f] = res
        out[run] = r
    return out


# ------------------------------------------------------------------ D3
def d3():
    import torch
    import l1_harness as LH
    import l1_eval as LE
    import l1_confirm_eval as CE
    import h98_metrics as M
    torch.set_num_threads(2)
    far, near = CE.items()
    out = {}
    for s in (32, 33):
        out[f"s{s}"] = {}
        for cond, layers in (("none", []), ("zero_l0", [0]), ("zero_l1", [1]), ("zero_both", [0, 1])):
            m = LE.load(HERE / f"RESULTS_L1C/L1_shiftqkv_s{s}.pt", "shiftqkv", s)
            with torch.no_grad():
                for l in layers:
                    m.blocks[l].attn.shift.weight.zero_()
            fn = LH.model_fn(m)
            r = {}
            for band, its in (("far", far), ("near", near)):
                e = LH.evaluate(fn, its, f"d3-{band}-{s}-{cond}")
                _, lg, _, _ = M.per_context(fn, its)
                n = len(its)
                ident = sum(all(int(lg["H"][i * 6 + j].argmax()) == int(lg["P2"][i * 6 + j].argmax()) for j in range(6)) for i in range(n)) / n
                r[band] = {"ident_H_P2": ident,"min_q_C_m": e["min_q_C_m"], "triple": e["triple_perm_all6"], "disc_H_P1": e["disc_H_P1"], "disc_H_P2": e["disc_H_P2"],
                           "C_m_by_query": e["C_m_by_query"], "same_answer_3q": e["same_answer_3q"]}
            out[f"s{s}"][cond] = r
            print("D3", s, cond, {b: round(r[b]["min_q_C_m"]["point"], 3) for b in r}, flush=True)
        base = out[f"s{s}"]["none"]["far"]["min_q_C_m"]["point"]
        out[f"s{s}"]["wording"] = {c: ("required" if base - out[f"s{s}"][c]["far"]["min_q_C_m"]["point"] >= 0.30 else "not required at this level")
                                   for c in ("zero_l0", "zero_l1", "zero_both")}
    return out


def main():
    OUT.mkdir(exist_ok=True)
    p = OUT / "S32_DIAG.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    res = {"card": "GEN4/S32_DIAG_CARD.md (2eee3d3)", "D1": d1()}
    print("D1 done", res["D1"]["s32_wording"], flush=True)
    res["D2"] = d2()
    print("D2 done", flush=True)
    res["D3"] = d3()
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE")


if __name__ == "__main__":
    main()
