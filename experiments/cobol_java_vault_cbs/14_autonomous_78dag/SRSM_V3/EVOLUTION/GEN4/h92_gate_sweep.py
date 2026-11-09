#!/usr/bin/env python3
"""H92 forward gate sweep on H88 SF2 checkpoints (GEN4/H92_GATE_AUDIT_CARD.md). Forward only; no training.
Usage (WSL venv): python h92_gate_sweep.py [--check] -> GEN4/RESULTS_H92/H92_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import json
import math
import random
import sys
import time
import types
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import h90_near_pair as P  # noqa: E402  (label_of, load)

RES = HERE / "RESULTS_H92"
OUT = RES / "H92_ANALYSIS.json"
CELL, N_EACH = "D3", 500
SETTINGS = [("actual", None, False), ("zero", -30.0, False)] + [(f"g{g}", math.log(g / (1 - g)), False) for g in (0.1, 0.25, 0.5)] \
    + [(f"g{g}_randsel", math.log(g / (1 - g)), True) for g in (0.25, 0.5)]


def contexts():
    rng = random.Random(f"MTv3d2l-H92-{CELL}")
    far, near = [], []
    while len(far) < N_EACH or len(near) < N_EACH:
        ex, meta = G2.example_v3(rng, CELL, with_meta=True)
        bucket = far if ex[3] else near
        if len(bucket) < N_EACH:
            bucket.append((ex, meta))
    out = {}
    for name, data in (("far", far), ("near", near)):
        items = []
        for (toks, y, _, _), meta in data:
            h = meta["hub"]
            cen = [toks[s * 6 + 3] + toks[s * 6 + 4] for s in meta["centre_slots"]]
            tri = {"H": h, "P1": next(c for c in cen if c != h and c[0] == h[0]), "P2": next(c for c in cen if c != h and c[1] == h[1])}
            items.append({"toks": toks, "tri": tri, "lab": {r: P.label_of(toks, q) for r, q in tri.items()}})
        out[name] = items
    return out


def random_mask(self, h, lam):
    """allowed_mask with the learned salience replaced by random scores (same far / local structure, same k, no bias)."""
    B, T, _ = h.shape
    i = torch.arange(T)
    causal = i[None, :] <= i[:, None]
    local = causal & (i[None, :] > i[:, None] - self.window)
    far = causal & ~local
    cand = torch.rand(B, T, T, generator=self._gen).masked_fill(~far[None], float("-inf"))
    top = cand.topk(min(self.topk, T), dim=-1).indices
    sel = torch.zeros(B, T, T, dtype=torch.bool).scatter_(-1, top, True) & far[None]
    return (local[None] | sel)[:, None], torch.zeros(B, 1, T, T), sel[:, None]


def configure(model, logit, randsel, base):
    for b, g0 in zip(model.blocks, base):
        b.attn.far_gate.data.fill_(g0 if logit is None else logit)
        if randsel:
            b.attn._gen = torch.Generator().manual_seed(92)
            b.attn.allowed_mask = types.MethodType(random_mask, b.attn)
        elif "allowed_mask" in b.attn.__dict__:
            del b.attn.allowed_mask


def evaluate(model, items):
    labs = {r: torch.tensor([it["lab"][r] for it in items]) for r in ("H", "P1", "P2")}
    ok, margin = {}, []
    with torch.no_grad():
        for r in ("H", "P1", "P2"):
            ids = torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][r])) for it in items])
            L = torch.cat([model(ids[i:i + 100]) for i in range(0, len(items), 100)])
            ok[r] = (L.argmax(-1) == labs[r]).int()
            corr = L.gather(1, labs[r][:, None]).squeeze(1)
            other = L.masked_fill(torch.nn.functional.one_hot(labs[r], 3).bool(), float("-inf")).max(-1).values
            margin.append(corr - other)
    acc = {r: float(v.float().mean()) for r, v in ok.items()}
    return {"acc": acc, "role_bal": sum(acc.values()) / 3, "L1": float((ok["H"] * ok["P2"]).float().mean()),
            "L2": float((ok["H"] * ok["P1"]).float().mean()), "margin": float(torch.cat(margin).mean())}


def main():
    torch.set_num_threads(2)
    ctx = contexts()
    if "--check" in sys.argv:
        m = P.load("SF2", HERE / "RESULTS_H88", 9)
        base = [float(b.attn.far_gate) for b in m.blocks]
        configure(m, -30.0, True, base)
        print("CHECK OK", len(ctx["far"]), len(ctx["near"]), base, evaluate(m, ctx["far"][:100]), flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0, runs = time.time(), []
    for s in (6, 7, 8, 9):
        m = P.load("SF2", HERE / "RESULTS_H88", s)
        base = [float(b.attn.far_gate) for b in m.blocks]
        r = {"seed": s, "gate_logits": base, "settings": {}}
        for name, logit, rs in SETTINGS:
            configure(m, logit, rs, base)
            r["settings"][name] = {"far": evaluate(m, ctx["far"]), "near_role_bal": evaluate(m, ctx["near"])["role_bal"]}
            f = r["settings"][name]["far"]
            print(s, name, {k: round(f[k], 3) for k in ("role_bal", "L1", "L2", "margin")}, "near", round(r["settings"][name]["near_role_bal"], 3),
                  round(time.time() - t0), flush=True)
        configure(m, None, False, base)
        runs.append(r)
    res = {"card": "GEN4/H92_GATE_AUDIT_CARD.md", "cell": CELL, "n_far": N_EACH, "n_near": N_EACH, "runs": runs,
           "env": {"python": sys.version.split()[0], "torch": torch.__version__}, "seconds": round(time.time() - t0)}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
