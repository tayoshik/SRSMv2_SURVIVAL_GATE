#!/usr/bin/env python3
"""H68 distance ladder (GEN4/H68_DISTANCE_LADDER_CARD.md). T_GLOBAL, H60 ON (lambda 1.0), H64 BASE, 131,072 items, 12,000 updates.
Only the target band differs between cells; `far` in the metrics means the target band.
Usage (WSL venv): python ld_h68.py CELL SEED -> GEN4/RESULTS_H68/H68_<CELL>_s<SEED>.json (+ .pt, dev logits); refuses to overwrite."""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d as G  # noqa: E402
import gate_core as GC  # noqa: E402
from ld_ladder import batch, dev_eval, classify, N_TRAIN, STEPS, N_DEV, N_TEST, EVAL_EVERY, BOOT_SEED  # noqa: E402
from ld_h6064 import M1_SHA, LAMBDA, OPT  # noqa: E402

RES = HERE / "RESULTS_H68"
GATE = HERE / "MT_SUBJ_V3D_GATE_RESULTS.json"


def make(split, cell, n):
    rng = random.Random(f"MTv3d-{split}-{cell}")
    return [G.example_v3(rng, cell) for _ in range(n)]


def main():
    cell, seed = sys.argv[1], int(sys.argv[2])
    assert cell in G.BANDS
    assert GC.file_sha256(HERE.parent / "GEN3" / "mt_subj.py") == M1_SHA, "frozen mt_subj.py changed"
    gate = json.loads(GATE.read_text())
    assert gate["verdict"] in ("ALL_PASS", "SOME_BLOCKED") and gate["configs"][cell]["PASS"], "cell not gate-PASS"
    assert gate["hashes"]["mt_subj_v3d.py"] == GC.file_sha256(HERE / "mt_subj_v3d.py"), "generator changed since gate"
    RES.mkdir(exist_ok=True)
    tag = f"H68_{cell}_s{seed}"
    out = RES / f"{tag}.json"
    if out.exists():
        raise SystemExit("STOP: exists")
    o = OPT["BASE"]
    torch.set_num_threads(2)
    train, dev = make("train", cell, N_TRAIN), make("dev", cell, N_DEV)
    test_fp = GC.fingerprint([(" ".join(t), y) for t, y, *_ in make("test", cell, N_TEST)])   # not evaluated
    M1.VOCAB = G.VOCAB
    torch.manual_seed(seed)
    model = M1.Net("TG")
    cap = {}
    model.nf.register_forward_hook(lambda m, i, out_: cap.__setitem__("z", out_[:, -1]))
    head = torch.nn.Linear(64, G.N_SLOT)
    params = list(model.parameters()) + list(head.parameters())
    opt = torch.optim.AdamW(params, lr=o["lr"], weight_decay=0.0, betas=o["betas"])
    order = random.Random(f"MTv3d-order-{cell}-{seed}")
    curve, t0 = [], time.time()
    for step in range(1, STEPS + 1):
        ex = order.sample(train, o["bs"])
        ids, y = batch(ex)
        main_loss = F.cross_entropy(model(ids), y)
        aux_loss = F.cross_entropy(head(cap["z"]), torch.tensor([e[2] for e in ex]))
        loss = main_loss + LAMBDA * aux_loss
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            raise SystemExit("STOP: RSS limit")
        if step % EVAL_EVERY == 0:
            v, L = dev_eval(model, dev)
            curve.append({"step": step, "train_main_loss": float(main_loss.detach()), "train_aux_loss": float(aux_loss.detach())}
                         | v | {"s": round(time.time() - t0)})
            print(json.dumps(curve[-1]), flush=True)
    y = np.array([e[1] for e in dev]); far = np.array([e[3] for e in dev])
    idx = np.flatnonzero(far)
    rng = np.random.default_rng(BOOT_SEED)
    bs = [GC.macro_auc(L[s], y[s]) for s in (idx[rng.integers(0, len(idx), len(idx))] for _ in range(2000))]
    ci = [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]
    fin = curve[-1]
    torch.save({"cell": cell, "seed": seed, "state": model.state_dict(), "aux_head": head.state_dict()}, out.with_suffix(".pt"))
    (RES / f"{tag}_dev_logits.json").write_text(json.dumps({"logits": L.tolist(), "y": y.tolist(), "far": far.tolist()}) + "\n")
    res = {"cell": cell, "seed": seed, "generator": G.VERSION, "band": G.BANDS[cell], "n_train": N_TRAIN, "steps": STEPS, "h60": "ON", "h64": "BASE",
           "final": fin, "final_target_band_auc_ci95": ci, "class": classify(fin["far_auc"], ci[0], fin["far_max_pred_share"]),
           "max_far_auc_over_checkpoints": max(c["far_auc"] for c in curve), "curve": curve,
           "test_split_fingerprint_not_evaluated": test_fp, "seconds": round(time.time() - t0), "max_rss_mb": round(M1.rss_mb())}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("FINAL", res["class"], ci, flush=True)


if __name__ == "__main__":
    main()
