#!/usr/bin/env python3
"""GENERATOR_SHORTCUT_GATE for MT-SUBJ (amendment §6, frozen in 1b7aab7). Data only; no model is trained or loaded.
v1 positive control needs GEN3/mt_subj.py (imports torch) -> run in the WSL venv.
Usage: python mt_gate.py  -> MT_SUBJ_V2_GATE_RESULTS.json (refuses to overwrite)"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import gate_core as GC  # noqa: E402
import mt_subj_v2 as V2  # noqa: E402

OUT = HERE / "MT_SUBJ_V2_GATE_RESULTS.json"
N = 20000
VOCAB = sorted(set(V2.LET + V2.VERBS + ";?"))
CI = {c: i for i, c in enumerate(VOCAB)}
NR = V2.N_EV


# ------------------------------------------------------------------ data
def gen_v2(cfg, split):
    rng = random.Random(f"MTv2-GATE-{cfg}-{split}")
    out = [V2.example_v2(rng, cfg, with_meta=True) for _ in range(N)]
    return [e for e, _ in out], [m["hard"] for _, m in out]


def gen_v1(split):
    import mt_subj as M1                        # frozen v1 (torch import)
    rng = random.Random(f"MTv1-GATE-{split}")
    items = [M1.example(rng, False) for _ in range(N)]
    hard = []
    for text, y, rel, far in items:             # v1 "hard" branch, as in GEN3/readout_analysis.py
        x = text[-2:]
        tg = [text[6 * r + 3:6 * r + 5] for r in range(NR)]
        hard.append(all((tg[r][0] == x[0]) != (tg[r][1] == x[1]) for r in range(NR) if r != rel))
    return items, hard


# ------------------------------------------------------------------ features (text only)
def families(items, hard):
    F = {k: [] for k in ("VERBCOUNT", "UNIGRAM", "BIGRAM", "STRUCT", "POSVERB", "IDFREQ", "QUERYID")}
    for (text, y, rel, far), h in zip(items, hard):
        rs = [text[6 * r:6 * r + 6] for r in range(NR)]
        verbs = [r[2] for r in rs]
        tg, ac = [r[3:5] for r in rs], [r[0:2] for r in rs]
        x = text[-2:]
        vc = Counter(verbs)
        F["VERBCOUNT"].append([vc[c] for c in V2.VERBS])
        uc = Counter(text)
        F["UNIGRAM"].append([uc[c] for c in VOCAB])
        bg = np.zeros(len(VOCAB) ** 2)
        for a, b in zip(text, text[1:]):
            bg[CI[a] * len(VOCAB) + CI[b]] += 1
        F["BIGRAM"].append(bg)
        F["STRUCT"].append([text.count(";"), text.count("?"), text.index("?"), len(text), len(rs), float(h), float(far)])
        pv = np.zeros(NR * 7)
        for r, v in enumerate(verbs):
            pv[r * 7 + V2.VERBS.index(v)] = 1
        F["POSVERB"].append(pv)
        fr = [Counter(t[0] for t in tg), Counter(t[1] for t in tg), Counter(a[0] for a in ac), Counter(a[1] for a in ac)]
        idf = [f[c] for f in fr for c in V2.LET] + [max(f.values()) for f in fr] + [len(set(tg)), len(set(ac))]
        F["IDFREQ"].append(idf)
        ev = [r for r in range(NR) if tg[r] == x]
        e = ev[0] if ev else -1
        oh = np.zeros(NR)
        if e >= 0:
            oh[e] = 1
        F["QUERYID"].append([tg.count(x), ac.count(x), sum(t[0] == x[0] for t in tg), sum(t[1] == x[1] for t in tg),
                             *oh, V2.dist(e) if e >= 0 else -1])
    return {k: np.asarray(v, float) for k, v in F.items()}


def r_count(items):
    return np.array([[t[6 * r + 2] for r in range(NR)].count(c) for t, *_ in items for c in "sck"], float).reshape(-1, 3)


def r_qfree_mode(items):
    tie = random.Random("gate-tie")
    S = np.zeros((len(items), 3))
    for i, (text, *_r) in enumerate(items):
        tg = [text[6 * r + 3:6 * r + 5] for r in range(NR)]
        xh = ""
        for pos in (0, 1):
            cnt = Counter(t[pos] for t in tg)
            m = max(cnt.values())
            xh += tie.choice(sorted(c for c, v in cnt.items() if v == m))
        rows = [r for r in range(NR) if tg[r] == xh]
        if rows and text[6 * rows[0] + 2] in "sck":
            S[i, "sck".index(text[6 * rows[0] + 2])] = 1
    return S


LF = ["VERBCOUNT", "UNIGRAM", "STRUCT", "IDFREQ", "POSVERB"]
ALL = ["VERBCOUNT", "UNIGRAM", "BIGRAM", "STRUCT", "POSVERB", "IDFREQ"]


def run_config(name, fit, ev, y_eval_override=None):
    t0 = time.time()
    (fi, fh), (ei, eh) = fit, ev
    yf = np.array([e[1] for e in fi])
    ye = np.array([e[1] for e in ei]) if y_eval_override is None else y_eval_override
    far = np.array([e[3] for e in ei])
    hard = np.array(eh)
    subsets = {"far": far, "all": np.ones(len(ei), bool)}
    if hard.any():
        subsets["hard"] = hard
    Ff, Fe = families(fi, fh), families(ei, eh)
    scores = {"R_COUNT": r_count(ei), "R_QFREE_MODE": r_qfree_mode(ei)}
    for fam in Ff:
        scores[f"LR_{fam}"] = GC.fit_logreg(Ff[fam], yf, 3)(Fe[fam])
    cat = lambda F, ks: np.concatenate([F[k] for k in ks], 1)      # noqa: E731
    scores["LR_ALL"] = GC.fit_logreg(cat(Ff, ALL), yf, 3)(cat(Fe, ALL))
    for d in (3, 5):
        scores[f"TREE{d}_LF"] = GC.fit_tree(cat(Ff, LF), yf, 3, d)(cat(Fe, LF))
    scores["TREE5_Q"] = GC.fit_tree(cat(Ff, ["QUERYID", "STRUCT"]), yf, 3, 5)(cat(Fe, ["QUERYID", "STRUCT"]))
    aucs = {p: {s: GC.macro_auc(S[m], ye[m]) for s, m in subsets.items()} for p, S in scores.items()}
    ok, failing = GC.judge(aucs)
    acc = {p: {s: float((S[m].argmax(1) == ye[m]).mean()) for s, m in subsets.items()} for p, S in scores.items()}
    oracle = float(np.mean([V2.oracle(t) == y for t, y, *_ in ei]))
    print(name, "PASS" if ok else "BLOCK", f"{time.time() - t0:.0f}s", flush=True)
    return {"PASS": ok, "failing": [list(f) for f in failing], "auc": aucs, "acc_argmax": acc,
            "oracle_acc": oracle, "n_eval": len(ei), "n_far": int(far.sum()), "n_hard": int(hard.sum()),
            "eval_fingerprint": GC.fingerprint([(t, y) for t, y, *_ in ei])}


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    v1_sha = GC.file_sha256(HERE.parent / "GEN3" / "mt_subj.py")
    assert v1_sha == "c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9", "v1 changed"
    res = {"amendment": "GEN4/MT_SUBJ_V2_GENERATOR_AMENDMENT.md (1b7aab7)", "threshold": GC.THRESHOLD, "N": N,
           "hashes": {f: GC.file_sha256(p) for f, p in {
               "mt_subj_v2.py": HERE / "mt_subj_v2.py", "test_mt_subj_v2_invariants.py": HERE / "test_mt_subj_v2_invariants.py",
               "gate_core.py": HERE.parent / "BENCH_GATE" / "gate_core.py", "mt_gate.py": HERE / "mt_gate.py"}.items()},
           "v1_mt_subj_sha256": v1_sha, "configs": {}}
    res["controls"] = {"POSITIVE_CONTROL_v1": run_config("v1", gen_v1("fit"), gen_v1("eval"))}
    pc = res["controls"]["POSITIVE_CONTROL_v1"]
    res["controls"]["POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT"] = any(f[0] == "R_COUNT" for f in pc["failing"])
    for cfg in V2.CONFIGS:
        res["configs"][cfg] = run_config(cfg, gen_v2(cfg, "fit"), gen_v2(cfg, "eval"))
    ev = gen_v2("Aplus_h50", "eval")
    yperm = np.array([e[1] for e in ev[0]])
    random.Random("gate-null").shuffle(yperm_l := list(yperm))
    res["controls"]["NULL_LABEL"] = run_config("null", gen_v2("Aplus_h50", "fit"), ev, np.array(yperm_l))
    oracle_ok = pc["oracle_acc"] == 1.0 and all(c["oracle_acc"] == 1.0 for c in res["configs"].values())
    gate_ok = res["controls"]["POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT"] and res["controls"]["NULL_LABEL"]["PASS"] and oracle_ok
    v2_pass = all(c["PASS"] for c in res["configs"].values())
    res["verdict"] = ("IMPLEMENTATION_BUG_GATE_CONTROL_FAILED" if not gate_ok else
                      "MT-SUBJ-v2-CLEAN PASS" if v2_pass else "BLOCK_GENERATOR_SHORTCUT")
    res["oracle_all_1.0"] = oracle_ok
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(res["verdict"])


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
