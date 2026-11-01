#!/usr/bin/env python3
"""MT-SUBJ-v3-DIST generator (GEN4/H68_DISTANCE_LADDER_CARD.md). No torch.
Imports the gated mt_subj_v3 unchanged; the only change: the non-near half of items draws its centres from the cell's
target band (D1..D5) instead of FAR. The item flag `far` means "target band". Configs are D1..D5 (N = 30, CHAR)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import mt_subj_v3 as V3
from mt_subj_v3 import (FAR, FAR_MIN, IDS, LABELS, LET, LW, NEAR, NEAR_MAX, N_SLOT, PAD_ROW, REPS, STOI, T, VERBS,  # noqa: F401
                        VOCAB, cfg_name, dist, ids, oracle, parse_cfg, query, render, row_ids, verb_multiset)

V3_SHA = "667ff1724ada691ded38d7f6bfb56e2f8400254a32e708e51522d1ae67508ba2"
assert hashlib.sha256(Path(V3.__file__).read_bytes()).hexdigest() == V3_SHA, "mt_subj_v3.py changed"

VERSION = "MT-SUBJ-v3-DIST"
BANDS = {"D1": list(range(20, 25)), "D2": list(range(15, 20)), "D3": list(range(10, 15)),
         "D4": list(range(5, 10)), "D5": list(range(0, 5))}
BASE_CFG = "L30C"
NS = (30,)


def latent(rng, cfg):
    """Same draws in the same order as mt_subj_v3.latent; only the non-near band differs."""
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
    x = rng.choice(IDS)
    centres = [x]
    while len(centres) < 3:
        c = rng.choice(IDS)
        if not set(c) & set("".join(centres)):
            centres.append(c)
    dis = rng.sample([i for i in IDS if i not in centres], n - 3)
    actors = rng.sample([i for i in IDS if i not in set(dis) | set(centres)], n)
    return {"cfg": BASE_CFG, "dcfg": cfg, "far": far, "cslots": cslots, "lab": lab, "dslots": dslots, "dverbs": dverbs,
            "centres": centres, "dis": dis, "actors": actors}


def example_v3(rng, cfg, with_meta=False):
    L = latent(rng, cfg)
    y = rng.randrange(3)
    ex, meta = render(L, y)
    meta = dict(meta, dcfg=cfg, version=VERSION)
    return (ex, meta) if with_meta else ex
