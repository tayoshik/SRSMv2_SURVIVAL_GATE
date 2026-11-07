#!/usr/bin/env python3
"""Exact generator invariant tests for MT-SUBJ-v3-DIST-2L (H85 card section 2). Run: python test_mt_subj_v3d2l_invariants.py"""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mt_subj_v3d as V3D  # noqa: E402
import mt_subj_v3d2l as G  # noqa: E402
from test_mt_subj_v3d_invariants import check, stats  # noqa: E402

N_LAT = 400
N_FREQ = 30000
CELLS = ("D3", "D5")


def test_v3d_invariants():
    for cfg in G.BANDS:
        rng = random.Random(f"MTv3d2l-INV-{cfg}")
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


def test_hub_triple():
    for cfg in CELLS:
        rng = random.Random(f"MTv3d2l-HUB-{cfg}")
        for _ in range(2000):
            L = G.latent(rng, cfg)
            c = L["centres"]
            assert len(set(c)) == 3 and all(i in G.IDS for i in c)
            h = L["hub"]
            p1 = [i for i in c if i != h and i[0] == h[0]]
            p2 = [i for i in c if i != h and i[1] == h[1]]
            assert h in c and len(p1) == 1 and len(p2) == 1 and p1 != p2
            assert len(set("".join(c))) == 4
            assert {"H": h, "P1": p1[0], "P2": p2[0]}[L["role"]] == c[0]
            assert not set(L["dis"]) & set(c) and not set(L["actors"]) & (set(L["dis"]) | set(c))


def one_letter_acc(L, pos):
    x = L["centres"][0]
    return 1 / sum(i[pos] == x[pos] for i in L["centres"])


def test_role_uniform_and_ceilings():
    for cfg in CELLS:
        rng = random.Random(f"MTv3d2l-FREQ-{cfg}")
        roles, acc, acc_h, hub_hit = Counter(), {0: 0.0, 1: 0.0}, {0: [], 1: []}, 0
        for _ in range(N_FREQ):
            L = G.latent(rng, cfg)
            y = rng.randrange(3)
            (toks, _, _, _), meta = G.render(L, y)
            roles[L["role"]] += 1
            for p in (0, 1):
                a = one_letter_acc(L, p)
                acc[p] += a
                if L["role"] == "H":
                    acc_h[p].append(a)
            hs = next(s for s in meta["centre_slots"] if G.row_ids(toks, s)[2] == L["hub"])
            hub_hit += G.row_ids(toks, hs)[1] == G.LABELS[y]
        assert all(abs(roles[r] / N_FREQ - 1 / 3) < 0.01 for r in G.ROLES), roles
        assert all(abs(acc[p] / N_FREQ - 2 / 3) < 0.01 for p in (0, 1)), acc
        assert all(set(acc_h[p]) == {0.5} for p in (0, 1))
        assert abs(hub_hit / N_FREQ - 1 / 3) < 0.01, hub_hit


def test_pre_centre_draws_match_v3d():
    keys = ("far", "cslots", "lab", "dslots", "dverbs")
    for seed in range(300):
        r1, r2 = random.Random(f"pc-{seed}"), random.Random(f"pc-{seed}")
        a, b = G.latent(r1, "D3"), V3D.latent(r2, "D3")
        assert {k: a[k] for k in keys} == {k: b[k] for k in keys}


def test_determinism_and_path():
    for cfg in CELLS:
        r1, r2 = random.Random(f"p-{cfg}"), random.Random(f"p-{cfg}")
        for _ in range(30):
            ex, meta = G.example_v3(r1, cfg, with_meta=True)
            L = G.latent(r2, cfg)
            assert ex == G.render(L, r2.randrange(3))[0] and meta["role"] == L["role"] and meta["version"] == G.VERSION


def test_mutation_detected():
    (toks, y, rel, far), meta = G.render(G.latent(random.Random(0), "D3"), 0)
    bad = list(toks)
    s = next(s for s in range(G.N_SLOT) if s not in meta["centre_slots"])
    bad[G.LW * s + 2] = "w" if bad[G.LW * s + 2] != "w" else "r"
    try:
        check(bad, y, rel, far, meta, "D3")
    except AssertionError:
        return
    raise AssertionError("verb mutation not detected")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
