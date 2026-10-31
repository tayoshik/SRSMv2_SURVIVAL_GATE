#!/usr/bin/env python3
"""GENERATOR_SHORTCUT_GATE for MT-SUBJ-v3-LADDER (amendment §3, frozen in 425a117). Data only, no model.
14 configs (N in 4,6,8,12,16,23,30 x CHAR/ATOM) + v1 positive control + NULL control + oracle sanity.
Usage (WSL venv; v1 control imports torch): python mt_gate_v3.py -> MT_SUBJ_V3_GATE_RESULTS.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import gate_core as GC  # noqa: E402
import mt_subj_v3 as G  # noqa: E402

OUT = HERE / "MT_SUBJ_V3_GATE_RESULTS.json"
N = 20000
NS = G.N_SLOT
VERB8 = list(G.VERBS) + ["-"]
SPECIAL = {"?", ";", "-", "_"}


def h(s, m):
    return zlib.crc32(s.encode()) % m


def gen(cfg, split):
    rng = random.Random(f"MTv3-GATE-{cfg}-{split}")
    return [G.example_v3(rng, cfg) for _ in range(N)]


def gen_v1(split):
    import mt_subj as M1
    rng = random.Random(f"MTv1-GATE-{split}")
    out = []
    for text, y, rel, far in (M1.example(rng, False) for _ in range(N)):
        out.append((list(text), y, rel, far))           # v1 text: 30 x 6 chars + '?' + x  (same geometry)
    return out


def rows_of(toks):
    out = []
    for s in range(NS):
        r = toks[6 * s:6 * s + 6]
        if r == G.PAD_ROW:
            out.append(None)
        elif r[0].startswith("<"):
            out.append((r[0][1:3], r[2], r[3][1:3]))
        else:
            out.append((r[0] + r[1], r[2], r[3] + r[4]))
    return out


def qx(toks):
    return toks[-1][1:3] if toks[-1].startswith("<") else toks[-2] + toks[-1]


def tok_key(t):
    return "ID" + str(h(t, 64)) if t.startswith("<") else t


def families(items):
    F = {k: [] for k in ("VERBCOUNT", "UNIGRAM", "BIGRAM", "TRIGRAM_SEL", "STRUCT", "POSVERB", "ZONEVERB", "IDFREQ", "QUERYID")}
    ukeys = sorted(set(G.LET + G.VERBS + ";?-_")) + [f"ID{i}" for i in range(64)]
    ui = {k: i for i, k in enumerate(ukeys)}
    zone = [0 if G.dist(s) <= G.NEAR_MAX else 2 if G.dist(s) >= G.FAR_MIN else 1 for s in range(NS)]
    for toks, y, rel, far in items:
        rows = rows_of(toks)
        x = qx(toks)
        vs = [r[1] if r else "-" for r in rows]
        vc = Counter(v for v in vs if v != "-")
        F["VERBCOUNT"].append([vc[c] for c in G.VERBS])
        u = np.zeros(len(ukeys))
        for t in toks:
            u[ui[tok_key(t)]] += 1
        F["UNIGRAM"].append(u)
        b = np.zeros(2048)
        for a, c in zip(toks, toks[1:]):
            b[h(tok_key(a) + "|" + tok_key(c), 2048)] += 1
        F["BIGRAM"].append(b)
        tr = np.zeros(2048)
        for i in range(1, len(toks) - 1):
            if toks[i] in SPECIAL or (i % 6 == 2 and i < 180):
                tr[h(tok_key(toks[i - 1]) + "|" + tok_key(toks[i]) + "|" + tok_key(toks[i + 1]), 2048)] += 1
        F["TRIGRAM_SEL"].append(tr)
        F["STRUCT"].append([toks.count(";"), toks.count("?"), toks.count("-"), toks.count("_"), sum(r is None for r in rows),
                            sum(r is not None for r in rows), len(toks), toks.index("?")])
        pv = np.zeros(NS * 8)
        for s, v in enumerate(vs):
            pv[s * 8 + VERB8.index(v)] = 1
        F["POSVERB"].append(pv)
        zv = np.zeros(3 * 8)
        for s, v in enumerate(vs):
            zv[zone[s] * 8 + VERB8.index(v)] += 1
        F["ZONEVERB"].append(zv)
        ev = [r for r in rows if r]
        ah, th = np.zeros(64), np.zeros(64)
        for r in ev:
            ah[h(r[0], 64)] += 1
            th[h(r[2], 64)] += 1
        lf = [Counter(r[2][0] for r in ev), Counter(r[2][1] for r in ev), Counter(r[0][0] for r in ev), Counter(r[0][1] for r in ev)]
        F["IDFREQ"].append(list(ah) + list(th) + [ah.max(), th.max(), len({r[0] for r in ev}), len({r[2] for r in ev})]
                           + [f[c] for f in lf for c in G.LET] + [max(f.values()) for f in lf])
        es = [s for s, r in enumerate(rows) if r and r[2] == x]
        oh = np.zeros(NS)
        if es:
            oh[es[0]] = 1
        F["QUERYID"].append([sum(r[2] == x for r in ev), sum(r[0] == x for r in ev), *oh, G.dist(es[0]) if es else -1])
    return {k: np.asarray(v, np.float32) for k, v in F.items()}


def r_count(items):
    return np.array([[sum(r is not None and r[1] == c for r in rows_of(t)) for c in "sck"] for t, *_ in items], float)


def r_qfree(items):
    tie = random.Random("gate-tie")
    S = np.zeros((len(items), 3))
    for i, (toks, *_r) in enumerate(items):
        ev = [r for r in rows_of(toks) if r]
        if toks[-1].startswith("<"):
            cnt = Counter(r[2] for r in ev)
            m = max(cnt.values())
            xh = tie.choice(sorted(k for k, v in cnt.items() if v == m))
        else:
            xh = ""
            for p in (0, 1):
                cnt = Counter(r[2][p] for r in ev)
                m = max(cnt.values())
                xh += tie.choice(sorted(k for k, v in cnt.items() if v == m))
        hit = [r for r in ev if r[2] == xh]
        if hit and hit[0][1] in "sck":
            S[i, "sck".index(hit[0][1])] = 1
    return S


def oracle_v1v3(toks):
    rows = rows_of(toks)
    x = qx(toks)
    hits = [r for r in rows if r and r[2] == x]
    return "sck".index(hits[0][1]) if len(hits) == 1 and hits[0][1] in "sck" else None


TREEF = ["VERBCOUNT", "UNIGRAM", "STRUCT", "IDFREQ", "POSVERB", "ZONEVERB"]
ALLF = ["VERBCOUNT", "UNIGRAM", "BIGRAM", "TRIGRAM_SEL", "STRUCT", "POSVERB", "ZONEVERB", "IDFREQ"]


def run(name, fi, ei, ye_override=None):
    t0 = time.time()
    yf = np.array([e[1] for e in fi])
    ye = np.array([e[1] for e in ei]) if ye_override is None else ye_override
    far = np.array([e[3] for e in ei])
    sub = {"far": far, "all": np.ones(len(ei), bool)}
    Ff, Fe = families(fi), families(ei)
    cat = lambda F, ks: np.concatenate([F[k] for k in ks], 1)      # noqa: E731
    S = {"R_COUNT": r_count(ei), "R_QFREE_MODE": r_qfree(ei)}
    for k in Ff:
        S[f"LR_{k}"] = GC.fit_logreg(Ff[k], yf, 3)(Fe[k])
    S["LR_ALL"] = GC.fit_logreg(cat(Ff, ALLF), yf, 3)(cat(Fe, ALLF))
    S["LR_NGRAM"] = GC.fit_logreg(cat(Ff, ["BIGRAM", "TRIGRAM_SEL"]), yf, 3)(cat(Fe, ["BIGRAM", "TRIGRAM_SEL"]))
    for d in (3, 5):
        S[f"TREE{d}"] = GC.fit_tree(cat(Ff, TREEF), yf, 3, d)(cat(Fe, TREEF))
    S["TREE5_Q"] = GC.fit_tree(cat(Ff, ["QUERYID", "STRUCT"]), yf, 3, 5)(cat(Fe, ["QUERYID", "STRUCT"]))
    auc = {p: {s: GC.macro_auc(v[m], ye[m]) for s, m in sub.items()} for p, v in S.items()}
    ok, failing = GC.judge(auc)
    orc = float(np.mean([oracle_v1v3(t) == y for t, y, *_ in ei]))
    print(name, "PASS" if ok else "BLOCK", f"{time.time() - t0:.0f}s", flush=True)
    return {"PASS": ok, "failing": [list(f) for f in failing], "auc": auc, "oracle_acc": orc, "n_far": int(far.sum()),
            "eval_fingerprint": GC.fingerprint([(" ".join(t), y) for t, y, *_ in ei])}


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    res = {"amendment": "GEN4/MT_SUBJ_V3_LADDER_AMENDMENT.md (425a117)", "threshold": GC.THRESHOLD, "N": N,
           "hashes": {f: GC.file_sha256(HERE / f) for f in ("mt_subj_v3.py", "test_mt_subj_v3_invariants.py", "mt_gate_v3.py")}
           | {"gate_core.py": GC.file_sha256(HERE.parent / "BENCH_GATE" / "gate_core.py")}, "configs": {}}
    pc = run("v1", gen_v1("fit"), gen_v1("eval"))
    res["controls"] = {"POSITIVE_CONTROL_v1": pc, "POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT": any(f[0] == "R_COUNT" for f in pc["failing"])}
    for n in G.NS:
        for rep in G.REPS:
            cfg = G.cfg_name(n, rep)
            res["configs"][cfg] = run(cfg, gen(cfg, "fit"), gen(cfg, "eval"))
    ev = gen("L30C", "eval")
    yp = [e[1] for e in ev]
    random.Random("gate-null").shuffle(yp)
    res["controls"]["NULL_LABEL"] = run("null", gen("L30C", "fit"), ev, np.array(yp))
    oracle_ok = all(c["oracle_acc"] == 1.0 for c in res["configs"].values()) and pc["oracle_acc"] == 1.0
    ctrl_ok = res["controls"]["POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT"] and res["controls"]["NULL_LABEL"]["PASS"] and oracle_ok
    res["oracle_all_1.0"] = oracle_ok
    res["blocked_configs"] = [c for c, v in res["configs"].items() if not v["PASS"]]
    res["verdict"] = ("IMPLEMENTATION_BUG_GATE_CONTROL_FAILED" if not ctrl_ok else
                      "ALL_PASS" if not res["blocked_configs"] else "SOME_BLOCKED")
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(res["verdict"], res["blocked_configs"])


if __name__ == "__main__":
    main()
