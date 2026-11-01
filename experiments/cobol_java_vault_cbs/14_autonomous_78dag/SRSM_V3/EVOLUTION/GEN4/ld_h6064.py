#!/usr/bin/env python3
"""H60 x H64 diagnostic DOE (GEN4/H60_H64_DOE_CARD.md, frozen in a1c6a46; owner approval 2026-11-01).
Same T_GLOBAL / data / dev-eval / classification as ld_ladder.py (phase 1). Factors:
  H60  OFF: main loss only | ON: main + 1.0 * CE(Linear(64,30)(z), evidence slot); z = final-position state after Net.nf
       (read by a forward hook; aux head is training-only and not used at evaluation)
  H64  BASE: AdamW 3e-4 (0.9, 0.95), batch 16, constant | IMP: AdamW peak 1e-3 (0.9, 0.98), batch 64,
       linear warmup 500, cosine to 1e-4 at step 12,000.   Both: wd 0, clip 1.0, 12,000 updates.
Usage (WSL venv): python ld_h6064.py CELL ON|OFF BASE|IMP SEED [--equiv-steps K --out DIR]
Writes GEN4/RESULTS_H6064/H6064_<CELL>_<H60>_<H64>_s<SEED>.json (+ .pt, dev logits); refuses to overwrite.
--equiv-steps is an implementation check only (OFF BASE must reproduce the phase-1 curve); it writes to --out."""
from __future__ import annotations

import json
import math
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
from ld_ladder import batch, make, dev_eval, classify, N_TRAIN, STEPS, N_DEV, N_TEST, EVAL_EVERY, BOOT_SEED  # noqa: E402

GATE = HERE / "MT_SUBJ_V3_GATE_RESULTS.json"
M1_SHA = "c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9"
CELLS = ("L04A", "L30C")
LAMBDA = 1.0
OPT = {"BASE": {"bs": 16, "lr": 3e-4, "betas": (0.9, 0.95), "warmup": 0, "lr_end": None},
       "IMP": {"bs": 64, "lr": 1e-3, "betas": (0.9, 0.98), "warmup": 500, "lr_end": 1e-4}}


def lr_at(step, o):
    if o["lr_end"] is None:
        return o["lr"]
    if step <= o["warmup"]:
        return o["lr"] * step / o["warmup"]
    p = (step - o["warmup"]) / (STEPS - o["warmup"])
    return o["lr_end"] + 0.5 * (o["lr"] - o["lr_end"]) * (1 + math.cos(math.pi * p))


@torch.no_grad()
def aux_acc(model, head, cap, data):
    model.eval()
    hit = 0
    for i in range(0, len(data), 100):
        ex = data[i:i + 100]
        model(batch(ex)[0])
        hit += int((head(cap["z"]).argmax(1) == torch.tensor([e[2] for e in ex])).sum())
    model.train()
    return hit / len(data)


