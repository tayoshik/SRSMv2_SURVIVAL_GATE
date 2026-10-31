#!/usr/bin/env python3
"""Deterministic generator invariant tests for MT-SUBJ-v2-CLEAN (amendment §5). Exact equality wherever possible.
Run: python -m pytest test_mt_subj_v2_invariants.py   or   python test_mt_subj_v2_invariants.py
Must be re-run on every future change of mt_subj_v2.py (Constitution §38)."""
import ast
import hashlib
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mt_subj_v2 as G  # noqa: E402

V1 = HERE.parent / "GEN3" / "mt_subj.py"
V1_SHA = "c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9"
N_LAT = 300


def rows(text):
    return [text[6 * r:6 * r + 6] for r in range(G.N_EV)]


def stats(text):
    rs = rows(text)
    return {"verbs": [r[2] for r in rs], "unigram": Counter(text), "targets": Counter(r[3:5] for r in rs),
            "actors": [r[0:2] for r in rs], "n_ids": len({r[0:2] for r in rs} | {r[3:5] for r in rs}),
            "query": text[-3:], "len": len(text)}


def test_v1_frozen_and_constants_identical():
    assert hashlib.sha256(V1.read_bytes()).hexdigest() == V1_SHA
    tree = ast.parse(V1.read_text())
    v1 = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            try:
                val = ast.literal_eval(node.value)
            except ValueError:
                continue
            for t in node.targets:
                if isinstance(t, ast.Name):
                    v1[t.id] = val
                elif isinstance(t, ast.Tuple):
                    for n, v in zip(t.elts, val):
                        v1[n.id] = v
    assert (v1["LET"], v1["VERBS"], v1["LABELS"], v1["N_EV"], v1["LW"]) == (G.LET, G.VERBS, G.LABELS, G.N_EV, G.LW)
    assert G.T == 183


def check_item(text, y, rel, far, meta, cfg):
    near, far_rows = G.band_rows(cfg)
    assert len(text) == G.T and text[G.T - 3] == "?" and text.count("?") == 1 and text.count(";") == G.N_EV
    rs = rows(text)
    assert all(r[5] == ";" and r[2] in G.VERBS for r in rs)
    x = text[-2:]
    assert [i for i, r in enumerate(rs) if r[3:5] == x] == [rel]
    assert G.oracle(text) == y
    vc = Counter(r[2] for r in rs)
    assert all(vc[c] == 6 for c in "sck") and all(vc[c] == 3 for c in "rpnw") and sum(vc.values()) == 30
    tg = [r[3:5] for r in rs]
    ac = [r[0:2] for r in rs]
    assert len(set(tg)) == 30 and len(set(ac)) == 30 and not set(tg) & set(ac)
    band = far_rows if far else near
    assert all(p in band for p in meta["centre_rows"]) and rel == meta["centre_rows"][0]
    assert (rel in far_rows) == far and (far or G.dist(rel) <= G.NEAR_MAX)
    centres = [tg[p] for p in meta["centre_rows"]]
    assert centres[0] == x and len(set("".join(centres))) == 6
    assert {rs[p][2] for p in meta["centre_rows"]} == set("sck")
    if meta["hard"]:
        for i, t in enumerate(tg):
            if i in meta["centre_rows"]:
                continue
            share = [(t[0] == c[0]) + (t[1] == c[1]) for c in centres]
            assert sorted(share) == [0, 0, 1] and all(t[0] != c[0] or t[1] != c[1] for c in centres)
            j = share.index(1)
            assert all(t[0] != c[0] and t[1] != c[1] for k, c in enumerate(centres) if k != j)


def test_invariants_all_configs():
    for cfg in G.CONFIGS:
        rng = random.Random(f"MTv2-INV-{cfg}")
        n_hard = 0
        for _ in range(N_LAT):
            L = G.latent(rng, cfg)
            outs = [G.render(L, y) for y in range(3)]
            for y, ((text, yy, rel, far), meta) in enumerate(outs):
                assert yy == y
                check_item(text, y, rel, far, meta, cfg)
            S = [stats(o[0][0]) for o in outs]
            assert all(s == S[0] for s in S[1:])                         # identical across labels, exact
            assert len({o[0][3] for o in outs}) == 1 and len({o[1]["hard"] for o in outs}) == 1
            n_hard += L["hard"]
        assert (n_hard > 0) == (G.CONFIGS[cfg][1] > 0)


def test_determinism_and_example_path():
    for cfg in G.CONFIGS:
        a = [G.example_v2(random.Random(f"det-{cfg}"), cfg) for _ in range(3)]
        b = [G.example_v2(random.Random(f"det-{cfg}"), cfg) for _ in range(3)]
        assert a == b
        r1, r2 = random.Random(f"path-{cfg}"), random.Random(f"path-{cfg}")
        for _ in range(50):
            ex = G.example_v2(r1, cfg)
            L = G.latent(r2, cfg)
            y = r2.randrange(3)
            assert ex == G.render(L, y)[0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
