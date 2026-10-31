#!/usr/bin/env python3
"""MT-SUBJ-v3-LADDER generator (GEN4/MT_SUBJ_V3_LADDER_AMENDMENT.md, frozen in 425a117). No torch.

Items are TOKEN LISTS of length T = 183 (30 slots x 6 + 3-token query); geometry identical in every cell.
Factor A: N event rows (3 exchangeable centres in one band + N-3 distractors), other slots padding '-----;'.
Factor B: CHAR (2 letter tokens per ID, as v1/v2) or ATOM (one token '<ab>' per ID + filler '_').
Oracle unchanged: label = index in 'sck' of the verb of the unique event row whose target == the query subject."""
from __future__ import annotations

import random

VERSION = "MT-SUBJ-v3-LADDER"
LET = "abcdefghijklmnop"
IDS = [a + b for a in LET for b in LET if a != b]
VERBS, LABELS = "sckrpnw", "sck"
N_SLOT, LW = 30, 6
T = N_SLOT * LW + 3
NEAR_MAX, FAR_MIN = 36, 90
NS = (4, 6, 8, 12, 16, 23, 30)
REPS = ("C", "A")
VOCAB = sorted(set(LET + VERBS + ";?")) + ["-", "_"] + [f"<{i}>" for i in IDS]
STOI = {t: i for i, t in enumerate(VOCAB)}
PAD_ROW = ["-", "-", "-", "-", "-", ";"]


def cfg_name(n, rep):
    return f"L{n:02d}{rep}"


def parse_cfg(cfg):
    return int(cfg[1:3]), cfg[3]


def dist(i):
    return (T - 1) - LW * i


NEAR = [i for i in range(N_SLOT) if dist(i) <= NEAR_MAX]
FAR = [i for i in range(N_SLOT) if dist(i) >= FAR_MIN]


def verb_multiset(n):
    return list(("sckrpnw" * 4)[:n - 3])


def latent(rng, cfg):
    n, rep = parse_cfg(cfg)
    far = rng.random() < 0.5
    band = FAR if far else NEAR
    cslots = rng.sample(band, 3)                                   # centre j at cslots[j]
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
    return {"cfg": cfg, "far": far, "cslots": cslots, "lab": lab, "dslots": dslots, "dverbs": dverbs,
            "centres": centres, "dis": dis, "actors": actors}


def _id(i, rep):
    return [i[0], i[1]] if rep == "C" else [f"<{i}>", "_"]


def render(L, y):
    """Label by placement (as v2 G2): centre slot k always carries verb lab[k]; the queried subject x is placed in
    the centre slot whose verb is LABELS[y], the decoys in the other two (latent order). Verbs never depend on y."""
    n, rep = parse_cfg(L["cfg"])
    k0 = L["lab"].index(LABELS[y])
    order = [k0] + [k for k in range(3) if k != k0]                 # order[j] = centre slot index of centre j
    tgt_at = {L["cslots"][order[j]]: L["centres"][j] for j in range(3)}
    rows = [list(PAD_ROW) for _ in range(N_SLOT)]
    ev = sorted([(s, tgt_at[s], L["lab"][k]) for k, s in enumerate(L["cslots"])]
                + [(s, t, v) for s, t, v in zip(L["dslots"], L["dis"], L["dverbs"])])
    for k, (s, tgt, v) in enumerate(ev):
        rows[s] = _id(L["actors"][k], rep) + [v] + _id(tgt, rep) + [";"]
    x = L["centres"][0]
    toks = [t for r in rows for t in r] + (["?", x[0], x[1]] if rep == "C" else ["_", "?", f"<{x}>"])
    cs = [L["cslots"][order[j]] for j in range(3)]
    meta = {"cfg": L["cfg"], "centre_slots": cs, "version": VERSION}
    return (toks, y, cs[0], L["far"]), meta


def example_v3(rng, cfg, with_meta=False):
    L = latent(rng, cfg)
    y = rng.randrange(3)
    ex, meta = render(L, y)
    return (ex, meta) if with_meta else ex


def row_ids(toks, s):
    r = toks[LW * s:LW * s + LW]
    if r == PAD_ROW:
        return None
    if r[0].startswith("<"):
        return r[0][1:3], r[2], r[3][1:3]
    return r[0] + r[1], r[2], r[3] + r[4]


def query(toks):
    return toks[-1][1:3] if toks[-1].startswith("<") else toks[-2] + toks[-1]


def oracle(toks):
    x = query(toks)
    hits = [s for s in range(N_SLOT) if (r := row_ids(toks, s)) and r[2] == x]
    if len(hits) != 1:
        return None
    v = row_ids(toks, hits[0])[1]
    return LABELS.index(v) if v in LABELS else None


def ids(toks):
    return [STOI[t] for t in toks]
