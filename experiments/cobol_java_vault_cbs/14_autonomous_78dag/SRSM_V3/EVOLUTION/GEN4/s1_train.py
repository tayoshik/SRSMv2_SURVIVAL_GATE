#!/usr/bin/env python3
"""Stage 1 training (GEN4/S1_CARD.md): frozen SF2 on MT-SUBJ-v3-DIST-2L D3 with forced far positions and gate bypass.
ARM oq: the queried centre row's verb and two target letters are forced into the far top-k with scale 1 (gate bypass).
ARM sham: the same for one in-band non-centre row chosen by a verb-free hash of (context, role).
Recipe as ld_h68 / ld_h88 (SF2, lambda 1.0, AdamW 3e-4 (0.9,0.95) wd 0, batch 16, clip 1.0, gate init -4), 24,000 updates,
per-seed training data MTv3d2l-train-D3-d<SEED>. Atomic checkpoints with optimizer and RNG state every 1,000 updates; bit-exact resume.
Performance values are written only to the sealed file; run.log carries validity items only.
Usage (WSL venv): python s1_train.py ARM SEED OUTDIR [--steps N] [--stop-at K] [--resume]"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
from ld_ladder import N_TRAIN  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402
import h99_prep as H  # noqa: E402

CELL = "D3"
CKPT_EVERY = 1000
M1.RSS_LIMIT_MB = 1800


def band_of(meta, far):
    return G2.BANDS[CELL] if far else list(G2.NEAR)


def forced_slot(toks, meta, far, arm):
    """oq: the queried centre row (render cs[0]); sham: in-band non-centre row by a verb-free hash of (context, role)."""
    cs = meta["centre_slots"]
    if arm == "oq":
        return cs[0]
    cand = [s for s in band_of(meta, far) if s not in cs]
    key = " ".join(x for j, x in enumerate(toks[:-2]) if j % 6 != 2) + meta["role"]
    return cand[int(hashlib.sha256(key.encode()).hexdigest(), 16) % len(cand)]


def make_train(seed, n=N_TRAIN):
    rng = random.Random(f"MTv3d2l-train-{CELL}-d{seed}")
    out = []
    for _ in range(n):
        ex, meta = G2.example_v3(rng, CELL, with_meta=True)
        out.append((ex, meta))
    return out


def state_hash(model, head, opt):
    h = hashlib.sha256()
    for t in list(model.state_dict().values()) + list(head.state_dict().values()):
        h.update(t.detach().cpu().numpy().tobytes())
    for st in opt.state_dict()["state"].values():
        for v in st.values():
            h.update(v.detach().cpu().numpy().tobytes() if torch.is_tensor(v) else str(v).encode())
    return h.hexdigest()[:16]


def atomic_save(obj, path):
    buf = io.BytesIO()
    torch.save(obj, buf)
    data = buf.getvalue()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return hashlib.sha256(data).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=["oq", "sham"])
    ap.add_argument("seed", type=int)
    ap.add_argument("outdir")
    ap.add_argument("--steps", type=int, default=24000)
    ap.add_argument("--stop-at", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    out = HERE / a.outdir
    (out / "sealed").mkdir(parents=True, exist_ok=True)
    tag = f"S1_{a.arm}_s{a.seed}"
    log = out / "run.log"
    ck = out / f"{tag}_ckpt.pt"
    final = out / f"{tag}.pt"
    if final.exists():
        raise SystemExit("STOP: final exists")
    torch.set_num_threads(2)
    o = OPT["BASE"]
    train = make_train(a.seed)
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(a.seed)
    model = M1.Net("SF2")
    H.install(model)
    cap = {}
    model.nf.register_forward_hook(lambda m, i, out_: cap.__setitem__("z", out_[:, -1]))
    head = torch.nn.Linear(64, G2.N_SLOT)
    params = list(model.parameters()) + list(head.parameters())
    opt = torch.optim.AdamW(params, lr=o["lr"], weight_decay=0.0, betas=o["betas"])
    order = random.Random(f"MTv3d-order-{CELL}-{a.seed}")
    start = 1
    if a.resume and ck.exists():
        st = torch.load(ck, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"]); head.load_state_dict(st["head"]); opt.load_state_dict(st["opt"])
        order.setstate(st["order"]); torch.set_rng_state(st["torch_rng"])
        start = st["step"] + 1
        with log.open("a") as f:
            f.write(json.dumps({"tag": tag, "event": "resume", "from_step": st["step"], "ckpt_sha": st.get("sha"), "time": time.strftime("%FT%T")}) + "\n")
    t0 = time.time()
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "start", "step": start, "time": time.strftime("%FT%T")}) + "\n")
    for step in range(start, a.steps + 1):
        exs = order.sample(train, o["bs"])
        ids = torch.tensor([G2.ids(e[0][0]) for e in exs])
        y = torch.tensor([e[0][1] for e in exs])
        fm = torch.zeros(len(exs), G2.T, dtype=torch.bool)
        for b, (ex, meta) in enumerate(exs):
            fm[b, H.offsets(forced_slot(ex[0], meta, ex[3], a.arm))] = True
        H.CFG.update(force=fm, bypass=True)
        main_loss = F.cross_entropy(model(ids), y)
        aux_loss = F.cross_entropy(head(cap["z"]), torch.tensor([e[0][2] for e in exs]))
        loss = main_loss + LAMBDA * aux_loss
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        H.CFG.update(force=None, bypass=False)
        if not math.isfinite(float(loss)):
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "STOP_nonfinite", "step": step}) + "\n")
            raise SystemExit("STOP: non-finite loss")
        if M1.rss_mb() > M1.RSS_LIMIT_MB:
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "STOP_rss", "step": step}) + "\n")
            raise SystemExit("STOP: RSS limit")
        if step % CKPT_EVERY == 0:
            with (out / "sealed" / f"{tag}.jsonl").open("a") as f:
                f.write(json.dumps({"step": step, "main": float(main_loss), "aux": float(aux_loss),
                                    "gate": [float(b.attn.far_gate) for b in model.blocks]}) + "\n")
            sha = atomic_save({"model": model.state_dict(), "head": head.state_dict(), "opt": opt.state_dict(), "order": order.getstate(),
                               "torch_rng": torch.get_rng_state(), "step": step}, ck)
            if step in (6000, 12000, 18000):
                atomic_save({"model": model.state_dict(), "head": head.state_dict(), "opt": opt.state_dict(), "step": step},
                            out / f"{tag}_k{step // 1000}.pt")
            with log.open("a") as f:
                f.write(json.dumps({"tag": tag, "event": "ckpt", "step": step, "finite": True, "rss_mb": round(M1.rss_mb()),
                                    "ckpt_sha": sha, "s": round(time.time() - t0)}) + "\n")
            if a.stop_at is not None and step >= a.stop_at:
                return
    shash = state_hash(model, head, opt)
    atomic_save({"cell": CELL, "seed": a.seed, "arm": a.arm, "state": model.state_dict(), "aux_head": head.state_dict(),
                 "opt": opt.state_dict(), "steps": a.steps}, final)
    with log.open("a") as f:
        f.write(json.dumps({"tag": tag, "event": "done", "steps": a.steps, "state_hash": shash, "s": round(time.time() - t0),
                            "max_rss_mb": round(M1.rss_mb())}) + "\n")


if __name__ == "__main__":
    main()
