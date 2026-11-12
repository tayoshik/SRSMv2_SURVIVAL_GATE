#!/usr/bin/env python3
"""E0 counterfactual battery for L1 models (GEN4/E0_CARD.md). Forward only. New item set, RNG 'MTv3d2l-E0-eval' (1,000 far, 500 near).
Row layout (mt_subj_v3.render): slot s = tokens [6s .. 6s+5] = actor(2) verb target(2) ';'; query '?' x0 x1 at 180..182.
The answer is the verb of the row whose target equals the query. Tests (per band; far is primary):
  T1 RowMove   the queried row swaps place with an in-band non-centre row; answer unchanged.  CF_cond = P(correct | base correct), LB >= 0.75
  T2 QuerySwap the query becomes the target of an in-band non-centre row whose verb is in 'sck'; answer = that verb.  acc LB >= 0.70
  T3 RowPerm   band rows shuffled among band slots, other rows among other slots; answer unchanged.  acc - base LB >= -0.05
  T4a/b Decoy  an in-band non-centre row gets target q0+z (a) or z+q1 (b) and a wrong label verb; answer unchanged.
               acc - base LB >= -0.05 and capture (pred = decoy verb) UB <= 0.10
  T5 NoEvidence the queried row's target becomes a fresh id sharing no letter with the triple; no answer exists.
               leak (pred = the removed row's verb) UB <= 0.50   (template leakage check)
E0_PASS (per model) iff every far test meets its bound. Bounds: context bootstrap, 2,000 resamples, 95 %.
Usage: python e0_battery.py selfcheck            -> RESULTS_E0/E0_SELFCHECK.json  (no model, no torch forward)
       python e0_battery.py models RUNSPEC...    -> RESULTS_E0/E0_RESULT.json      (RUNSPEC = DIR:ARM:SEED; only after the card is frozen)"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402

OUT = HERE / "RESULTS_E0"
N_FAR, N_NEAR, N_BOOT = 1000, 500, 2000
ROLES = ("H", "P1", "P2")
LAB = G2.LABELS
TH = {"T1_cf_cond_LB": 0.75, "T2_acc_LB": 0.70, "T3_diff_LB": -0.05, "T4_diff_LB": -0.05, "T4_capture_UB": 0.10, "T5_leak_UB": 0.50}
KINDS = ("base", "move", "qswap", "perm", "decoy1", "decoy2", "noev")


# ------------------------------------------------------------------ items and variants
def verb(t, s):
    return t[6 * s + 2]


def tgt(t, s):
    return t[6 * s + 3] + t[6 * s + 4]


def with_query(t, i):
    return t[:-2] + [i[0], i[1]]


def swap_rows(t, a, b):
    t = list(t)
    t[6 * a:6 * a + 6], t[6 * b:6 * b + 6] = t[6 * b:6 * b + 6], t[6 * a:6 * a + 6]
    return t


def contexts():
    rng = random.Random("MTv3d2l-E0-eval")
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        (toks, y, cs0, isfar), meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, N_FAR) if isfar else (near, N_NEAR)
        if len(b) < cap:
            cs = meta["centre_slots"]
            hub = meta["hub"]
            cen = {tgt(toks, s): s for s in cs}
            tri = {"H": hub, "P1": next(c for c in cen if c != hub and c[0] == hub[0]), "P2": next(c for c in cen if c != hub and c[1] == hub[1])}
            band = G2.BANDS["D3"] if isfar else list(G2.NEAR)
            b.append({"toks": toks, "tri": tri, "slot": {r: cen[tri[r]] for r in ROLES}, "band": band, "far": isfar})
    return far, near


def variants(ctxs):
    recs = []
    for i, c in enumerate(ctxs):
        t0, tri, slot, band = c["toks"], c["tri"], c["slot"], c["band"]
        cslots = set(slot.values())
        inband = [s for s in band if s not in cslots]
        ids = {tgt(t0, s) for s in range(G2.N_SLOT)} | {t0[6 * s] + t0[6 * s + 1] for s in range(G2.N_SLOT)}
        lab = {r: LAB.index(verb(t0, slot[r])) for r in ROLES}
        R = random.Random(f"E0-var-{i}")
        # one row permutation per context (T3)
        bp = list(band); R.shuffle(bp)
        other = [s for s in range(G2.N_SLOT) if s not in band]
        op = list(other); R.shuffle(op)
        mp = dict(zip(band, bp)) | dict(zip(other, op))          # row at slot s moves to mp[s]
        tp = list(t0)
        for s, d in mp.items():
            tp[6 * d:6 * d + 6] = t0[6 * s:6 * s + 6]
        for q in ROLES:
            base = with_query(t0, tri[q])
            aux = {"orig_slot": slot[q], "hub": tri["H"]}
            recs.append(dict(kind="base", ctx=i, q=q, toks=base, lab=lab[q], aux=aux))
            d = R.choice(inband)
            recs.append(dict(kind="move", ctx=i, q=q, toks=swap_rows(base, slot[q], d), lab=lab[q], aux=aux))
            recs.append(dict(kind="perm", ctx=i, q=q, toks=with_query(tp, tri[q]), lab=lab[q], aux=aux))
            for kind, pos in (("decoy1", 0), ("decoy2", 1)):
                s = R.choice(inband)
                z = R.choice([x for x in G2.LET if x not in tri[q] and ((tri[q][0] + x) if pos == 0 else (x + tri[q][1])) not in ids])
                new = (tri[q][0] + z) if pos == 0 else (z + tri[q][1])
                dv = R.choice([x for x in LAB if LAB.index(x) != lab[q]])
                t = list(base)
                t[6 * s + 2], t[6 * s + 3], t[6 * s + 4] = dv, new[0], new[1]
                recs.append(dict(kind=kind, ctx=i, q=q, toks=t, lab=lab[q], aux=dict(aux, decoy=LAB.index(dv))))
            used = set("".join(tri.values()))
            fresh = R.choice([x for x in G2.IDS if not set(x) & used and x not in ids])
            t = list(base)
            t[6 * slot[q] + 3], t[6 * slot[q] + 4] = fresh[0], fresh[1]
            recs.append(dict(kind="noev", ctx=i, q=q, toks=t, lab=None, aux=dict(aux, removed=lab[q])))
        for s in inband:
            if verb(t0, s) in LAB:
                recs.append(dict(kind="qswap", ctx=i, q=f"D{s}", toks=with_query(t0, tgt(t0, s)), lab=LAB.index(verb(t0, s)),
                                 aux={"orig_slot": s, "hub": tri["H"]}))
    return recs


# ------------------------------------------------------------------ metrics
def boot(per_ctx, n, tag, lo=True):
    """per_ctx: list of (num, den) per context; ratio of sums; context bootstrap."""
    a = np.array([x for x, _ in per_ctx], dtype=float); b = np.array([y for _, y in per_ctx], dtype=float)
    num, den = float(a.sum()), float(b.sum())
    idx = np.random.default_rng(h("E0-boot", tag)).integers(0, n, size=(N_BOOT, n))
    A, B = a[idx].sum(1), b[idx].sum(1)
    bs = sorted(np.where(B > 0, A / np.maximum(B, 1), 0.0).tolist())
    return {"point": num / den if den else None, "lo": bs[int(0.025 * N_BOOT)], "hi": bs[int(0.975 * N_BOOT) - 1], "den": den}


def metrics(recs, pred, n, tag):
    """pred: list of predicted label indices aligned with recs."""
    by = {}
    for r, p in zip(recs, pred):
        by[(r["kind"], r["ctx"], r["q"])] = (r, p)
    z = lambda: [[0, 0] for _ in range(n)]  # noqa: E731
    acc = {k: z() for k in KINDS if k != "noev"}
    cf, d3, d4a, d4b, cap_a, cap_b, leak = z(), z(), z(), z(), z(), z(), z()
    for (k, i, q), (r, p) in by.items():
        if k != "noev":
            acc[k][i][0] += int(p == r["lab"]); acc[k][i][1] += 1
        if k == "noev":
            leak[i][0] += int(p == r["aux"]["removed"]); leak[i][1] += 1
        if k in ("move", "perm", "decoy1", "decoy2"):
            b_ok = int(by[("base", i, q)][1] == by[("base", i, q)][0]["lab"])
            ok = int(p == r["lab"])
            if k == "move" and b_ok:
                cf[i][0] += ok; cf[i][1] += 1
            tgt_list = {"perm": d3, "decoy1": d4a, "decoy2": d4b}.get(k)
            if tgt_list is not None:
                tgt_list[i][0] += ok - b_ok; tgt_list[i][1] += 1
            if k in ("decoy1", "decoy2"):
                c = cap_a if k == "decoy1" else cap_b
                c[i][0] += int(p == r["aux"]["decoy"]); c[i][1] += 1
    m = {"acc": {k: boot(v, n, f"{tag}-acc-{k}") for k, v in acc.items()},
         "T1_cf_cond": boot(cf, n, f"{tag}-T1"), "T2_acc": boot(acc["qswap"], n, f"{tag}-T2"),
         "T3_diff": boot(d3, n, f"{tag}-T3"), "T4a_diff": boot(d4a, n, f"{tag}-T4a"), "T4b_diff": boot(d4b, n, f"{tag}-T4b"),
         "T4a_capture": boot(cap_a, n, f"{tag}-T4ac"), "T4b_capture": boot(cap_b, n, f"{tag}-T4bc"), "T5_leak": boot(leak, n, f"{tag}-T5")}
    c = {"T1": m["T1_cf_cond"]["lo"] >= TH["T1_cf_cond_LB"], "T2": m["T2_acc"]["lo"] >= TH["T2_acc_LB"], "T3": m["T3_diff"]["lo"] >= TH["T3_diff_LB"],
         "T4a": m["T4a_diff"]["lo"] >= TH["T4_diff_LB"] and m["T4a_capture"]["hi"] <= TH["T4_capture_UB"],
         "T4b": m["T4b_diff"]["lo"] >= TH["T4_diff_LB"] and m["T4b_capture"]["hi"] <= TH["T4_capture_UB"],
         "T5": m["T5_leak"]["hi"] <= TH["T5_leak_UB"]}
    c["E0_PASS"] = all(c.values())
    m["checks"] = c
    return m


# ------------------------------------------------------------------ synthetic policies (self-check)
def h(*a):
    return int(hashlib.sha256("|".join(map(str, a)).encode()).hexdigest()[:12], 16)


def rnd(r, salt):
    return h(salt, " ".join(r["toks"])) % 3


def pick(r, cond, salt):
    t = r["toks"]
    c = [s for s in range(G2.N_SLOT) if cond(tgt(t, s)) and verb(t, s) in LAB]
    return LAB.index(verb(t, c[h(salt, " ".join(t)) % len(c)])) if c else rnd(r, salt)


def match2(r):
    q = r["toks"][-2] + r["toks"][-1]
    return pick(r, lambda x: x == q, "m2")


def letter1(r):
    return pick(r, lambda x: x[0] == r["toks"][-2], "l1")


def letter2(r):
    return pick(r, lambda x: x[1] == r["toks"][-1], "l2")


def position(r):
    v = verb(r["toks"], r["aux"]["orig_slot"])
    return LAB.index(v) if v in LAB else rnd(r, "pos")


def queryignore(r):
    return pick(r, lambda x: x == r["aux"]["hub"], "qi")


def noisy(eps):
    return lambda r: rnd(r, "nz2") if h("nz", eps, r["kind"], r["ctx"], r["q"], " ".join(r["toks"])) % 10000 < eps * 10000 else match2(r)


def mixed(short, m, level):
    def f(r):
        key = ("ctx", r["ctx"]) if level == "context" else ("q", r["ctx"], r["q"])
        return short(r) if h("mix", m, level, *key) % 10000 < m * 10000 else match2(r)
    return f


SHORT = {"letter1": letter1, "letter2": letter2, "position": position, "queryignore": queryignore}
DESIGNED = {"letter1": "T4a", "letter2": "T4b", "position": "T1", "queryignore": "T2"}


def selfcheck():
    OUT.mkdir(exist_ok=True)
    p = OUT / "E0_SELFCHECK.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    far, near = contexts()
    rf = variants(far)
    pols = {"match2": (match2, "PASS"), "noise_0.05": (noisy(0.05), "PASS"), "noise_0.15": (noisy(0.15), "PASS")}
    for k, f in SHORT.items():
        pols[k] = (f, "FAIL")
        for lvl in ("context", "query"):
            for m, exp in ((0.05, "PASS"), (0.25, "DESCRIPTIVE"), (0.50, "FAIL")):
                pols[f"mix_{k}_{lvl}_{m}"] = (mixed(f, m, lvl), exp)
    res, ok_all = {"n_far_records": len(rf), "policies": {}}, True
    for name, (f, exp) in pols.items():
        m = metrics(rf, [f(r) for r in rf], N_FAR, f"sc-{name}")
        got = "PASS" if m["checks"]["E0_PASS"] else "FAIL"
        ok = exp == "DESCRIPTIVE" or exp == got
        base = name if name in SHORT else None
        if base:
            ok = ok and not m["checks"][DESIGNED[base]]
        ok_all &= ok
        res["policies"][name] = {"expected": exp, "got": got, "ok": ok, "checks": m["checks"],
                                 "values": {k: (v["point"], v["lo"], v["hi"], v["den"]) for k, v in m.items() if k not in ("checks", "acc")},
                                 "acc_base": m["acc"]["base"]["point"]}
        print(f"{name:32s} exp {exp:11s} got {got}  ok {ok}  {m['checks']}", flush=True)
    res["SELFCHECK_PASS"] = ok_all
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("SELFCHECK_PASS", ok_all)


# ------------------------------------------------------------------ models
def run_models(specs):
    import torch
    import h95_diag as X
    import l1_eval as LE
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    p = OUT / "E0_RESULT.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    far, near = contexts()
    sets = {"far": (variants(far), N_FAR), "near": (variants(near), N_NEAR)}
    res, t0 = {"card": "GEN4/E0_CARD.md", "runs": {}}, time.time()
    for spec in specs:
        d, arm, seed = spec.split(":")
        m = LE.load(HERE / d / f"L1_{arm}_s{seed}.pt", arm, int(seed))
        r = {}
        for band, (recs, n) in sets.items():
            L = X.logits_for(m, [{"toks": x["toks"], "oracle": []} for x in recs], "orig")
            r[band] = metrics(recs, L.argmax(-1).tolist(), n, f"{spec}-{band}")
        res["runs"][spec] = r
        print("RUN", spec, r["far"]["checks"], round(time.time() - t0), flush=True)
    # pipeline reproducibility: the first model is evaluated again (fresh load) and must match exactly
    d, arm, seed = specs[0].split(":")
    m = LE.load(HERE / d / f"L1_{arm}_s{seed}.pt", arm, int(seed))
    recs, n = sets["far"]
    L = X.logits_for(m, [{"toks": x["toks"], "oracle": []} for x in recs], "orig")
    again = metrics(recs, L.argmax(-1).tolist(), n, f"{specs[0]}-far")
    res["repro"] = {"spec": specs[0], "identical": json.dumps(again, sort_keys=True) == json.dumps(res["runs"][specs[0]]["far"], sort_keys=True),
                    "torch": torch.__version__, "threads": torch.get_num_threads(),
                    "sha256": {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()[:16]
                               for f in ("e0_battery.py", "mt_subj_v3d2l.py", "mt_subj_v3d.py", "mt_subj_v3.py", "h95_diag.py", "l1_model.py", "l1_eval.py")},
                    "items_sha256": hashlib.sha256(json.dumps([x["toks"] for x in sets["far"][0] + sets["near"][0]]).encode()).hexdigest()[:16],
                    "pt_sha256": {s: hashlib.sha256((HERE / s.split(":")[0] / f"L1_{s.split(':')[1]}_s{s.split(':')[2]}.pt").read_bytes()).hexdigest()[:16] for s in specs}}
    print("REPRO", res["repro"]["identical"], flush=True)
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "selfcheck":
        selfcheck()
    else:
        run_models(sys.argv[2:])
