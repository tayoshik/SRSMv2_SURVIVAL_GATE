#!/usr/bin/env python3
"""MT-SUBJ-v2-CLEAN generator (GEN4/MT_SUBJ_V2_GENERATOR_AMENDMENT.md, frozen in 1b7aab7). No torch.

Oracle, format, alphabet and distance bands are those of MT-SUBJ-v1 (GEN3/mt_subj.py, frozen, never modified).
Only label-irrelevant nuisance statistics change (rules G1-G8):
  G1 fixed verb multiset s,c,k x6 + r,p,n,w x3, each band holds s, c and k;  G2 label by placement, verbs never depend on y;
  G3 three exchangeable centres in one shared band;  G4 centre letters disjoint;  G5 distinct distractor targets
  (hard: 9 near-misses per centre);  G6 fill in row order;  G7 distinct actors disjoint from targets;  G8 v1 output tuple.
example_v2(rng, cfg) == render(latent(rng, cfg), y) with y drawn after the latent."""
from __future__ import annotations

import random

VERSION = "MT-SUBJ-v2-CLEAN"
LET = "abcdefghijklmnop"
IDS = [a + b for a in LET for b in LET if a != b]
VERBS, LABELS = "sckrpnw", "sck"
N_EV, LW = 30, 6
T = N_EV * LW + 3
NEAR_MAX = 36
FAR_BANDS = {"Aplus": (90, None), "Aminus": (42, 84)}
CONFIGS = {"Aplus_h50": ("Aplus", 0.5), "Aplus_h00": ("Aplus", 0.0),
           "Aminus_h50": ("Aminus", 0.5), "Aminus_h00": ("Aminus", 0.0)}
MULTISET = "sck" * 6 + "rpnw" * 3


def dist(i):
    return (T - 1) - LW * i


def band_rows(cfg):
    lo, hi = FAR_BANDS[CONFIGS[cfg][0]]
    far = [i for i in range(N_EV) if dist(i) >= lo and (hi is None or dist(i) <= hi)]
    near = [i for i in range(N_EV) if dist(i) <= NEAR_MAX]
    return near, far


def near_miss(c):
    return [i for i in IDS if (i[0] == c[0]) != (i[1] == c[1])]


def latent(rng, cfg):
    p_hard = CONFIGS[cfg][1]
    near, far_rows = band_rows(cfg)
    while True:                                                          # G1
        V = list(MULTISET)
        rng.shuffle(V)
        if all(set(LABELS) <= {V[i] for i in rows} for rows in (near, far_rows)):
            break
    lab = list(LABELS)                                                   # G2: centre j has verb lab_perm[j]
    rng.shuffle(lab)
    far = rng.random() < 0.5                                             # G3: one shared band
    u = [rng.random() for _ in range(3)]
    x = rng.choice(IDS)                                                  # G4
    centres = [x]
    while len(centres) < 3:
        c = rng.choice(IDS)
        if not set(c) & set("".join(centres)):
            centres.append(c)
    hard = rng.random() < p_hard                                         # G5
    if hard:
        dis = []
        for j, c in enumerate(centres):
            pool = [i for i in near_miss(c) if not any(i[0] == o[0] or i[1] == o[1]
                                                       for k, o in enumerate(centres) if k != j)]
            dis += rng.sample(pool, 9)
        rng.shuffle(dis)
    else:
        dis = rng.sample([i for i in IDS if i not in centres], 27)
    actors = rng.sample([i for i in IDS if i not in set(dis) | set(centres)], N_EV)   # G7
    return {"cfg": cfg, "V": V, "lab": lab, "far": far, "u": u, "centres": centres, "hard": hard,
            "dis": dis, "actors": actors}


def render(L, y):
    """Place the centres for label y (centre 0 = queried, verb LABELS[y]); verbs, IDs and actors are fixed by L."""
    near, far_rows = band_rows(L["cfg"])
    rows = far_rows if L["far"] else near
    verbs = list(L["lab"])
    j0 = verbs.index(LABELS[y])
    verbs[0], verbs[j0] = verbs[j0], verbs[0]                            # centre 0 gets the label verb
    pos = []
    for j in range(3):
        cand = [i for i in rows if L["V"][i] == verbs[j]]
        pos.append(cand[int(L["u"][j] * len(cand))])
    tgt, it = [None] * N_EV, iter(L["dis"])
    for j in range(3):
        tgt[pos[j]] = L["centres"][j]
    for i in range(N_EV):                                                # G6
        if tgt[i] is None:
            tgt[i] = next(it)
    text = "".join(L["actors"][i] + L["V"][i] + tgt[i] + ";" for i in range(N_EV)) + "?" + L["centres"][0]
    meta = {"hard": L["hard"], "centre_rows": pos, "cfg": L["cfg"], "version": VERSION}
    return (text, y, pos[0], L["far"]), meta


def example_v2(rng, cfg="Aplus_h50", with_meta=False):
    L = latent(rng, cfg)
    y = rng.randrange(3)
    ex, meta = render(L, y)
    return (ex, meta) if with_meta else ex


def oracle(text):
    x = text[-2:]
    rows = [r for r in range(N_EV) if text[6 * r + 3:6 * r + 5] == x]
    return LABELS.index(text[6 * rows[0] + 2]) if len(rows) == 1 and text[6 * rows[0] + 2] in LABELS else None
