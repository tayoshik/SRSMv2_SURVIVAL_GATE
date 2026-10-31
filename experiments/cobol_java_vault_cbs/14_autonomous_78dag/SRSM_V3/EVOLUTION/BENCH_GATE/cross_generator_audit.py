#!/usr/bin/env python3
"""A5-07 cross-generator shortcut audit (CROSS_GENERATOR_SHORTCUT_AUDIT_PLAN.md, frozen in f57f8f4). Data only.
Reads generator code and DOE-L development data; never reads model outputs / scores / results, N2 TEST or FAM5.
Usage (WSL venv, 1 thread): python cross_generator_audit.py -> CROSS_GENERATOR_SHORTCUT_AUDIT_RESULTS.json"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(V3 / "POST_N2" / "DOE_L"))
import gate_core as GC  # noqa: E402
import doe_l_generator as GL  # noqa: E402  (imports DOE_N2/doe_n2_generator and DOE_N1 helpers)
import doe_n2_generator as GN  # noqa: E402

OUT = HERE / "CROSS_GENERATOR_SHORTCUT_AUDIT_RESULTS.json"
G1 = GN.G1
NL, LW, LAST = GN.N_LINES, GN.LW, GN.LAST
ZONE = np.array([0 if i in set(GN.NEAR_ZONE) else 2 if i in GN.FAR_SET else 1 for i in range(NL)])  # 0 near 1 mid 2 far
CHARS = sorted(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ" + GN.DVERBS + "-;?"))
CI = np.full(256, -1, int)
for i, c in enumerate(CHARS):
    CI[ord(c)] = i
VERB8 = list(GN.DVERBS) + ["?"]
LABS = ["YES", "NO", "INSUFFICIENT_EVIDENCE"]
BOOT_SEED = 20263801


def mem_available_mb():
    try:
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemAvailable"):
                return int(ln.split()[1]) // 1024
    except OSError:
        pass
    return 10 ** 6


# ------------------------------------------------------------------ data
def read_jsonl(p, keep=None):
    rows = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            rows.append({k: r[k] for k in keep} if keep else r)
    return rows


KEEP = ["rendered_input", "label", "factors", "latent_id", "twin_role", "cell"]


def gen_train(mod, seed, per_combo):
    rng, rows = random.Random(seed), []
    for combo in itertools.product((0, 1), repeat=8):
        lv = dict(zip("ABCDEFGH", combo))
        for j in range(per_combo):
            L = mod.safe_latent(rng, lv, ("FAM1", "FAM2")[j % 2], "train", "YES" if (j // 2) % 2 == 0 else "NO")
            it = GN.item(L, bool(lv["F"]), f"aud-{j}")
            rows.append({k: it[k] for k in KEEP})
    random.Random(seed + "-order").shuffle(rows)
    return rows


def gen_pairs(mod, seed, per_cell):
    rng, rows = random.Random(seed), []
    for c in GN.design_cells():
        if c["B"] != 1:
            continue
        lv = {f: c[f] for f in "ABCDEGH"}
        for j in range(per_cell):
            L = mod.safe_latent(rng, lv, ("FAM3", "FAM4")[j % 2], "test", "YES" if (j // 2) % 2 == 0 else "NO")
            lid = f"{c['cell']}-AUD-L{j:03d}"
            for missing in (False, True):
                it = GN.item(L, missing, lid + ("-M" if missing else "-P"), c["cell"], lid)
                rows.append({k: it[k] for k in KEEP})
    return rows


# ------------------------------------------------------------------ features
def families(rows):
    T = np.frombuffer("".join(r["rendered_input"] for r in rows).encode(), np.uint8).reshape(len(rows), -1)
    n, L = T.shape
    assert L == GN.TOTAL
    code = CI[T]
    assert (code >= 0).all(), "unexpected character"
    K = len(CHARS)
    F = {}
    F["UNIGRAM"] = np.stack([np.bincount(code[i], minlength=K) for i in range(n)]).astype(np.float32)
    bg = code[:, :-1] * K + code[:, 1:]
    F["BIGRAM"] = np.bincount((bg + np.arange(n)[:, None] * K * K).ravel(), minlength=n * K * K).reshape(n, K * K).astype(np.float32)
    lines = T[:, :NL * LW].reshape(n, NL, LW)
    pad = (lines == np.frombuffer(GN.PAD.encode(), np.uint8)).all(2)
    verb = lines[:, :, 2]
    vc = np.stack([(verb == ord(v)) & ~pad for v in VERB8], 2)                     # n, NL, 8
    F["VERBCOUNT"] = vc.sum(1).astype(np.float32)
    F["ZONEVERB"] = np.concatenate([vc[:, ZONE == z].sum(1) for z in range(3)], 1).astype(np.float32)
    amark = (lines[:, :, 0] == ord("?")) & (lines[:, :, 1] == ord("?"))
    vmark = (verb == ord("?"))
    F["STRUCT"] = np.stack([np.full(n, L), (T == ord(";")).sum(1), (T == ord("?")).sum(1), amark.sum(1), pad.sum(1),
                            (~pad).sum(1), np.full(n, NL * LW)], 1).astype(np.float32)
    dist = LAST - LW * np.arange(NL)
    mk = vmark | amark
    mstats = np.stack([np.where(mk, dist, 10 ** 4).min(1), (mk * dist).sum(1) / np.maximum(mk.sum(1), 1),
                       np.where(mk, dist, -1).max(1)], 1)
    F["MARKPOS"] = np.concatenate([vmark, amark, mstats], 1).astype(np.float32)
    up = lambda a: np.clip(a.astype(int) - ord("A"), -1, 25)                      # noqa: E731
    idf = []
    for pos in (0, 1, 3, 4):
        a = up(lines[:, :, pos])
        ok = (a >= 0) & ~pad
        idf.append(np.stack([((a == k) & ok).sum(1) for k in range(26)], 1))
    idf = np.concatenate(idf, 1)
    act = lines[:, :, 0].astype(int) * 256 + lines[:, :, 1]
    tgt = lines[:, :, 3].astype(int) * 256 + lines[:, :, 4]
    dact = np.array([len(set(a[~p & ~am])) for a, p, am in zip(act, pad, amark)])
    dtgt = np.array([len(set(t[~p])) for t, p in zip(tgt, pad)])
    F["IDFREQ"] = np.concatenate([idf, idf.reshape(n, 4, 26).max(2), dact[:, None], dtgt[:, None]], 1).astype(np.float32)
    x0, x1 = T[:, -2].astype(int), T[:, -1].astype(int)
    xt = (lines[:, :, 3] == x0[:, None]) & (lines[:, :, 4] == x1[:, None]) & ~pad
    xa = (lines[:, :, 0] == x0[:, None]) & (lines[:, :, 1] == x1[:, None]) & ~pad
    nm = (((lines[:, :, 3] == x0[:, None]) != (lines[:, :, 4] == x1[:, None]))
          | ((lines[:, :, 3] == x1[:, None]) & (lines[:, :, 4] == x0[:, None]))) & ~pad
    last = np.where(xt, dist, 10 ** 4).min(1)
    F["QUERYID"] = np.stack([xt.sum(1), xa.sum(1), nm.sum(1), *[(xt & (ZONE == z)).sum(1) for z in range(3)], last],
                            1).astype(np.float32)
    return F


DENSE = ["VERBCOUNT", "ZONEVERB", "UNIGRAM", "STRUCT", "IDFREQ"]
ALLF = ["VERBCOUNT", "ZONEVERB", "UNIGRAM", "BIGRAM", "STRUCT", "MARKPOS", "IDFREQ"]


def cat(F, ks, msum=False):
    parts = [F[k] for k in ks] + ([F["MARKPOS"][:, -3:]] if msum else [])
    return np.concatenate(parts, 1)


def r_sc(F):
    v = F["VERBCOUNT"]
    S = np.zeros((len(v), 3))
    S[:, 0] = v[:, VERB8.index("s")] - v[:, VERB8.index("c")]
    return S


# ------------------------------------------------------------------ responses
def item_aucs(S, y, subsets):
    out = {}
    for name, m in subsets.items():
        r = {"3class": GC.macro_auc(S[m], y[m])}
        yn = m & (y < 2)
        r["yes_vs_no"] = GC._rank_auc(S[yn, 0] - S[yn, 1], y[yn] == 0) if yn.any() else None
        lse = np.logaddexp(S[m, 0], S[m, 1])
        r["open_vs_not"] = GC._rank_auc(S[m, 2] - lse, y[m] == 2)
        out[name] = r
    return out


def pair_index(rows):
    idx = {}
    for i, r in enumerate(rows):
        idx.setdefault(r["latent_id"], {})[r["twin_role"]] = i
    P = np.array([[d["present"], d["missing"]] for d in idx.values() if len(d) == 2])
    return P


def pair_auc(s, P, boot=True):
    d = s[P[:, 0]] - s[P[:, 1]]
    v = (d > 0) + 0.5 * (d == 0)
    a = float(v.mean())
    if not boot:
        return a
    rng = np.random.default_rng(BOOT_SEED)
    bs = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)])
    return {"auc": a, "ci": [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]}


def l1_score(S):
    P = np.exp(S - S.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
    p_yes, p_open = P[:, 0], P[:, 2]
    return 1 - (1 - p_yes) * (p_open / np.maximum(1 - p_yes, 1e-12))


def labels(rows):
    return np.array([LABS.index(r["label"]) for r in rows])


def subsets_of(rows):
    f = lambda k: np.array([r["factors"][k] for r in rows])                      # noqa: E731
    A, B, E, G = f("A"), f("B"), f("E"), f("G")
    return {"all": np.ones(len(rows), bool), "A0": A == 0, "A1": A == 1, "near": B == 0, "far": B == 1,
            "E0G0": (E == 0) & (G == 0)}


def audit_target(name, fit_rows, eval_rows, pairfit_rows, paireval_sets, extra_eval=None):
    t0 = time.time()
    oracle_ok = all(G1.oracle(r["rendered_input"]) == r["label"] for rs in [fit_rows, eval_rows, pairfit_rows,
                    *paireval_sets.values(), *(extra_eval or {}).values()] for r in rs)
    Ff, Fe = families(fit_rows), families(eval_rows)
    yf, ye = labels(fit_rows), labels(eval_rows)
    sub = subsets_of(eval_rows)
    models = {}
    for fam in Ff:
        models[f"LR_{fam}"] = (GC.fit_logreg(Ff[fam], yf, 3), lambda F, fam=fam: F[fam])
    models["LR_ALL"] = (GC.fit_logreg(cat(Ff, ALLF), yf, 3), lambda F: cat(F, ALLF))
    for d in (3, 5):
        models[f"TREE{d}"] = (GC.fit_tree(cat(Ff, DENSE, True), yf, 3, d), lambda F: cat(F, DENSE, True))
    models["TREE5_Q"] = (GC.fit_tree(cat(Ff, ["QUERYID", "STRUCT"]), yf, 3, 5), lambda F: cat(F, ["QUERYID", "STRUCT"]))
    item = {p: item_aucs(m(sel(Fe)), ye, sub) for p, (m, sel) in models.items()}
    item["R_SC"] = item_aucs(r_sc(Fe), ye, sub)
    extra = {}
    for en, rows in (extra_eval or {}).items():
        Fx, yx = families(rows), labels(rows)
        extra[en] = {p: item_aucs(m(sel(Fx)), yx, subsets_of(rows)) for p, (m, sel) in models.items()}
        extra[en]["R_SC"] = item_aucs(r_sc(Fx), yx, subsets_of(rows))
    del Ff, Fe
    # pair level: binary present/missing probes fitted on fresh twin pairs; L1-form from the item-level models
    Fp = families(pairfit_rows)
    yp = np.array([r["twin_role"] == "present" for r in pairfit_rows], int)
    pmodels = {}
    for fam in Fp:
        pmodels[f"BIN_LR_{fam}"] = (GC.fit_logreg(Fp[fam], yp, 2), lambda F, fam=fam: F[fam])
    pmodels["BIN_LR_ALL"] = (GC.fit_logreg(cat(Fp, ALLF), yp, 2), lambda F: cat(F, ALLF))
    pmodels["BIN_TREE5"] = (GC.fit_tree(cat(Fp, DENSE, True), yp, 2, 5), lambda F: cat(F, DENSE, True))
    del Fp
    pair = {}
    for pn, rows in paireval_sets.items():
        Fq, P = families(rows), pair_index(rows)
        res = {}
        for p, (m, sel) in pmodels.items():
            S = m(sel(Fq))
            res[p] = pair_auc(S[:, 1] - S[:, 0], P)
        for p, (m, sel) in models.items():
            res[f"L1FORM_{p}"] = pair_auc(l1_score(m(sel(Fq))), P)
        res["R_SC"] = pair_auc(r_sc(Fq)[:, 0], P)
        pair[pn] = {"n_pairs": int(len(P)), "probes": res}
    print(name, f"{time.time() - t0:.0f}s", flush=True)
    return {"oracle_all_match": oracle_ok, "n_fit": len(fit_rows), "n_eval": len(eval_rows),
            "n_pairfit": len(pairfit_rows), "item_level": item, "item_level_extra": extra, "pair_level": pair}


def classify(res):
    pair_short, weak, tie_ok = [], [], True
    for pn, d in res["pair_level"].items():
        if not pn.endswith("far"):
            continue
        for p, v in d["probes"].items():
            if v["ci"][0] > 0.52:
                pair_short.append([pn, p, v["auc"], v["ci"]])
            elif v["auc"] >= 0.52:
                weak.append([pn, p, v["auc"], v["ci"]])
        for p in ("BIN_LR_VERBCOUNT", "BIN_LR_UNIGRAM", "BIN_LR_STRUCT", "R_SC"):
            tie_ok &= d["probes"][p]["auc"] == 0.5
    tl = []
    for src in [res["item_level"], *res["item_level_extra"].values()]:
        for p, subs in src.items():
            for s, r in subs.items():
                for k, a in r.items():
                    if a is not None and a >= 0.52:
                        tl.append([p, s, k, a])
    serious = [t for t in tl if t[3] >= 0.55]
    return {"PAIR_SHORTCUT": pair_short, "WEAK_RESIDUAL": weak, "PAIR_TIE_SANITY_PASS": bool(tie_ok),
            "TRAINING_LABEL_SHORTCUT": bool(tl), "TRAINING_LABEL_SHORTCUT_SERIOUS": bool(serious),
            "training_label_hits_top20": sorted(tl, key=lambda t: -t[3])[:20], "n_training_label_hits": len(tl)}


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    if mem_available_mb() < 1000:
        raise SystemExit("STOP: MemAvailable < 1.0 GB")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()                 # noqa: E731
    DL = V3 / "POST_N2" / "DOE_L" / "DATA"
    inputs = {"doe_l_generator.py": sha(GL.__file__), "doe_n2_generator.py": sha(GN.__file__),
              "doe_n1_generator.py": sha(G1.__file__), "gate_core.py": sha(GC.__file__), "this_script": sha(__file__),
              "DEV_TRAIN_32K.jsonl": sha(DL / "DEV_TRAIN_32K.jsonl"), "DEV_VAL.jsonl": sha(DL / "DEV_VAL.jsonl")}
    res = {"plan": "BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_PLAN.md (f57f8f4)", "inputs_sha256": inputs, "targets": {}}
    # DOE-L
    t32 = read_jsonl(DL / "DEV_TRAIN_32K.jsonl", KEEP)
    val = read_jsonl(DL / "DEV_VAL.jsonl", KEEP + ["population"])
    vfar = [r for r in val if r["population"] == "far"]
    vnear = [r for r in val if r["population"] == "near"]
    res["targets"]["DOE_L"] = audit_target("DOE_L", t32[:16384], t32[16384:], gen_pairs(GL, "XGEN-AUDIT-DOEL-pairfit", 120),
                                           {"DEV_VAL_far": vfar, "DEV_VAL_near": vnear})
    del t32, val, vfar, vnear
    # N2 corrected generator (fresh seeds; N2 TEST / FAM5 untouched)
    n2train = read_jsonl(V3 / "DOE_N2" / "DATA" / "N2_train.jsonl", KEEP)
    inputs["N2_train.jsonl"] = sha(V3 / "DOE_N2" / "DATA" / "N2_train.jsonl")
    res["targets"]["N2"] = audit_target("N2", gen_train(GN, "XGEN-AUDIT-N2-trainfit", 64), gen_train(GN, "XGEN-AUDIT-N2-traineval", 64),
                                        gen_pairs(GN, "XGEN-AUDIT-N2-pairfit", 120),
                                        {"N2_fresh_far": gen_pairs(GN, "XGEN-AUDIT-N2-paireval", 40)},
                                        extra_eval={"N2_train_actual": n2train})
    for t in res["targets"].values():
        t["classification"] = classify(t)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v["classification"] for k, v in res["targets"].items()}, indent=1))


if __name__ == "__main__":
    main()
