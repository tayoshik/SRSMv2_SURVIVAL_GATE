#!/usr/bin/env python3
"""SF2 port development evaluation (GEN4/SF2_PORT_CARD.md section 3-4). Opened only after all 6 runs are valid AND the SF2
diagnosis card is frozen (marker RESULTS_SF2P/DIAG_FROZEN). New items: RNG 'MTv3d2l-SF2P-dev-eval' (1,000 far, 500 near).
Per run: L1 addendum-A statistics (l1_confirm_eval_a.one) and FAR_PASS (far min_q LB >= 0.80, triple LB >= 0.80, both disc LB >= 0.90);
near reported, NEAR_COLLAPSE if near min_q LB < 0.50. Per condition: k / 2. Development label by the card's table; selection rule.
Usage (WSL venv): python sf2p_eval.py OUTDIR -> OUTDIR/SF2P_DEV_EVAL.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402
import sf2p_train as ST  # noqa: E402

SEEDS = [40, 41]
CONDS = ["B", "a", "b"]


def items():
    rng = random.Random("MTv3d2l-SF2P-dev-eval")
    far, near = [], []
    while len(far) < 1000 or len(near) < 500:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, 1000) if ex[3] else (near, 500)
        if len(b) < cap:
            b.append((ex, meta))
    return X.items(far), X.items(near)


def label(k):
    """k: {cond: passes of 2}. Card section 4 table."""
    p = {c: k[c] == 2 for c in CONDS}
    if p["B"]:
        return "B_PASSES", None
    if p["a"] and p["b"]:
        return "BOTH_PASS", "a"
    if p["a"]:
        return "A_ONLY", "a"
    if p["b"]:
        return "B_SHIFT_ONLY", "b"
    seed_dep = [c for c in ("a", "b") if k[c] == 1]
    if seed_dep:
        return "SEED_DEPENDENT", ("a" if "a" in seed_dep else "b")
    return "NONE", None


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    if not (out / "DIAG_FROZEN").exists():
        raise SystemExit("STOP: SF2 diagnosis card not frozen (marker missing)")
    p = out / "SF2P_DEV_EVAL.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    far, near = items()
    res, t0 = {"card": "GEN4/SF2_PORT_CARD.md", "runs": {}}, time.time()
    for c in CONDS:
        for s in SEEDS:
            m = ST.load(out / f"SF2P_{ST.NAME[c]}_s{s}.pt", c, s)
            fn = LH.model_fn(m)
            r = {"far": CA.one(fn, far, f"sf2p-far-{c}{s}"), "near": CA.one(fn, near, f"sf2p-near-{c}{s}")}
            r["checks"] = CA.far_checks(r["far"])
            r["NEAR_COLLAPSE"] = r["near"]["min_q_C_m"]["lo"] < CA.NEAR_COLLAPSE
            r["gate_sigmoid"] = [float(torch.sigmoid(b.attn.far_gate)) for b in m.blocks]
            res["runs"][f"{c}_s{s}"] = r
            print("RUN", c, s, r["checks"], round(r["far"]["min_q_C_m"]["point"], 3), round(time.time() - t0), flush=True)
    k = {c: sum(res["runs"][f"{c}_s{s}"]["checks"]["FAR_PASS"] for s in SEEDS) for c in CONDS}
    res["k"] = k
    res["dev_label"], res["selected"] = label(k)
    res["flag_B_partial"] = k["B"] == 1
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("DEV", res["dev_label"], res["selected"], k, flush=True)


if __name__ == "__main__":
    main()
