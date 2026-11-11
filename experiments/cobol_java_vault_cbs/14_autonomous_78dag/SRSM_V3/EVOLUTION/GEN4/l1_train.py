#!/usr/bin/env python3
"""L1 development training (GEN4/L1_DEV_CARD.md): TG or PC-SHIFT1 on MT-SUBJ-v3-DIST-2L D3, H85 recipe (ld_h68: lambda 1.0,
AdamW 3e-4 (0.9, 0.95) wd 0, batch 16, clip 1.0), 48,000 updates, per-seed data MTv3d2l-train-D3-d<SEED>, order MTv3d-order-D3-<SEED>.
Operations as s1_train.py: atomic checkpoints with optimizer / order / RNG state every 1,000 updates, bit-exact resume, sealed losses.
Usage (WSL venv): python l1_train.py ARM SEED OUTDIR [--steps N] [--stop-at K] [--resume]   (ARM: tg | shiftq | shiftqkv)"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import s1_train as T1  # noqa: E402
import l1_model as LM  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

CKPT_EVERY = 1000


def build(arm, seed):
    """TG built and seeded exactly as ld_h68 (model, then aux head); PC-SHIFT1 adds the zero W_prev afterwards."""
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(seed)
    model = M1.Net("TG")
    head = torch.nn.Linear(64, G2.N_SLOT)
    if arm in ("shiftq", "shiftqkv"):
        LM.install_shift(model, arm[5:])
    return model, head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=["tg", "shiftq", "shiftqkv"])
    ap.add_argument("seed", type=int)
    ap.add_argument("outdir")
    ap.add_argument("--steps", type=int, default=48000)
    ap.add_argument("--stop-at", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    out = HERE / a.outdir
    (out / "sealed").mkdir(parents=True, exist_ok=True)
    tag = f"L1_{a.arm}_s{a.seed}"
    log, ck, final = out / "run.log", out / f"{tag}_ckpt.pt", out / f"{tag}.pt"
    if final.exists():
        raise SystemExit("STOP: final exists")
    torch.set_num_threads(2)
    o = OPT["BASE"]
    train = T1.make_train(a.seed)
    model, head = build(a.arm, a.seed)
    cap = {}
    model.nf.register_forward_hook(lambda m, i, out_: cap.__setitem__("z", out_[:, -1]))
    params = list(model.parameters()) + list(head.parameters())
    opt = torch.optim.AdamW(params, lr=o["lr"], weight_decay=0.0, betas=o["betas"])
    order = random.Random(f"MTv3d-order-D3-{a.seed}")
    start = 1
    if a.resume and ck.exists():
        st = torch.load(ck, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"]); head.load_state_dict(st["head"]); opt.load_state_dict(st["opt"])
        order.setstate(st["order"]); torch.set_rng_state(st["torch_rng"])
        start = st["step"] + 1
        with log.open("a") as f:
            f.write(json.dumps({"tag": tag, "event": "resume", "from_step": st["step"], "time": time.strftime("%FT%T")}) + "\n")
    t0 = time.time()
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "start", "step": start, "time": time.strftime("%FT%T")}) + "\n")
    for step in range(start, a.steps + 1):
        exs = order.sample(train, o["bs"])
        main_loss = F.cross_entropy(model(torch.tensor([G2.ids(e[0][0]) for e in exs])), torch.tensor([e[0][1] for e in exs]))
        aux_loss = F.cross_entropy(head(cap["z"]), torch.tensor([e[0][2] for e in exs]))
        loss = main_loss + LAMBDA * aux_loss
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        if not math.isfinite(loss.item()):
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "STOP_nonfinite", "step": step}) + "\n")
            raise SystemExit("STOP: non-finite loss")
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "STOP_rss", "step": step}) + "\n")
            raise SystemExit("STOP: RSS limit")
        if step % CKPT_EVERY == 0:
            with (out / "sealed" / f"{tag}.jsonl").open("a") as f:
                rec = {"step": step, "main": main_loss.item(), "aux": aux_loss.item()}
                if a.arm != "tg":
                    rec["w_prev_norm"] = [b.attn.shift.weight.norm().item() for b in model.blocks]
                f.write(json.dumps(rec) + "\n")
            sha = T1.atomic_save({"model": model.state_dict(), "head": head.state_dict(), "opt": opt.state_dict(), "order": order.getstate(),
                                  "torch_rng": torch.get_rng_state(), "step": step}, ck)
            if step == 24000:   # kept copy; not evaluated (card: only the final checkpoint is judged)
                T1.atomic_save({"model": model.state_dict(), "head": head.state_dict(), "step": step}, out / f"{tag}_k24.pt")
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "ckpt", "step": step, "finite": True, "rss_mb": round(M1.rss_mb()),
                                    "ckpt_sha": sha, "s": round(time.time() - t0)}) + "\n")
            if a.stop_at is not None and step >= a.stop_at:
                return
    shash = T1.state_hash(model, head, opt)
    T1.atomic_save({"cell": "D3", "seed": a.seed, "arm": a.arm, "state": model.state_dict(), "aux_head": head.state_dict(), "steps": a.steps}, final)
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "done", "steps": a.steps, "state_hash": shash, "s": round(time.time() - t0),
                            "max_rss_mb": round(M1.rss_mb())}) + "\n")


if __name__ == "__main__":
    main()
