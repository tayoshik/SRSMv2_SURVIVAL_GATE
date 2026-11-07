#!/usr/bin/env python3
"""MT-SUBJ-v3-DIST-2L generator (GEN4/H85_TWO_LETTER_CARD.md). No torch.
Imports the gated mt_subj_v3d (and through it mt_subj_v3) unchanged; the only change: the 3 centre ids are a hub triple
H = ab, P1 = ad, P2 = cb (a, b, c, d distinct), and the queried centre is H, P1 or P2 with probability 1/3 each.
One query letter then no longer identifies the evidence row among the centres. Configs are D1..D5 (N = 30, CHAR)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import mt_subj_v3d as V3D
from mt_subj_v3d import (BANDS, BASE_CFG, FAR, FAR_MIN, IDS, LABELS, LET, LW, NEAR, NEAR_MAX, N_SLOT, NS, PAD_ROW, REPS,  # noqa: F401
                         STOI, T, VERBS, VOCAB, cfg_name, dist, ids, oracle, parse_cfg, query, render, row_ids, verb_multiset)

V3D_SHA = "2ecff5ab42ecc25c226c93fb54c7f47624cd7646320e03764dd7926fe522fe47"
assert hashlib.sha256(Path(V3D.__file__).read_bytes()).hexdigest() == V3D_SHA, "mt_subj_v3d.py changed"

VERSION = "MT-SUBJ-v3-DIST-2L"
ROLES = ("H", "P1", "P2")


def hub_triple(rng):
    h = rng.choice(IDS)
    c, d = rng.sample([l for l in LET if l not in h], 2)
    return [h, h[0] + d, c + h[1]]


def latent(rng, cfg):
    """Same draws in the same order as mt_subj_v3d.latent up to the centres; then the hub triple and the queried role."""
    n, _ = parse_cfg(BASE_CFG)
    far = rng.random() < 0.5
    band = BANDS[cfg] if far else NEAR
    cslots = rng.sample(band, 3)
    lab = list(LABELS)
    rng.shuffle(lab)
    rest = [i for i in range(N_SLOT) if i not in cslots]
    dslots = sorted(rng.sample(rest, n - 3))
    dverbs = verb_multiset(n)
    rng.shuffle(dverbs)
    tri = hub_triple(rng)
    role = rng.randrange(3)
    others = tri[:role] + tri[role + 1:]
    rng.shuffle(others)
    centres = [tri[role]] + others
    dis = rng.sample([i for i in IDS if i not in centres], n - 3)
    actors = rng.sample([i for i in IDS if i not in set(dis) | set(centres)], n)
    return {"cfg": BASE_CFG, "dcfg": cfg, "far": far, "cslots": cslots, "lab": lab, "dslots": dslots, "dverbs": dverbs,
            "centres": centres, "dis": dis, "actors": actors, "role": ROLES[role], "hub": tri[0]}


def example_v3(rng, cfg, with_meta=False):
    L = latent(rng, cfg)
    y = rng.randrange(3)
    ex, meta = render(L, y)
    meta = dict(meta, dcfg=cfg, version=VERSION, role=L["role"], hub=L["hub"])
    return (ex, meta) if with_meta else ex
