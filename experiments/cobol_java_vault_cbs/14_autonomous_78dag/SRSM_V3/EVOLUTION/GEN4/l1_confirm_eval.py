#!/usr/bin/env python3
"""L1 confirmation evaluation (GEN4/L1_CONFIRM_CARD.md). Opened only after all 6 runs are valid. Forward only, natural condition.
Per shiftqkv seed TWO_LETTER_FAR iff (P1) far min_q C_m LB >= 0.80, (P2) far triple over all 6 permutations >= 0.80,
(P3) far disc_H_P1 >= 0.90 and disc_H_P2 >= 0.90, (N) near min_q C_m LB >= 0.50.
Overall C1 (>= 3 / 4), C2 (1-2 / 4), C3 (0 / 4); flag TG_BASELINE_DIFFERS if any TG seed meets (P1).
Usage (WSL venv): python l1_confirm_eval.py OUTDIR -> OUTDIR/L1_CONFIRM_EVAL.json (refuses overwrite)"""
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
import l1_eval as LE  # noqa: E402

CAND, CONTROL = [30, 31, 32, 33], [30, 31]
N_FAR, N_NEAR = 1000, 500
P1, P2, P3, NEAR = 0.80, 0.80, 0.90, 0.50


def items():
    rng = random.Random("MTv3d2l-L1-confirm-eval")
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, N_FAR) if ex[3] else (near, N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    return X.items(far), X.items(near)


def checks(r):
    f, n = r["far"], r["near"]
    c = {"P1": f["min_q_C_m"]["lo"] >= P1, "P2": f["triple_perm_all6"] >= P2,
         "P3": (f["disc_H_P1"] or 0) >= P3 and (f["disc_H_P2"] or 0) >= P3, "N": n["min_q_C_m"]["lo"] >= NEAR}
    c["TWO_LETTER_FAR"] = all(c.values())
    return c


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    res_path = out / "L1_CONFIRM_EVAL.json"
    if res_path.exists():
        raise SystemExit("STOP: exists")
    runs = [("shiftqkv", s) for s in CAND] + [("tg", s) for s in CONTROL]
    for arm, s in runs:
        assert (out / f"L1_{arm}_s{s}.pt").exists(), f"missing run {arm} s{s}"
    far, near = items()
    t0, res = time.time(), {"card": "GEN4/L1_CONFIRM_CARD.md", "n_far": N_FAR, "n_near": N_NEAR, "runs": {}}
    for arm, s in runs:
        m = LE.load(out / f"L1_{arm}_s{s}.pt", arm, s)
        r = {"far": LH.evaluate(LH.model_fn(m), far, f"cf-far-{arm}{s}"), "near": LH.evaluate(LH.model_fn(m), near, f"cf-near-{arm}{s}")}
        r["checks"] = checks(r)
        res["runs"][f"{arm}_s{s}"] = r
        print("RUN", arm, s, r["checks"], {k: round(v, 3) for k, v in r["far"]["min_q_C_m"].items()}, round(time.time() - t0), flush=True)
    k = sum(res["runs"][f"shiftqkv_s{s}"]["checks"]["TWO_LETTER_FAR"] for s in CAND)
    res["k_two_letter_far"] = k
    res["outcome"] = "C1" if k >= 3 else ("C2" if k >= 1 else "C3")
    res["flag_TG_BASELINE_DIFFERS"] = any(res["runs"][f"tg_s{s}"]["checks"]["P1"] for s in CONTROL)
    res["seconds"] = round(time.time() - t0)
    res_path.write_text(json.dumps(res, indent=1) + "\n")
    print("OUTCOME", res["outcome"], k, res["flag_TG_BASELINE_DIFFERS"], flush=True)


if __name__ == "__main__":
    main()
