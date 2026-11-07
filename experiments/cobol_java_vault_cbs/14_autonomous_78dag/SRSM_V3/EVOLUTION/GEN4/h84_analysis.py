#!/usr/bin/env python3
"""H84 partial-route audit (H84 card sections 1-3). Inference only on stored checkpoints; no training.
Usage (WSL venv): python h84_analysis.py          -> GEN4/RESULTS_H84/H84_ANALYSIS.json (refuses overwrite)
                  python h84_analysis.py --check  -> test labels() and the query ablation on DIAG items, write nothing"""
from __future__ import annotations

import json
import random
import sys

import numpy as np
import torch

import h74_analysis as A
from h68_analysis import infer, prop, with_query

G, GC = A.G, A.GC
CELL = "D3"
RUNS = [("subject_36k", "RESULTS_H82", 6), ("subject_24k", "RESULTS_H81", 6), ("learned", "RESULTS_H81", 7),
        ("learned", "RESULTS_H81", 9), ("learned", "RESULTS_H81", 10), ("non_learner", "RESULTS_H81", 8)]
OUT_DIR = A.HERE / "RESULTS_H84"
OUT = OUT_DIR / "H84_ANALYSIS.json"
LETTERS = sorted(set("".join(G.IDS)))


def diag_far():
    rng = random.Random(f"MTv3d-diag-{CELL}")
    diag = [G.example_v3(rng, CELL, with_meta=True) for _ in range(A.H.N_DIAG)]
    return [((t, y, slot), meta["centre_slots"]) for (t, y, slot, far), meta in diag if far]


def ablations(items):
    rng = random.Random("H84-qablate")
    out = {"KEEP_1": [], "KEEP_2": [], "NONE": []}
    for (t, _, _), cs in items:
        q = G.query(t)
        used = set("".join(G.row_ids(t, s)[2] for s in cs))
        free = [c for c in LETTERS if c not in used]
        r1, r2 = rng.choice(free), rng.choice(free)
        out["KEEP_1"].append(with_query(t, (q[0], r2)))
        out["KEEP_2"].append(with_query(t, (r1, q[1])))
        out["NONE"].append(with_query(t, (r1, r2)))
    return out


def by(groups, mask):
    return {str(g): prop(mask[groups == g]) for g in sorted(set(groups.tolist()))}


def measure(net, items, abl):
    toks = [x[0][0] for x in items]
    y = np.array([x[0][1] for x in items]); slot = np.array([x[0][2] for x in items])
    rank = np.array([sorted(cs).index(s) for (_, _, s), cs in items])
    with torch.no_grad():
        L, Ax = infer(net, toks)
        ok = L.argmax(1) == y
        hit = Ax.argmax(1) == slot
        res = {"full": prop(ok), "by_slot": {str(s): {"main": prop(ok[slot == s]), "a": prop(hit[slot == s])} for s in G.BANDS[CELL]},
               "by_rank": by(rank, ok), "by_label": by(y, ok)}
        res["ablation"] = {k: prop(infer(net, v)[0].argmax(1) == y) for k, v in abl.items()}
    return res


def rng_of(d):
    v = [x["p"] for x in d.values()]
    return max(v) - min(v)


def labels(r):
    full = r["full"]["p"]
    slots = {k: v["main"] for k, v in r["by_slot"].items()}
    k1, k2, none = (r["ablation"][k]["p"] for k in ("KEEP_1", "KEEP_2", "NONE"))
    out = []
    if rng_of(slots) >= 0.30 and max(v["p"] for v in slots.values()) >= 0.85:
        out.append("SLOT_SUBSET")
    if rng_of(r["by_rank"]) >= 0.30:
        out.append("RANK_BIAS")
    if (k1 >= full - 0.05 and k2 <= full - 0.15) or (k2 >= full - 0.05 and k1 <= full - 0.15):
        out.append("ONE_LETTER_MATCH")
    if none >= 0.45:
        out.append("QUERY_FREE_COMPONENT")
    return out or ["UNEXPLAINED_PARTIAL"]


def fake(full, slots, ranks, k1, k2, none):
    p = lambda x: {"p": x}  # noqa: E731
    return {"full": p(full), "by_slot": {str(i): {"main": p(v)} for i, v in enumerate(slots)}, "by_rank": {str(i): p(v) for i, v in enumerate(ranks)},
            "ablation": {"KEEP_1": p(k1), "KEEP_2": p(k2), "NONE": p(none)}}


def main():
    torch.set_num_threads(6)
    items = diag_far()
    abl = ablations(items)
    if "--check" in sys.argv:
        assert labels(fake(0.6, [0.9, 0.9, 0.5, 0.5, 0.5], [0.6] * 3, 0.4, 0.4, 0.33)) == ["SLOT_SUBSET"]
        assert labels(fake(0.6, [0.6] * 5, [0.9, 0.5, 0.5], 0.58, 0.40, 0.33)) == ["RANK_BIAS", "ONE_LETTER_MATCH"]
        assert labels(fake(0.6, [0.6] * 5, [0.6] * 3, 0.4, 0.4, 0.50)) == ["QUERY_FREE_COMPONENT"]
        assert labels(fake(0.6, [0.6] * 5, [0.6] * 3, 0.4, 0.4, 0.33)) == ["UNEXPLAINED_PARTIAL"]
        (t, _, _), cs = items[0]
        print("CHECK OK", len(items), "far items;", t[-2:], abl["KEEP_1"][0][-2:], abl["KEEP_2"][0][-2:], abl["NONE"][0][-2:],
              [G.row_ids(t, s)[2] for s in cs], flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    OUT_DIR.mkdir(exist_ok=True)
    res = {"card": "GEN4/H84_PARTIAL_ROUTE_CARD.md", "n_far_items": len(items), "runs": {}}
    for role, d, s in RUNS:
        A.RES = A.HERE / d
        sha = json.loads((A.RES / "PT_SHA256.json").read_text())[f"{d}/H68_{CELL}_s{s}.pt"]
        assert GC.file_sha256(A.RES / f"H68_{CELL}_s{s}.pt") == sha, (d, s)
        r = measure(A.load(CELL, s), items, abl)
        res["runs"][f"{role}_{d}_s{s}"] = {"role": role} | r
        print(role, d, s, r["full"]["p"], {k: v["p"] for k, v in r["ablation"].items()}, flush=True)
    res["labels_subject_36k"] = labels(res["runs"]["subject_36k_RESULTS_H82_s6"])
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("LABELS", res["labels_subject_36k"], flush=True)


if __name__ == "__main__":
    main()
