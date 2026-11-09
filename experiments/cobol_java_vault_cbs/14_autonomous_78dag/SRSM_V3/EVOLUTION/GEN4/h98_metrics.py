#!/usr/bin/env python3
"""H98 DOE preparation (GEN4/H98_DOE_PREP.md). Forward only / analytic; no training. POST HOC relative to H97 (opened).
(1) per-context mechanism measures from the verb-permutation diagnostic: F (consistent following = C+W), Q = C/(C+W),
    role-wise follow scores F_r, matching contrast C = F_q - max_{r!=q} F_r (count and probability versions), S_query with a
    context-shuffle permutation null; on synthetic rule models and on H94 / H88 / TG (150 contexts).
(2) S0 classifier behaviour on synthetic models with prediction noise. (3) generator audit: role-wise label marginals, sham rows.
(4) operating characteristics of Stage-2 schemes, binomial bounds, detection probabilities.
Usage (WSL venv): python h98_metrics.py -> GEN4/RESULTS_H98/H98_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h94_analysis as A  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H98"
OUT = RES / "H98_ANALYSIS.json"
N = 150
F_MIN, Q_HI = 0.20, 0.80          # draft S0 thresholds (reviews); behaviour only


def per_context(logit_fn, its):
    """Returns per (context, query): follow counts per role (over 6 perms), mean prob per role, log p(correct)."""
    flat, meta = [], []
    for i, it in enumerate(its):
        rs = S.role_slots(it)
        for v in S.variants(it, [rs[r] for r in X.ROLES]):
            flat.append(v)
            meta.append(rs)
    rows = []
    out = {r: logit_fn(flat, r) for r in X.ROLES}
    for i in range(len(its)):
        for q in X.ROLES:
            cnt = {r: 0 for r in X.ROLES}
            prob = {r: 0.0 for r in X.ROLES}
            for j in range(6):
                k = i * 6 + j
                v, rs = flat[k], meta[k]
                lab = {r: G2.LABELS.index(v["toks"][rs[r] * 6 + 2]) for r in X.ROLES}
                L = out[q][k]
                p = torch.softmax(L, -1)
                pred = int(L.argmax())
                for r in X.ROLES:
                    cnt[r] += int(pred == lab[r])
                    prob[r] += float(p[lab[r]]) / 6
            rows.append({"ctx": i, "q": q, "cnt": cnt, "prob": prob})
    return rows, out, flat, meta


def measures(rows):
    n = len(rows)
    c = sum(1 for r in rows if r["cnt"][r["q"]] == 6)
    w = sum(1 for r in rows if any(r["cnt"][o] == 6 for o in X.ROLES if o != r["q"]))
    F = (c + w) / n
    Q = c / (c + w) if c + w >= 10 else None
    Fr = {q: {r: sum(x["cnt"][r] for x in rows if x["q"] == q) / (6 * sum(1 for x in rows if x["q"] == q)) for r in X.ROLES} for q in X.ROLES}
    C = [x["cnt"][x["q"]] / 6 - max(x["cnt"][o] / 6 for o in X.ROLES if o != x["q"]) for x in rows]
    Cp = [x["prob"][x["q"]] - max(x["prob"][o] for o in X.ROLES if o != x["q"]) for x in rows]
    return {"F": F, "Q": Q, "F_r": Fr, "C": sum(C) / n, "C_prob": sum(Cp) / n}


def s_query(out, flat, meta, n_ctx, shuffle=None):
    """Mean over (context, perm, q) of log p(label of q's row | q) - mean_{q'!=q} log p(label of q's row | q')."""
    vals = []
    for i in range(n_ctx):
        src = i if shuffle is None else shuffle[i]
        for j in range(6):
            k, ks = i * 6 + j, src * 6 + j
            v, rs = flat[ks], meta[ks]
            lab = {r: G2.LABELS.index(v["toks"][rs[r] * 6 + 2]) for r in X.ROLES}
            lp = {q: torch.log_softmax(out[q][k], -1) for q in X.ROLES}
            for q in X.ROLES:
                vals.append(float(lp[q][lab[q]] - sum(lp[o][lab[q]] for o in X.ROLES if o != q) / 2))
    return sum(vals) / len(vals)


def synth(kind, eps, seed=0):
    rng = random.Random(f"H98-{kind}-{eps}-{seed}")

    def f(items, role):
        out = []
        for it in items:
            t = it["toks"]
            cs = sorted({p // 6 for p in it["oracle"]})
            lab = {s: G2.LABELS.index(t[s * 6 + 2]) for s in cs}
            q = it["tri"][role]
            qs = next(s for s in cs if t[s * 6 + 3] + t[s * 6 + 4] == q)
            h = it["tri"]["H"]
            hs = next(s for s in cs if t[s * 6 + 3] + t[s * 6 + 4] == h)
            ctx = sum(ord(ch) for tok in t[:60] for ch in tok) % 3     # rows 0-9 only: invariant to centre-verb permutation
            if kind == "ignore_verbs":
                y = ctx
            elif kind == "match":
                y = lab[qs]
            elif kind == "fixed_role_H":
                y = lab[hs]
            elif kind == "mixed":
                y = lab[qs] if ctx != 0 else lab[hs]
            elif kind == "context_shortcut":
                y = lab[min(cs)]
            else:
                raise ValueError(kind)
            if rng.random() < eps:
                y = rng.randrange(3)
            out.append(torch.nn.functional.one_hot(torch.tensor(y), 3).float() * 5)
        return out
    return f


def model_logits(model, **kw):
    def f(items, role):
        return list(X.logits_for(model, items, role, **kw))
    return f


def s0_row(m_far, m_far_or):
    unstable = 1 - m_far["F"]
    if m_far_or["F"] - m_far["F"] <= 0.05 and unstable >= 0.5:
        return 1
    if m_far["F"] >= F_MIN and (m_far["Q"] or 0) <= 0.5:
        return 2
    if m_far["F"] >= F_MIN and (m_far["Q"] or 0) >= Q_HI:
        return 3
    return 4


def run_set(fn, its, perm_null=True):
    rows, out, flat, meta = per_context(fn, its)
    r = measures(rows)
    r["S_query"] = s_query(out, flat, meta, len(its))
    if perm_null:
        rng = random.Random("H98-shuffle")
        nulls = []
        for _ in range(5):
            sh = list(range(len(its)))
            rng.shuffle(sh)
            nulls.append(s_query(out, flat, meta, len(its), sh))
        r["S_query_null"] = nulls
    return r


def audit():
    rng = random.Random("H98-audit")
    cnt = {r: [0, 0, 0] for r in X.ROLES}
    sham_d, cen_d = [], []
    raw = []
    while len(raw) < 20000:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        if ex[3]:
            raw.append((ex, meta))
    its = X.items(raw)
    for it in its:
        for r in X.ROLES:
            cnt[r][it["lab"][r]] += 1
        sham_d += [X.LAST - (p // 6) * 6 for p in it["sham"][::3]]
        cen_d += [X.LAST - (p // 6) * 6 for p in it["oracle"][::3]]
    n = len(its)
    return {"n": n, "role_label_marginal": {r: [c / n for c in v] for r, v in cnt.items()},
            "chi2_role_label": {r: sum((c - n / 3) ** 2 / (n / 3) for c in v) for r, v in cnt.items()},
            "sham_row_distance_mean": sum(sham_d) / len(sham_d), "centre_row_distance_mean": sum(cen_d) / len(cen_d),
            "sham_row_distance_range": [min(sham_d), max(sham_d)], "centre_row_distance_range": [min(cen_d), max(cen_d)]}


def oc_tables():
    ps = [0.1, 0.2, 0.3, 0.5, 0.7, 0.9]
    detect = {n: {p: 1 - (1 - p) ** n for p in ps} for n in (2, 4, 6)}
    ub0 = {n: 1 - 0.05 ** (1 / n) for n in (2, 4, 6)}
    rule34 = {p: sum(math.comb(4, k) * p ** k * (1 - p) ** (4 - k) for k in (3, 4)) for p in ps}
    signflip = {"5_pairs_min_p": 1 / 32, "5_pairs_reject_iff_all_positive": True, "power_5": {p: p ** 5 for p in ps},
                "6_pairs_min_p": 1 / 64, "6_pairs_reject_if_all_positive_or_one_negative_smallest": 2 / 64,
                "power_6_all_positive": {p: p ** 6 for p in ps}}
    return {"detect_at_least_one": detect, "upper95_when_0_of_n": ub0, "rule_3_of_4": rule34, "signflip": signflip}


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0 = time.time()
    far_raw, near_raw = A.contexts()
    far, near = X.items(far_raw)[:N], X.items(near_raw)[:N]
    res = {"label": "POST HOC (H97 already opened)", "n_ctx": N, "thresholds_draft": {"F_min": F_MIN, "Q_hi": Q_HI},
           "audit": audit(), "oc": oc_tables(), "synthetic": {}, "models": []}
    print("audit", res["audit"]["chi2_role_label"], round(time.time() - t0), flush=True)
    for kind in ("ignore_verbs", "match", "fixed_role_H", "mixed", "context_shortcut"):
        for eps in (0.0, 0.1, 0.3):
            mf = run_set(synth(kind, eps), far, perm_null=(eps == 0.0))
            res["synthetic"][f"{kind}@{eps}"] = {**mf, "s0_row_if_oracle_same": s0_row(mf, mf)}
        print("synth", kind, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res["synthetic"][f"{kind}@0.0"].items() if k in ("F", "Q", "C", "C_prob", "S_query")}, round(time.time() - t0), flush=True)
    for arm, rd in (("H94", X.RES94), ("H88", X.RES88)):
        for s in X.SEEDS:
            m = X.load_sf2(rd, s)
            r = {"arm": arm, "seed": s, "far": run_set(model_logits(m), far), "far_oracle": run_set(model_logits(m, force="oracle"), far, False),
                 "near": run_set(model_logits(m), near)}
            r["s0_row"] = s0_row(r["far"], r["far_oracle"])
            res["models"].append(r)
            print(arm, s, "far C", round(r["far"]["C"], 3), "near C", round(r["near"]["C"], 3), "Sq far/near", round(r["far"]["S_query"], 3), round(r["near"]["S_query"], 3), "row", r["s0_row"], round(time.time() - t0), flush=True)
    for s in (6, 7, 8, 9, 10):
        m = P.load("TG", X.RES86, s)
        res["models"].append({"arm": "TG", "seed": s, "far": run_set(model_logits(m), far, False), "near": run_set(model_logits(m), near, False)})
        print("TG", s, round(time.time() - t0), flush=True)
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
