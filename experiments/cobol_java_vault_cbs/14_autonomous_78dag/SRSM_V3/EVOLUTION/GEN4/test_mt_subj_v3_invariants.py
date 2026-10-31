#!/usr/bin/env python3
"""Exact generator invariant tests for MT-SUBJ-v3-LADDER (amendment §3). Run: python test_mt_subj_v3_invariants.py"""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mt_subj_v3 as G  # noqa: E402

N_LAT = 200


def stats(toks):
    rows = [G.row_ids(toks, s) for s in range(G.N_SLOT)]
    return {"len": len(toks), "hist": Counter(toks), "verbs": [r[1] if r else None for r in rows],
            "pads": [r is None for r in rows], "targets": Counter(r[2] for r in rows if r),
            "actors": [r[0] for r in rows if r], "query": toks[-3:]}


def check(toks, y, rel, far, meta, cfg):
    n, rep = G.parse_cfg(cfg)
    assert len(toks) == G.T and all(t in G.STOI for t in toks)
    rows = [G.row_ids(toks, s) for s in range(G.N_SLOT)]
    assert all(toks[G.LW * s + 5] == ";" for s in range(G.N_SLOT))
    assert sum(r is not None for r in rows) == n
    assert G.oracle(toks) == y
    x = G.query(toks)
    assert [s for s, r in enumerate(rows) if r and r[2] == x] == [rel]
    band = G.FAR if far else G.NEAR
    assert all(s in band for s in meta["centre_slots"]) and rel == meta["centre_slots"][0]
    assert {rows[s][1] for s in meta["centre_slots"]} == set("sck")
    tg = [r[2] for r in rows if r]
    ac = [r[0] for r in rows if r]
    assert len(set(tg)) == n and len(set(ac)) == n and not set(tg) & set(ac)
    dv = Counter(r[1] for s, r in enumerate(rows) if r and s not in meta["centre_slots"])
    assert dv == Counter(G.verb_multiset(n))
    if rep == "C":
        assert all(len(t) == 1 for t in toks) and toks[-3] == "?"
    else:
        assert toks[-2] == "?" and toks[-1].startswith("<")
        assert all(toks[G.LW * s + 1] == "_" and toks[G.LW * s + 4] == "_" for s, r in enumerate(rows) if r)


def test_invariants():
    for n in G.NS:
        for rep in G.REPS:
            cfg = G.cfg_name(n, rep)
            rng = random.Random(f"MTv3-INV-{cfg}")
            for _ in range(N_LAT):
                L = G.latent(rng, cfg)
                outs = [G.render(L, y) for y in range(3)]
                for y, ((toks, yy, rel, far), meta) in enumerate(outs):
                    assert yy == y
                    check(toks, y, rel, far, meta, cfg)
                S = [stats(o[0][0]) for o in outs]
                assert all(s == S[0] for s in S[1:])
                assert len({o[0][3] for o in outs}) == 1


def test_char_atom_geometry_identical():
    for n in G.NS:
        for seed in range(20):
            Lc = G.latent(random.Random(f"geo-{n}-{seed}"), G.cfg_name(n, "C"))
            La = dict(Lc, cfg=G.cfg_name(n, "A"))
            (tc, yc, rc, fc), _ = G.render(Lc, 1)
            (ta, ya, ra, fa), _ = G.render(La, 1)
            assert (yc, rc, fc) == (ya, ra, fa)
            assert [G.row_ids(tc, s) for s in range(G.N_SLOT)] == [G.row_ids(ta, s) for s in range(G.N_SLOT)]
            assert all(tc[G.LW * s + k] == ta[G.LW * s + k] for s in range(G.N_SLOT) for k in (2, 5))   # verb / ';' slots


def test_determinism_and_path():
    for cfg in ("L04C", "L30A"):
        r1, r2 = random.Random(f"p-{cfg}"), random.Random(f"p-{cfg}")
        for _ in range(30):
            ex = G.example_v3(r1, cfg)
            L = G.latent(r2, cfg)
            assert ex == G.render(L, r2.randrange(3))[0]


def test_mutation_detected():
    (toks, y, rel, far), meta = G.render(G.latent(random.Random(0), "L08C"), 0)
    bad = list(toks)
    s = next(s for s in range(G.N_SLOT) if G.row_ids(bad, s) and s not in meta["centre_slots"])
    bad[G.LW * s + 2] = "w" if bad[G.LW * s + 2] != "w" else "r"
    try:
        check(bad, y, rel, far, meta, "L08C")
    except AssertionError:
        return
    raise AssertionError("verb mutation not detected")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
