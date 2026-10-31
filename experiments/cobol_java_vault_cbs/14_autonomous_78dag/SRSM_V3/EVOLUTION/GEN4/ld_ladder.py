#!/usr/bin/env python3
"""H61 x H63 positive-control ladder (GEN4/MT_SUBJ_V3_LADDER_AMENDMENT.md, frozen in 425a117; gate must PASS first).
T_GLOBAL as GEN3/mt_subj.py Net("TG") (frozen file; only the embedding table size follows the shared v3 vocabulary,
identical for every cell). Recipe fixed: AdamW 3e-4 (0.9, 0.95), wd 0, batch 16, clip 1.0, 131,072 items, 12,000 steps.
Usage (WSL venv): python ld_ladder.py CELL SEED   (CELL like L04C, L30A, or a gated midpoint L06C / L12A / L23C)
Writes GEN4/RESULTS_LADDER/LADDER_TG_<CELL>_s<SEED>.json (+ .pt, dev logits); refuses to overwrite."""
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
import mt_subj_v3 as G  # noqa: E402
import gate_core as GC  # noqa: E402

RES = HERE / "RESULTS_LADDER"
GATE = HERE / "MT_SUBJ_V3_GATE_RESULTS.json"
N_TRAIN, STEPS, N_DEV, N_TEST, BS, LR, EVAL_EVERY, BOOT_SEED = 131072, 12000, 2000, 2000, 16, 3e-4, 500, 20263601


def batch(exs):
    return (torch.tensor([G.ids(t) for t, *_ in exs]), torch.tensor([e[1] for e in exs]))


def make(split, cell, n):
    rng = random.Random(f"MTv3-{split}-{cell}")
    return [G.example_v3(rng, cell) for _ in range(n)]


@torch.no_grad()
def dev_eval(model, data):
    model.eval()
    L = torch.cat([model(batch(data[i:i + 100])[0]) for i in range(0, len(data), 100)]).numpy()
    model.train()
    y = np.array([e[1] for e in data]); far = np.array([e[3] for e in data])
    pred = L.argmax(1)
    return {"far_auc": GC.macro_auc(L[far], y[far]), "near_auc": GC.macro_auc(L[~far], y[~far]),
            "far_acc": float((pred == y)[far].mean()), "near_acc": float((pred == y)[~far].mean()),
            "far_majority": float(np.bincount(y[far], minlength=3).max() / far.sum()),
            "far_max_pred_share": float(np.bincount(pred[far], minlength=3).max() / far.sum()),
            "dev_loss": float(F.cross_entropy(torch.tensor(L), torch.tensor(y)))}, L


def classify(auc, lb, share):
    if auc >= 0.65 and lb > 0.55 and share < 0.90:
        return "LEARNABLE"
    if auc >= 0.60 and lb > 0.52 and share < 0.90:
        return "MARGINAL"
    return "NOT_LEARNABLE"


def main():
    cell, seed = sys.argv[1], int(sys.argv[2])
    gate = json.loads(GATE.read_text())
    assert gate["verdict"] in ("ALL_PASS", "SOME_BLOCKED") and gate["configs"][cell]["PASS"], "cell not gate-PASS"
    assert gate["hashes"]["mt_subj_v3.py"] == GC.file_sha256(HERE / "mt_subj_v3.py"), "generator changed since gate"
    RES.mkdir(exist_ok=True)
    tag = f"LADDER_TG_{cell}_s{seed}"
    out = RES / f"{tag}.json"
    if out.exists():
        raise SystemExit("STOP: exists")
    torch.set_num_threads(2)
    train, dev = make("train", cell, N_TRAIN), make("dev", cell, N_DEV)
    test_fp = GC.fingerprint([(" ".join(t), y) for t, y, *_ in make("test", cell, N_TEST)])   # not evaluated
    M1.VOCAB = G.VOCAB                                   # shared v3 vocabulary (embedding size only; frozen file untouched)
    torch.manual_seed(seed)
    model = M1.Net("TG")
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.0, betas=(0.9, 0.95))
    order = random.Random(f"MTv3-order-{cell}-{seed}")
    curve, t0 = [], time.time()
    for step in range(1, STEPS + 1):
        ids, y = batch(order.sample(train, BS))
        loss = F.cross_entropy(model(ids), y)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            raise SystemExit("STOP: RSS limit")
        if step % EVAL_EVERY == 0:
            v, L = dev_eval(model, dev)
            curve.append({"step": step, "train_loss": float(loss.detach()), **v, "s": round(time.time() - t0)})
            print(json.dumps(curve[-1]), flush=True)
    y = np.array([e[1] for e in dev]); far = np.array([e[3] for e in dev])
    idx = np.flatnonzero(far)
    rng = np.random.default_rng(BOOT_SEED)
    bs = [GC.macro_auc(L[s], y[s]) for s in (idx[rng.integers(0, len(idx), len(idx))] for _ in range(2000))]
    ci = [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]
    fin = curve[-1]
    torch.save({"cell": cell, "seed": seed, "state": model.state_dict()}, out.with_suffix(".pt"))
    (RES / f"{tag}_dev_logits.json").write_text(json.dumps({"logits": L.tolist(), "y": y.tolist(), "far": far.tolist()}) + "\n")
    res = {"cell": cell, "seed": seed, "generator": G.VERSION, "n_train": N_TRAIN, "steps": STEPS, "batch": BS, "lr": LR,
           "params": sum(p.numel() for p in model.parameters()), "final": fin, "final_far_auc_ci95": ci,
           "class": classify(fin["far_auc"], ci[0], fin["far_max_pred_share"]),
           "max_far_auc_over_checkpoints": max(c["far_auc"] for c in curve), "curve": curve,
           "test_split_fingerprint_not_evaluated": test_fp, "seconds": round(time.time() - t0), "max_rss_mb": round(M1.rss_mb())}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("FINAL", res["class"], ci, flush=True)


if __name__ == "__main__":
    main()
