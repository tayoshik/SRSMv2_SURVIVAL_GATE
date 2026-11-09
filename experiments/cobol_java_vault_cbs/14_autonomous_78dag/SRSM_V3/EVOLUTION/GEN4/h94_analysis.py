#!/usr/bin/env python3
"""H94 analysis (GEN4/H94_GATE_INIT_CARD.md). Forward only. Per seed, H94 (far_gate init 0) vs H88 (init -4) on the same fresh items:
far pair rate (valid counterfactual, H90 definition), role-balanced accuracies, far-zero margin, selection / far weight (H91), gate trajectory.
Usage (WSL venv): python h94_analysis.py [--check] -> GEN4/RESULTS_H94/H94_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mt_subj_v3d2l as G2  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h91_forward_diag as D  # noqa: E402

RES, RES88 = HERE / "RESULTS_H94", HERE / "RESULTS_H88"
OUT = RES / "H94_ANALYSIS.json"
CELL, SEEDS, N_FAR, N_NEAR, N_BOOT = "D3", [6, 7, 8, 9], 1000, 500, 2000
DELTA, NEAR_NI = 0.05, 0.05


def contexts():
    rng = random.Random(f"MTv3d2l-H94-{CELL}")
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        ex, meta = G2.example_v3(rng, CELL, with_meta=True)
        bucket, cap = (far, N_FAR) if ex[3] else (near, N_NEAR)
        if len(bucket) < cap:
            bucket.append((ex, meta))
    return far, near


def items_of(data):
    out = []
    for (toks, y, _, _), meta in data:
        h = meta["hub"]
        cen = [toks[s * 6 + 3] + toks[s * 6 + 4] for s in meta["centre_slots"]]
        tri = {"H": h, "P1": next(c for c in cen if c != h and c[0] == h[0]), "P2": next(c for c in cen if c != h and c[1] == h[1])}
        out.append({"toks": toks, "tri": tri, "lab": {r: P.label_of(toks, q) for r, q in tri.items()}})
    return out


def per_context(model, items):
    pr = P.predict(model, items)
    ok = {r: [int(pr[r][i] == it["lab"][r]) for i, it in enumerate(items)] for r in pr}
    pair = [(ok["H"][i] * ok["P2"][i] + ok["H"][i] * ok["P1"][i]) / 2 for i in range(len(items))]
    rb = [(ok["H"][i] + ok["P1"][i] + ok["P2"][i]) / 3 for i in range(len(items))]
    return pair, rb, ok


def paired(a, b, tag):
    """Mean of a - b over contexts with a context-level bootstrap 95% interval."""
    d = [x - y for x, y in zip(a, b)]
    n, rng = len(d), random.Random(f"H94-boot-{tag}")
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(N_BOOT))
    return {"diff": sum(d) / n, "lo": ms[int(0.025 * N_BOOT)], "hi": ms[int(0.975 * N_BOOT) - 1]}


def margin(model, items, gate_logit=None):
    saved = [float(b.attn.far_gate) for b in model.blocks]
    if gate_logit is not None:
        for b in model.blocks:
            b.attn.far_gate.data.fill_(gate_logit)
    labs = torch.tensor([it["lab"]["H"] for it in items] + [it["lab"]["P1"] for it in items] + [it["lab"]["P2"] for it in items])
    ids = torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][r])) for r in ("H", "P1", "P2") for it in items])
    with torch.no_grad():
        L = torch.cat([model(ids[i:i + 100]) for i in range(0, len(ids), 100)])
    for b, g in zip(model.blocks, saved):
        b.attn.far_gate.data.fill_(g)
    corr = L.gather(1, labs[:, None]).squeeze(1)
    other = L.masked_fill(torch.nn.functional.one_hot(labs, 3).bool(), float("-inf")).max(-1).values
    return float((corr - other).mean())


def seed_result(s, far, near, far_raw):
    m94, m88 = P.load("SF2", RES, s), P.load("SF2", RES88, s)
    p94, rb94, _ = per_context(m94, far)
    p88, rb88, _ = per_context(m88, far)
    _, nrb94, _ = per_context(m94, near)
    _, nrb88, _ = per_context(m88, near)
    prim = paired(p94, p88, f"pair{s}")
    tost = prim["lo"] > -DELTA and prim["hi"] < DELTA
    near_d = paired(nrb94, nrb88, f"near{s}")
    m_init, init_hash = D.build("SF2", s)          # seed-rebuilt init with far_gate -4 (selection does not depend on the gate)
    log = json.loads((RES / f"H68_{CELL}_s{s}.json").read_text())
    log88 = json.loads((RES88 / f"H68_{CELL}_s{s}.json").read_text())
    sel94 = D.chunked(D.sf2_measures, m94, far_raw)
    sel_init = D.chunked(D.sf2_measures, m_init, far_raw)
    return {"seed": s,
            "primary_far_pair": {"h94": sum(p94) / len(p94), "h88": sum(p88) / len(p88), **prim, "success": prim["lo"] > DELTA, "tost_equivalent": tost},
            "far_role_bal": {"h94": sum(rb94) / len(rb94), "h88": sum(rb88) / len(rb88), **paired(rb94, rb88, f"rb{s}")},
            "near_role_bal": {"h94": sum(nrb94) / len(nrb94), "h88": sum(nrb88) / len(nrb88), **near_d, "non_inferior": near_d["lo"] > -NEAR_NI},
            "far_margin": {"h94": margin(m94, far), "h94_far_zero": margin(m94, far, -30.0), "h88": margin(m88, far), "h88_far_zero": margin(m88, far, -30.0)},
            "selection_h94": sel94, "selection_init": sel_init, "init_hash": init_hash,
            "gate_final": [float(b.attn.far_gate) for b in m94.blocks],
            "gate_trajectory": [(c["step"], c.get("far_gate")) for c in log["curve"]],
            "far_auc_final": log["final"]["far_auc"], "class_final": log["class"], "class_h88": log88["class"],
            "far_auc_curve": [(c["step"], c["far_auc"]) for c in log["curve"]], "near_acc_final": log["final"]["near_acc"],
            "seconds_train": log["seconds"], "max_rss_mb": log["max_rss_mb"]}


def main():
    torch.set_num_threads(2)
    far_raw, near_raw = contexts()
    far, near = items_of(far_raw), items_of(near_raw)
    if "--check" in sys.argv:
        m = P.load("SF2", RES88, 6)
        a, b, _ = per_context(m, far[:100])
        print("CHECK OK", len(far), len(near), sum(a) / 100, sum(b) / 100, paired(a, a, "x"), margin(m, far[:50]), margin(m, far[:50], -30.0), flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [s for s in SEEDS if not (RES / f"H68_{CELL}_s{s}.json").exists()]
    t0, runs = time.time(), []
    for s in SEEDS:
        if s in missing:
            runs.append({"seed": s, "missing": True, "primary_far_pair": {"success": False}})
            continue
        r = seed_result(s, far, near, far_raw[:500])
        runs.append(r)
        print(s, {k: round(v, 3) for k, v in r["primary_far_pair"].items() if isinstance(v, float)}, "near", round(r["near_role_bal"]["diff"], 3),
              "gate", [round(g, 2) for g in r["gate_final"]], round(time.time() - t0), flush=True)
    k = sum(r["primary_far_pair"]["success"] for r in runs)
    label = "FAR_PAIR_IMPROVED" if k >= 3 else "IMPROVEMENT_NOT_DETECTED"
    res = {"card": "GEN4/H94_GATE_INIT_CARD.md", "cell": CELL, "n_far": len(far), "n_near": len(near), "delta": DELTA, "runs": runs,
           "k_success": k, "label": label, "missing_seeds": missing,
           "env": {"python": sys.version.split()[0], "torch": torch.__version__}, "seconds": round(time.time() - t0)}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(label, k, missing, flush=True)


if __name__ == "__main__":
    main()
