#!/usr/bin/env python3
"""SF2 port training (GEN4/SF2_PORT_CARD.md): frozen SF2 (B) or the port variants (a) query-conditioned selector with separate
far normalisation, (b) causal one-token shift on q / k / v; MT-SUBJ-v3-DIST-2L D3, H85 / H88 recipe (lambda 1.0, AdamW 3e-4
(0.9, 0.95) wd 0, batch 16, clip 1.0), per-seed data MTv3d2l-train-D3-d<SEED> and order MTv3d-order-D3-<SEED> (as l1_train.py).
Operations as l1_train.py; RSS guard 1,800 MB set in memory (as ld_h88b; mt_subj.py unchanged).
Usage (WSL venv): python sf2p_train.py COND SEED OUTDIR [--steps N] [--stop-at K] [--resume]   (COND: B | a | b)"""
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
sys.path.insert(0, str(HERE.parents[1] / "SF2"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import s1_train as T1  # noqa: E402
import srsm_sf2_port as P  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

CKPT_EVERY = 1000
NAME = {"B": "B", "a": "a", "b": "shift"}   # addendum 1: file names must differ case-insensitively (/mnt/c is NTFS)
M1.RSS_LIMIT_MB = 1800


def build(cond, seed):
    """Frozen SF2 built and seeded exactly as H88 (model, then aux head); the port parameters are added afterwards."""
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(seed)
    model = M1.Net("SF2")
    head = torch.nn.Linear(64, G2.N_SLOT)
    P.install(model, cond, seed)
    return model, head


def gates(model):
    return [round(float(torch.sigmoid(b.attn.far_gate)), 5) for b in model.blocks]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cond", choices=["B", "a", "b"])
    ap.add_argument("seed", type=int)
    ap.add_argument("outdir")
    ap.add_argument("--steps", type=int, default=48000)
    ap.add_argument("--stop-at", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    out = HERE / a.outdir
    (out / "sealed").mkdir(parents=True, exist_ok=True)
    tag = f"SF2P_{NAME[a.cond]}_s{a.seed}"
    log, ck, final = out / "run.log", out / f"{tag}_ckpt.pt", out / f"{tag}.pt"
    if final.exists():
        raise SystemExit("STOP: final exists")
    torch.set_num_threads(2)
    o = OPT["BASE"]
    train = T1.make_train(a.seed)
    model, head = build(a.cond, a.seed)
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
                rec = {"step": step, "main": main_loss.item(), "aux": aux_loss.item(), "gate": gates(model)}
                if a.cond == "b":
                    rec["w_prev_norm"] = [b.attn.shift.weight.norm().item() for b in model.blocks]
                if a.cond == "a":
                    rec["sel_norm"] = [[b.attn.sel_u.weight.norm().item(), b.attn.sel_v.weight.norm().item()] for b in model.blocks]
                f.write(json.dumps(rec) + "\n")
            sha = T1.atomic_save({"model": model.state_dict(), "head": head.state_dict(), "opt": opt.state_dict(), "order": order.getstate(),
                                  "torch_rng": torch.get_rng_state(), "step": step}, ck)
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "ckpt", "step": step, "finite": True, "rss_mb": round(M1.rss_mb()),
                                    "ckpt_sha": sha, "s": round(time.time() - t0)}) + "\n")
            if a.stop_at is not None and step >= a.stop_at:
                return
    shash = T1.state_hash(model, head, opt)
    T1.atomic_save({"cell": "D3", "seed": a.seed, "cond": a.cond, "state": model.state_dict(), "aux_head": head.state_dict(), "steps": a.steps}, final)
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "done", "steps": a.steps, "state_hash": shash, "s": round(time.time() - t0),
                            "max_rss_mb": round(M1.rss_mb())}) + "\n")


def load(path, cond, seed):
    m, _ = build(cond, seed)
    st = torch.load(path, map_location="cpu", weights_only=False)
    assert st["cond"] == cond and st["seed"] == seed
    m.load_state_dict(st["state"])
    return m.eval()


if __name__ == "__main__":
    main()
