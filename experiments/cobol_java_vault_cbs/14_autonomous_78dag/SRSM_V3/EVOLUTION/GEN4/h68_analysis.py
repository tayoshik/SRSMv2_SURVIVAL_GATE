#!/usr/bin/env python3
"""H68 per-cell classification, secondary localization and outcome (H68 card sections 5-6). Inference only.
Usage (WSL venv): python h68_analysis.py -> GEN4/RESULTS_H68/H68_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d as G  # noqa: E402
import gate_core as GC  # noqa: E402
from h69_analysis import infer, prop, topk_hit, with_query  # noqa: E402

RES = HERE / "RESULTS_H68"
OUT = RES / "H68_ANALYSIS.json"
N_DIAG = 20000


def loc_class(a, b, s):
    d = a["p"] - b["p"]
    if d >= 0.15 and s >= 0.60 and a["ci95"][0] > b["ci95"][1]:
        return "LOCALIZED"
    if d < 0.03 and s < 0.40:
        return "UNLOCALIZED"
    return "PARTIAL"


def load(cell):
    ck = torch.load(RES / f"H68_{cell}_s1.pt", map_location="cpu")
    assert ck["cell"] == cell
    M1.VOCAB = G.VOCAB
    m = M1.Net("TG")
    m.load_state_dict(ck["state"])
    head = torch.nn.Linear(64, G.N_SLOT)
    head.load_state_dict(ck["aux_head"])
    m.eval(); head.eval()
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    return m, head, cap


def analyse(cell):
    net = load(cell)
    tr = json.loads((RES / f"H68_{cell}_s1.json").read_text())
    rng = random.Random(f"MTv3d-diag-{cell}")
    diag = [G.example_v3(rng, cell, with_meta=True) for _ in range(N_DIAG)]
    toks = [e[0][0] for e in diag]
    y = np.array([e[0][1] for e in diag]); slot = np.array([e[0][2] for e in diag]); far = np.array([e[0][3] for e in diag])
    L, A = infer(net, toks)
    idx = np.flatnonzero(far)
    order = [int(i) for i in idx]
    random.Random("H68-qshuf").shuffle(order)
    donor = {order[i]: order[(i + 1) % len(order)] for i in range(len(order))}
    _, Aq = infer(net, [with_query(toks[i], G.query(toks[donor[i]])) for i in idx])
    b = prop(Aq.argmax(1) == slot[idx])
    sw, ss, sy = [], [], []
    for i in idx:
        for s in diag[i][1]["centre_slots"]:
            t = with_query(toks[i], G.row_ids(toks[i], s)[2])
            sw.append(t); ss.append(s); sy.append(G.oracle(t))
    Ls, As = infer(net, sw)
    ss, sy = np.array(ss), np.array(sy)
    s = prop(As.argmax(1) == ss)
    a = prop(A[idx].argmax(1) == slot[idx])
    band = G.BANDS[cell]
    bv = float(np.mean([1 / sum(G.row_ids(toks[i], t)[1] in G.LABELS for t in band) for i in idx]))
    f = tr["final"]
    return {"band": band, "distance": [G.dist(band[-1]), G.dist(band[0])], "primary": {
                "target_band_auc": f["far_auc"], "ci95": tr["final_target_band_auc_ci95"], "near_auc": f["near_auc"], "dev_loss": f["dev_loss"],
                "share": f["far_max_pred_share"], "max_over_checkpoints": tr["max_far_auc_over_checkpoints"], "class": tr["class"], "seconds": tr["seconds"]},
            "secondary": {"n_target": len(idx), "a": a, "b": b, "delta": a["p"] - b["p"], "s": s, "chance_1_over_30": 1 / 30, "band_only": 1 / len(band),
                          "band_plus_verb": bv, "top3": prop(topk_hit(A[idx], slot[idx], 3)), "top5": prop(topk_hit(A[idx], slot[idx], 5)),
                          "near_top1": prop((A.argmax(1) == slot)[~far]), "m": GC.macro_auc(L[far], y[far]), "near_auc_diag": GC.macro_auc(L[~far], y[~far]),
                          "main_acc_vs_variant_oracle": float((Ls.argmax(1) == sy).mean()),
                          "class": loc_class(a, b, s["p"])}}


def first_fail(seq, ok):
    return next((c for c, v in seq if v != ok), None)


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    torch.set_num_threads(6)
    cells = {c: analyse(c) for c in G.BANDS}
    loc = [(c, v["secondary"]["class"]) for c, v in cells.items()]
    prim = [(c, v["primary"]["class"]) for c, v in cells.items()]
    fl = first_fail(loc, "LOCALIZED")
    idx = [i for i, (_, k) in enumerate(loc) if k == "LOCALIZED"]
    bad = [i for i, (_, k) in enumerate(loc) if k != "LOCALIZED"]
    if not bad:
        outcome = "NO_TRANSITION_ALL_LOCALIZED"
    elif bad[0] == 0 and not idx:
        outcome = "TRANSITION_BELOW_D1"
    elif idx and min(bad) < max(idx):
        outcome = "NON_MONOTONE"
    else:
        outcome = "DISTANCE_TRANSITION_FOUND" if idx else "TRANSITION_BELOW_D1"
    res = {"card": "GEN4/H68_DISTANCE_LADDER_CARD.md", "cells": cells, "localization_first_failure": fl,
           "performance_first_non_learnable": first_fail(prim, "LEARNABLE"), "outcome": outcome,
           "far_learnable_stop": [c for c in ("D3", "D4", "D5") if cells[c]["primary"]["class"] == "LEARNABLE"],
           "intermediate_learnable": [c for c in ("D1", "D2") if cells[c]["primary"]["class"] == "LEARNABLE"]}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(outcome, loc, prim, flush=True)


if __name__ == "__main__":
    main()
