#!/usr/bin/env python3
"""SF2 C1 training (GEN4/SF2_C1_CARD.md). Recipe, data, order, operations and logging exactly as sf2p_train.py (frozen with the
SF2 port card); only the model differs: frozen SF2 built and seeded as H88, then srsm_sf2_c1.install ((b) shift + unified
softmax, no gate). Tag SF2C1_s<SEED> (case-insensitively distinct from every SF2P tag).
Usage (WSL venv): python sf2c1_train.py SEED OUTDIR [--steps N] [--stop-at K] [--resume]"""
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
import sf2p_train as ST  # noqa: E402  (sets the GEN3 / SF2 import paths and the RSS guard)
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import s1_train as T1  # noqa: E402
import srsm_sf2_c1 as C  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

CKPT_EVERY = ST.CKPT_EVERY
COND = "c1"


def build(seed):
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(seed)
    model = M1.Net("SF2")
    head = torch.nn.Linear(64, G2.N_SLOT)
    C.install(model)
    return model, head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seed", type=int)
    ap.add_argument("outdir")
    ap.add_argument("--steps", type=int, default=48000)
    ap.add_argument("--stop-at", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    out = HERE / a.outdir
    (out / "sealed").mkdir(parents=True, exist_ok=True)
    tag = f"SF2C1_s{a.seed}"
    log, ck, final = out / "run.log", out / f"{tag}_ckpt.pt", out / f"{tag}.pt"
    if final.exists():
        raise SystemExit("STOP: final exists")
    torch.set_num_threads(2)
    o = OPT["BASE"]
    train = T1.make_train(a.seed)
    model, head = build(a.seed)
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
        f.write(json.dumps({"tag": tag, "event": "start", "step": start, "n_params": sum(p.numel() for p in params),
                            "time": time.strftime("%FT%T")}) + "\n")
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
                f.write(json.dumps({"step": step, "main": main_loss.item(), "aux": aux_loss.item(),
                                    "w_prev_norm": [b.attn.shift.weight.norm().item() for b in model.blocks]}) + "\n")
            sha = T1.atomic_save({"model": model.state_dict(), "head": head.state_dict(), "opt": opt.state_dict(), "order": order.getstate(),
                                  "torch_rng": torch.get_rng_state(), "step": step}, ck)
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "ckpt", "step": step, "finite": True, "rss_mb": round(M1.rss_mb()),
                                    "ckpt_sha": sha, "s": round(time.time() - t0)}) + "\n")
            if a.stop_at is not None and step >= a.stop_at:
                return
    shash = T1.state_hash(model, head, opt)
    T1.atomic_save({"cell": "D3", "seed": a.seed, "cond": COND, "state": model.state_dict(), "aux_head": head.state_dict(), "steps": a.steps}, final)
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "done", "steps": a.steps, "state_hash": shash, "s": round(time.time() - t0),
                            "max_rss_mb": round(M1.rss_mb())}) + "\n")


def load(path, seed):
    m, _ = build(seed)
    st = torch.load(path, map_location="cpu", weights_only=False)
    assert st["cond"] == COND and st["seed"] == seed and st["steps"] == 48000
    m.load_state_dict(st["state"])
    return m.eval()


if __name__ == "__main__":
    main()
