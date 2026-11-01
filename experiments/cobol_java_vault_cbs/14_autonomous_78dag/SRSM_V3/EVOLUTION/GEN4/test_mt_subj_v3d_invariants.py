#!/usr/bin/env python3
"""Exact generator invariant tests for MT-SUBJ-v3-DIST (H68 card section 3). Run: python test_mt_subj_v3d_invariants.py"""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mt_subj_v3 as V3  # noqa: E402
import mt_subj_v3d as G  # noqa: E402

N_LAT = 400


def stats(toks):
    rows = [G.row_ids(toks, s) for s in range(G.N_SLOT)]
    return {"len": len(toks), "hist": Counter(toks), "verbs": [r[1] for r in rows], "targets": Counter(r[2] for r in rows),
            "actors": [r[0] for r in rows], "query": toks[-3:]}


def check(toks, y, rel, far, meta, cfg):
    assert len(toks) == G.T and all(t in G.STOI for t in toks)
    rows = [G.row_ids(toks, s) for s in range(G.N_SLOT)]
    assert all(r is not None for r in rows) and all(toks[G.LW * s + 5] == ";" for s in range(G.N_SLOT))
    assert G.oracle(toks) == y
    x = G.query(toks)
    assert [s for s, r in enumerate(rows) if r[2] == x] == [rel]
    band = G.BANDS[cfg] if far else G.NEAR
    assert all(s in band for s in meta["centre_slots"]) and rel == meta["centre_slots"][0]
    assert {rows[s][1] for s in meta["centre_slots"]} == set("sck")
    tg, ac = [r[2] for r in rows], [r[0] for r in rows]
    assert len(set(tg)) == 30 and len(set(ac)) == 30 and not set(tg) & set(ac)
    dv = Counter(r[1] for s, r in enumerate(rows) if s not in meta["centre_slots"])
    assert dv == Counter(G.verb_multiset(30))
    assert all(len(t) == 1 for t in toks) and toks[-3] == "?"


def test_invariants():
    for cfg in G.BANDS:
        rng = random.Random(f"MTv3d-INV-{cfg}")
        seen = set()
        for _ in range(N_LAT):
            L = G.latent(rng, cfg)
            seen.add(L["far"])
            outs = [G.render(L, y) for y in range(3)]
            for y, ((toks, yy, rel, far), meta) in enumerate(outs):
                assert yy == y
                check(toks, y, rel, far, meta, cfg)
            S = [stats(o[0][0]) for o in outs]
            assert all(s == S[0] for s in S[1:])
            assert len({o[0][3] for o in outs}) == 1
        assert seen == {True, False}


def test_bands_partition():
    assert sorted(s for b in G.BANDS.values() for s in b) == list(range(25))
    assert not set(G.BANDS["D1"]) & set(G.NEAR)
    assert all(min(G.dist(s) for s in G.BANDS[c]) >= G.FAR_MIN for c in ("D3", "D4", "D5"))


def test_near_items_match_v3_path():
    """A near item is drawn by the same code path as v3: same draws give the same item when the first draw is near."""
    hits = 0
    for seed in range(300):
        r1, r2 = random.Random(f"n-{seed}"), random.Random(f"n-{seed}")
        a, b = G.latent(r1, "D3"), V3.latent(r2, "L30C")
        if not a["far"]:
            hits += 1
            assert {k: a[k] for k in b} == b
    assert hits > 100


def test_determinism_and_path():
    for cfg in ("D1", "D5"):
        r1, r2 = random.Random(f"p-{cfg}"), random.Random(f"p-{cfg}")
        for _ in range(30):
            ex = G.example_v3(r1, cfg)
            L = G.latent(r2, cfg)
            assert ex == G.render(L, r2.randrange(3))[0]


def test_mutation_detected():
    (toks, y, rel, far), meta = G.render(G.latent(random.Random(0), "D2"), 0)
    bad = list(toks)
    s = next(s for s in range(G.N_SLOT) if s not in meta["centre_slots"])
    bad[G.LW * s + 2] = "w" if bad[G.LW * s + 2] != "w" else "r"
    try:
        check(bad, y, rel, far, meta, "D2")
    except AssertionError:
        return
    raise AssertionError("verb mutation not detected")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