def main():
    a = sys.argv[1:]
    cell, h60, h64, seed = a[0], a[1], a[2], int(a[3])
    equiv = int(a[a.index("--equiv-steps") + 1]) if "--equiv-steps" in a else None
    assert cell in CELLS and h60 in ("ON", "OFF") and h64 in OPT
    assert GC.file_sha256(HERE.parent / "GEN3" / "mt_subj.py") == M1_SHA, "frozen mt_subj.py changed"
    gate = json.loads(GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["configs"][cell]["PASS"], "cell not gate-PASS"
    assert gate["hashes"]["mt_subj_v3.py"] == GC.file_sha256(HERE / "mt_subj_v3.py"), "generator changed since gate"
    if equiv is None:
        assert not (h60 == "OFF" and h64 == "BASE"), "OFF x BASE is reused from phase 1 (card section 2)"
        res_dir = HERE / "RESULTS_H6064"
    else:
        res_dir = Path(a[a.index("--out") + 1])
    res_dir.mkdir(exist_ok=True)
    tag = f"H6064_{cell}_{h60}_{h64}_s{seed}"
    out = res_dir / f"{tag}.json"
    if out.exists():
        raise SystemExit("STOP: exists")
    o = OPT[h64]
    steps = equiv or STEPS
    torch.set_num_threads(2)
    train, dev = make("train", cell, N_TRAIN), make("dev", cell, N_DEV)
    test_fp = GC.fingerprint([(" ".join(t), y) for t, y, *_ in make("test", cell, N_TEST)])   # not evaluated
    M1.VOCAB = G.VOCAB
    torch.manual_seed(seed)
    model = M1.Net("TG")                                  # created first: identical init to phase 1
    cap = {}
    model.nf.register_forward_hook(lambda m, i, out_: cap.__setitem__("z", out_[:, -1]))
    head = torch.nn.Linear(64, G.N_SLOT) if h60 == "ON" else None
    params = list(model.parameters()) + (list(head.parameters()) if head else [])
    opt = torch.optim.AdamW(params, lr=lr_at(1, o), weight_decay=0.0, betas=o["betas"])
    order = random.Random(f"MTv3-order-{cell}-{seed}")
    curve, t0 = [], time.time()
    for step in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr_at(step, o)
        ex = order.sample(train, o["bs"])
        ids, y = batch(ex)
        main_loss = F.cross_entropy(model(ids), y)
        loss = main_loss
        if head is not None:
            aux_loss = F.cross_entropy(head(cap["z"]), torch.tensor([e[2] for e in ex]))
            loss = main_loss + LAMBDA * aux_loss
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            raise SystemExit("STOP: RSS limit")
        if step % EVAL_EVERY == 0:
            v, L = dev_eval(model, dev)
            row = {"step": step, "lr": lr_at(step, o), "train_loss": float(loss.detach()), "train_main_loss": float(main_loss.detach())}
            if head is not None:
                row |= {"train_aux_loss": float(aux_loss.detach()), "dev_aux_slot_acc": aux_acc(model, head, cap, dev)}
            curve.append(row | v | {"s": round(time.time() - t0)})
            print(json.dumps(curve[-1]), flush=True)
    if equiv is not None:
        out.write_text(json.dumps({"equiv_check": True, "curve": curve}, indent=1) + "\n")
        return
    y = np.array([e[1] for e in dev]); far = np.array([e[3] for e in dev])
    idx = np.flatnonzero(far)
    rng = np.random.default_rng(BOOT_SEED)
    bs = [GC.macro_auc(L[s], y[s]) for s in (idx[rng.integers(0, len(idx), len(idx))] for _ in range(2000))]
    ci = [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]
    fin = curve[-1]
    torch.save({"cell": cell, "h60": h60, "h64": h64, "seed": seed, "state": model.state_dict(),
                "aux_head": head.state_dict() if head else None}, out.with_suffix(".pt"))
    (res_dir / f"{tag}_dev_logits.json").write_text(json.dumps({"logits": L.tolist(), "y": y.tolist(), "far": far.tolist()}) + "\n")
    res = {"cell": cell, "h60": h60, "h64": h64, "seed": seed, "generator": G.VERSION, "n_train": N_TRAIN, "steps": STEPS,
           "opt": {k: v for k, v in o.items()}, "lambda": LAMBDA if head else 0.0,
           "params_model": sum(p.numel() for p in model.parameters()),
           "params_aux_head": sum(p.numel() for p in head.parameters()) if head else 0,
           "final": fin, "final_far_auc_ci95": ci, "class": classify(fin["far_auc"], ci[0], fin["far_max_pred_share"]),
           "max_far_auc_over_checkpoints": max(c["far_auc"] for c in curve), "curve": curve,
           "test_split_fingerprint_not_evaluated": test_fp, "seconds": round(time.time() - t0), "max_rss_mb": round(M1.rss_mb())}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("FINAL", res["class"], ci, flush=True)


if __name__ == "__main__":
    main()
