#!/usr/bin/env python3
"""H91 forward-only diagnostics (GEN4/H91_FORWARD_DIAG_CARD.md): SF2 far selection and effective far weight (H88 and seed-rebuilt
initial models), TG attention from the decision position to the query letters (H86). No training, no backward.
Usage (WSL venv): python h91_forward_diag.py [--check] -> GEN4/RESULTS_H91/H91_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H91"
OUT = RES / "H91_ANALYSIS.json"
CELL, N_EACH, BAND = "D3", 500, range(60, 90)
CHANCE = 30 / 167
LAST = G2.T - 1


def items():
    rng = random.Random(f"MTv3d2l-H91-{CELL}")
    far, near = [], []
    while len(far) < N_EACH or len(near) < N_EACH:
        ex, meta = G2.example_v3(rng, CELL, with_meta=True)
        bucket = far if ex[3] else near
        if len(bucket) < N_EACH:
            bucket.append((ex, meta))
    return far, near


def chunked(fn, model, data, size=100):
    """Every measure is a mean over items, so equal-size chunks average exactly."""
    parts = [fn(model, data[i:i + size]) for i in range(0, len(data), size)]
    assert all(len(data[i:i + size]) == size for i in range(0, len(data), size))

    def avg(xs):
        if isinstance(xs[0], dict):
            return {k: avg([x[k] for x in xs]) for k in xs[0]}
        if isinstance(xs[0], list):
            return [avg([x[i] for x in xs]) for i in range(len(xs[0]))]
        return xs[0] if isinstance(xs[0], int) and all(x == xs[0] for x in xs) else sum(xs) / len(xs)
    return avg(parts)


def target_pos(slot):
    return [slot * 6 + 3, slot * 6 + 4]


def build(arm, seed, ck=None):
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(seed)
    m = M1.Net(arm)
    if ck is not None:
        st = torch.load(ck, map_location="cpu", weights_only=False)
        assert st["cell"] == CELL and st["seed"] == seed
        m.load_state_dict(st["state"])
    h = hashlib.sha256(b"".join(p.detach().numpy().tobytes() for p in m.parameters())).hexdigest()[:16]
    return m.eval(), h


def capture(model, ids):
    cap = []
    hooks = [b.attn.register_forward_pre_hook(lambda mod, a: cap.append(a[0].detach())) for b in model.blocks]
    with torch.no_grad():
        model(ids)
    for k in hooks:
        k.remove()
    return cap


def sf2_layer(attn, h):
    B, L, _ = h.shape
    lam = attn.laminar(h)[0] if attn.flags["stream_regularity"] else None
    mask, bias, far = attn.allowed_mask(h, lam)
    qh = attn.q_proj(h).view(B, L, attn.n_heads, attn.d_head).transpose(1, 2)
    kh = attn.k_proj(h).view(B, L, attn.n_heads, attn.d_head).transpose(1, 2)
    s = qh @ kh.transpose(-2, -1) * attn.d_head ** -0.5 + bias
    w = attn.cap(attn.normalize(s, mask, far), mask)
    return far[:, 0, LAST], w[:, :, LAST]          # sel [B, L]; weights [B, H, L]


def sf2_measures(model, data):
    ids = torch.tensor([G2.ids(ex[0]) for ex, _ in data])
    hs = capture(model, ids)
    out = []
    for li, (blk, h) in enumerate(zip(model.blocks, hs)):
        sel, w = sf2_layer(blk.attn, h)
        band = torch.zeros(sel.shape[1], dtype=torch.bool)
        band[list(BAND)] = True
        nsel = sel.sum(-1).float()
        cov_all, cov_q = [], []
        for b, (ex, meta) in enumerate(data):
            rows = [all(sel[b, p] for p in target_pos(s)) for s in meta["centre_slots"]]
            cov_all.append(sum(rows) / 3)
            cov_q.append(float(rows[0]))
        aw = w.abs()
        farm = (aw * sel[:, None].float()).sum(-1) / aw.sum(-1).clamp(min=1e-12)
        bandm = (aw * (sel & band)[:, None].float()).sum(-1) / (aw * sel[:, None].float()).sum(-1).clamp(min=1e-12)
        out.append({"layer": li, "band_share": float(((sel & band).sum(-1).float() / nsel).mean()), "n_selected": float(nsel.mean()),
                    "target_coverage": sum(cov_all) / len(cov_all), "queried_coverage": sum(cov_q) / len(cov_q),
                    "far_weight_share": float(farm.mean()), "band_share_of_far_weight": float(bandm.mean())})
    return out


def tg_measures(model, data):
    ids = torch.tensor([G2.ids(ex[0]) for ex, _ in data])
    hs = capture(model, ids)
    out = []
    for li, (blk, x) in enumerate(zip(model.blocks, hs)):
        at = blk.attn
        B, L, D = x.shape
        q, k, _ = at.qkv(x).view(B, L, 3, at.h, at.dh).permute(2, 0, 3, 1, 4)
        s = (q[:, :, LAST:] @ k.transpose(-1, -2)).squeeze(2) / math.sqrt(at.dh)   # [B, H, L]; last row is causal-complete
        a = s.softmax(-1)
        qrow = torch.zeros(B, L, dtype=torch.bool)
        orow = torch.zeros(B, L, dtype=torch.bool)
        for b, (ex, meta) in enumerate(data):
            cs = meta["centre_slots"]
            qrow[b, target_pos(cs[0])] = True
            for sl in cs[1:]:
                orow[b, target_pos(sl)] = True
        heads = []
        for hd in range(at.h):
            ah = a[:, hd]
            heads.append({"q1_181": float(ah[:, LAST - 1].mean()), "q2_182": float(ah[:, LAST].mean()), "qmark_180": float(ah[:, LAST - 2].mean()),
                          "queried_target": float((ah * qrow).sum(-1).mean()), "other_centre_targets": float((ah * orow).sum(-1).mean())})
        out.append({"layer": li, "heads": heads})
    return out


def q1_reading(tg):
    m = max(h["q1_181"] for l in tg for h in l["heads"])
    return ("Q1_READ" if m >= 0.30 else "Q1_NOT_READ" if m < 0.05 else "WEAK"), m


def sel_reading(l1, l1_init):
    if l1["band_share"] >= 0.5:
        return "SELECTION_LEARNED"
    if l1["band_share"] <= 2 * CHANCE and abs(l1["band_share"] - l1_init["band_share"]) <= 0.05:
        return "SELECTION_NOT_LEARNED"
    return "PARTIAL"


def main():
    torch.set_num_threads(2)
    far, near = items()
    if "--check" in sys.argv:
        m, h = build("SF2", 6)
        print("CHECK OK", len(far), len(near), h, json.dumps(sf2_measures(m, far[:20]))[:300], flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0, sf2, tg = time.time(), [], []
    for s in (6, 7, 8, 9):
        mi, hi = build("SF2", s)
        mt, ht = build("SF2", s, HERE / "RESULTS_H88" / f"H68_{CELL}_s{s}.pt")
        r = {"seed": s, "init_hash": hi, "trained_hash": ht, "init": chunked(sf2_measures, mi, far), "trained": chunked(sf2_measures, mt, far)}
        r["reading"] = sel_reading(r["trained"][1], r["init"][1])
        sf2.append(r)
        print("SF2", s, r["reading"], {k: round(v, 3) for k, v in r["trained"][1].items()}, "init", round(r["init"][1]["band_share"], 3), round(time.time() - t0), flush=True)
    for s in (6, 7, 8, 9, 10):
        m, _ = build("TG", s, HERE / "RESULTS_H86" / f"H68_{CELL}_s{s}.pt")
        r = {"seed": s, "far": chunked(tg_measures, m, far), "near": chunked(tg_measures, m, near)}
        r["reading_far"], r["max_q1_far"] = q1_reading(r["far"])
        r["reading_near"], r["max_q1_near"] = q1_reading(r["near"])
        tg.append(r)
        print("TG", s, r["reading_far"], round(r["max_q1_far"], 3), r["reading_near"], round(r["max_q1_near"], 3), round(time.time() - t0), flush=True)
    res = {"card": "GEN4/H91_FORWARD_DIAG_CARD.md", "cell": CELL, "n_far": len(far), "n_near": len(near), "chance_band_share": CHANCE,
           "sf2": sf2, "tg": tg, "env": {"python": sys.version.split()[0], "torch": torch.__version__}, "seconds": round(time.time() - t0)}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
