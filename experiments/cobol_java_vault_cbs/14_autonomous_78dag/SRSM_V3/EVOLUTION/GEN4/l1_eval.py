#!/usr/bin/env python3
"""L1 development evaluation (GEN4/L1_DEV_CARD.md). Opened only after all development runs are valid. Forward only, natural condition.
Per run: far and near harness (l1_harness.evaluate). Per PC-SHIFT1 seed: development label PROMISING iff
far min_q C_m LB > 0 and disc_H_P1 > 0.60 and disc_H_P2 > 0.60 (descriptive; it selects for a confirmation card, not a success claim).
Usage (WSL venv): python l1_eval.py OUTDIR -> OUTDIR/L1_DEV_EVAL.json (refuses overwrite)"""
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
import l1_train as LT  # noqa: E402

RUNS = [("shiftq", 20), ("shiftqkv", 20), ("tg", 20), ("shiftqkv", 21), ("shiftq", 21)]
N_FAR, N_NEAR = 1000, 500
DISC_BAR = 0.60   # one-letter policies give 0.50 (random tie 0.503 in the stage-0 harness check)


def items():
    rng = random.Random("MTv3d2l-L1-dev-eval")
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, N_FAR) if ex[3] else (near, N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    return X.items(far), X.items(near)


def load(path, arm, seed):
    m, _ = LT.build(arm, seed)
    st = torch.load(path, map_location="cpu", weights_only=False)
    assert st["arm"] == arm and st["seed"] == seed
    m.load_state_dict(st["state"])
    return m.eval()


def promising(r):
    return r["min_q_C_m"]["lo"] > 0 and (r["disc_H_P1"] or 0) > DISC_BAR and (r["disc_H_P2"] or 0) > DISC_BAR


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    res_path = out / "L1_DEV_EVAL.json"
    if res_path.exists():
        raise SystemExit("STOP: exists")
    for arm, s in RUNS:
        assert (out / f"L1_{arm}_s{s}.pt").exists(), f"missing run {arm} s{s}"
    far, near = items()
    t0, res = time.time(), {"card": "GEN4/L1_DEV_CARD.md", "n_far": N_FAR, "n_near": N_NEAR, "runs": {}}
    for arm, s in RUNS:
        m = load(out / f"L1_{arm}_s{s}.pt", arm, s)
        r = {"far": LH.evaluate(LH.model_fn(m), far, f"far-{arm}{s}"), "near": LH.evaluate(LH.model_fn(m), near, f"near-{arm}{s}")}
        if arm != "tg":
            r["dev_label"] = "PROMISING" if promising(r["far"]) else "NOT_PROMISING"
        res["runs"][f"{arm}_s{s}"] = r
        print("RUN", arm, s, r.get("dev_label"), {k: round(v, 3) for k, v in r["far"]["min_q_C_m"].items()}, round(time.time() - t0), flush=True)
    labels = [r["dev_label"] for k, r in res["runs"].items() if not k.startswith("tg")]
    res["dev_outcome"] = "D1_PROMISING" if "PROMISING" in labels else "D0_NOT_PROMISING"
    res["seconds"] = round(time.time() - t0)
    res_path.write_text(json.dumps(res, indent=1) + "\n")
    print("OUTCOME", res["dev_outcome"], flush=True)


if __name__ == "__main__":
    main()
