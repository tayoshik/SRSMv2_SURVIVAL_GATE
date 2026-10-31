#!/usr/bin/env python3
"""LD-MT (GEN4_HYPOTHESES.md LD-MT card, a8c1572; data = MT-SUBJ-v2-CLEAN per amendment 1b7aab7 / freeze 249294c;
run specification appended to GEN4_HYPOTHESES.md before any LD-MT run).
Models and the training recipe are those of GEN3/mt_subj.py (frozen v1 file; only Net / batchify / RSS limit imported).
Usage (WSL venv): python ld_mt.py ARM CELL SEED      ARM in TG, TL;  CELL like 'A+B-C-D+' or 'ESC'
Writes GEN4/RESULTS_LDMT/LDMT_<ARM>_<CELL>_s<SEED>.json (+ .pt, dev logits); refuses to overwrite."""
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
import mt_subj as M1  # noqa: E402  (frozen; models only)
import mt_subj_v2 as V2  # noqa: E402
import gate_core as GC  # noqa: E402

RES = HERE / "RESULTS_LDMT"
V2_SHA = "451caf5c7696dbd256a2f52f1f895d7191c8a68bbab26cf999737f3bef5913a9"
CELLS = ["A-B-C-D-", "A+B-C-D+", "A-B+C-D+", "A+B+C-D-", "A-B-C+D+", "A+B-C+D-", "A-B+C+D-", "A+B+C+D+"]
N_DEV, N_TEST, BS, LR, EVAL_EVERY = 2000, 2000, 16, 3e-4, 500
BOOT_SEED = 20263601


def cell_spec(cell):
    if cell == "ESC":                                   # frozen escalation cell: A-, B 524,288, C 48,000, D-
        return {"cfg": "Aminus_h00", "n_train": 524288, "steps": 48000}
    a, b, c, d = (cell[i] == "+" for i in (1, 3, 5, 7))
    return {"cfg": f"{'Aplus' if a else 'Aminus'}_{'h50' if d else 'h00'}", "n_train": 131072 if b else 32768,
            "steps": 12000 if c else 3000}


def make(split, cell, n, cfg):
    rng = random.Random(f"GEN4-LDv2-{split}-{cell}")
    return [V2.example_v2(rng, cfg) for _ in range(n)]


@torch.no_grad()
def dev_eval(model, data):
    model.eval()
    L = torch.cat([model(M1.batchify(data[i:i + 100])[0]) for i in range(0, len(data), 100)]).numpy()
    model.train()
    y = np.array([e[1] for e in data]); far = np.array([e[3] for e in data])
    pred = L.argmax(1)
    maj = np.bincount(y[far], minlength=3).max() / far.sum()
    loss = float(F.cross_entropy(torch.tensor(L), torch.tensor(y)))
    return {"far_auc": GC.macro_auc(L[far], y[far]), "near_auc": GC.macro_auc(L[~far], y[~far]),
            "far_acc": float((pred == y)[far].mean()), "near_acc": float((pred == y)[~far].mean()),
            "far_majority": float(maj), "far_max_pred_share": float(np.bincount(pred[far], minlength=3).max() / far.sum()),
            "dev_loss": loss}, L


def boot_far_auc(L, y, far):
    idx = np.flatnonzero(far)
    rng = np.random.default_rng(BOOT_SEED)
    bs = [GC.macro_auc(L[s], y[s]) for s in (idx[rng.integers(0, len(idx), len(idx))] for _ in range(2000))]
    return [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]


def main():
    arm, cell, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    assert arm in ("TG", "TL") and (cell in CELLS or cell == "ESC")
    assert GC.file_sha256(HERE / "mt_subj_v2.py") == V2_SHA, "mt_subj_v2.py differs from the audit freeze"
    RES.mkdir(exist_ok=True)
    tag = f"LDMT_{arm}_{cell}_s{seed}"
    out = RES / f"{tag}.json"
    if out.exists():
        raise SystemExit("STOP: exists")
    sp = cell_spec(cell)
    torch.set_num_threads(2)
    train = make("train", cell, sp["n_train"], sp["cfg"])
    dev = make("dev", cell, N_DEV, sp["cfg"])
    test_fp = GC.fingerprint([(t, y) for t, y, *_ in make("test", cell, N_TEST, sp["cfg"])])   # generated, NOT evaluated
    torch.manual_seed(seed)
    model = M1.Net(arm)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.0, betas=(0.9, 0.95))
    order = random.Random(f"GEN4-LDv2-order-{cell}-{seed}")
    curve, t0 = [], time.time()
    for step in range(1, sp["steps"] + 1):
        ids, y, _, _ = M1.batchify(order.sample(train, BS))
        loss = F.cross_entropy(model(ids), y)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            raise SystemExit(f"STOP: RSS {M1.rss_mb():.0f} MB > {M1.RSS_LIMIT_MB} MB")
        if step % EVAL_EVERY == 0:
            v, L = dev_eval(model, dev)
            curve.append({"step": step, "train_loss": float(loss.detach()), **v, "s": round(time.time() - t0)})
            print(json.dumps(curve[-1]), flush=True)
    y = np.array([e[1] for e in dev]); far = np.array([e[3] for e in dev])
    final = curve[-1]
    ci = boot_far_auc(L, y, far)
    learnable = bool(final["far_auc"] >= 0.65 and ci[0] > 0.55 and final["far_max_pred_share"] < 0.90)
    torch.save({"arm": arm, "cell": cell, "seed": seed, "state": model.state_dict()}, out.with_suffix(".pt"))
    (RES / f"{tag}_dev_logits.json").write_text(json.dumps({"logits": L.tolist(), "y": y.tolist(), "far": far.tolist()}) + "\n")
    res = {"arm": arm, "cell": cell, "seed": seed, **sp, "generator": V2.VERSION, "v2_sha256": V2_SHA,
           "batch": BS, "lr": LR, "params": sum(p.numel() for p in model.parameters()),
           "final": final, "final_far_auc_ci95": ci, "LEARNABLE_final": learnable,
           "max_far_auc_over_checkpoints": max(c["far_auc"] for c in curve),
           "h55_slope_last_two": final["far_auc"] - curve[-2]["far_auc"] if len(curve) > 1 else None,
           "curve": curve, "test_split_fingerprint_not_evaluated": test_fp,
           "seconds": round(time.time() - t0), "max_rss_mb": round(M1.rss_mb())}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("FINAL", json.dumps({k: res[k] for k in ("final_far_auc_ci95", "LEARNABLE_final")}), flush=True)


if __name__ == "__main__":
    main()
