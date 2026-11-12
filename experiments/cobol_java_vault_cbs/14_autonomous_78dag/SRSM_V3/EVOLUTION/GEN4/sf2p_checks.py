#!/usr/bin/env python3
"""SF2 port implementation checks (GEN4/SF2_PORT_CARD.md section 6), before any training run. No evaluation items are used:
inputs come from a separate RNG name 'SF2P-impl-check'.
(1) frozen tensors bit-identical at init across B / a / b (same seed); (2) switches off -> output equal to frozen SF2, and at init
(added parameters at their initial values, sepnorm off) output and top-k selection equal to frozen SF2; (3) one backward at init:
gradient norms of the added parameters; (4) parameter counts, optimizer groups, lr, wd; (5) causality of the new modules with
non-zero added parameters; (6) timing: 30 training steps per condition -> 48k estimate, max RSS.
Usage (WSL venv): python sf2p_checks.py -> RESULTS_SF2P/IMPL_CHECKS.json"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2p_train as ST  # noqa: E402
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import srsm_sf2_port as P  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

OUT = HERE / "RESULTS_SF2P"
SEED = 40


def batch(n, name="SF2P-impl-check"):
    rng = random.Random(name)
    exs = [G2.example_v3(rng, "D3") for _ in range(n)]
    return torch.tensor([G2.ids(e[0]) for e in exs]), torch.tensor([e[1] for e in exs]), torch.tensor([e[2] for e in exs])


def sel_sets(model, x):
    """Top-k selections of every block (input of each block captured by a pre-hook)."""
    got = []
    hooks = []
    for b in model.blocks:
        def pre(mod, inp, store=got):
            h = mod.n1(inp[0])
            lam = mod.attn.laminar(h)[0] if mod.attn.flags["stream_regularity"] else None
            store.append(mod.attn.allowed_mask(h, lam)[2])
        hooks.append(b.register_forward_pre_hook(pre))
    with torch.no_grad():
        model(x)
    for h in hooks:
        h.remove()
    return got


def set_switches(model, on):
    for b in model.blocks:
        a = b.attn
        if isinstance(a, P.SF2Shift):
            a.shift_on = on
        if isinstance(a, P.SF2QSel):
            a.qsel_on = on; a.sepnorm_on = on


def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    res = {}
    x, y, yaux = batch(100)
    mB, hB = ST.build("B", SEED)
    mB.eval()
    with torch.no_grad():
        oB = mB(x)
    sB = sel_sets(mB, x)
    stB = mB.state_dict()
    for cond in ("a", "b"):
        m, h = ST.build(cond, SEED)
        m.eval()
        st = m.state_dict()
        r = {"frozen_tensors_identical": all(torch.equal(stB[k], st[k]) for k in stB),
             "head_identical": all(torch.equal(p, q) for p, q in zip(hB.state_dict().values(), h.state_dict().values())),
             "added": [k for k in st if k not in stB]}
        set_switches(m, False)
        with torch.no_grad():
            r["switches_off_output_equal"] = torch.equal(m(x), oB)
        r["switches_off_selection_equal"] = all(torch.equal(p, q) for p, q in zip(sel_sets(m, x), sB))
        set_switches(m, True)
        if cond == "a":
            for b in m.blocks:
                b.attn.sepnorm_on = False
        with torch.no_grad():
            r["init_on_output_equal" + ("_sepnorm_off" if cond == "a" else "")] = torch.equal(m(x), oB)
        r["init_on_selection_equal"] = all(torch.equal(p, q) for p, q in zip(sel_sets(m, x), sB))
        if cond == "a":
            for b in m.blocks:
                b.attn.sepnorm_on = True
            with torch.no_grad():
                r["init_full_on_max_abs_logit_diff"] = float((m(x) - oB).abs().max())
        # (3) gradient at init
        m.train()
        cap = {}
        hk = m.nf.register_forward_hook(lambda mod, i, o_: cap.__setitem__("z", o_[:, -1]))
        loss = F.cross_entropy(m(x[:16]), y[:16]) + LAMBDA * F.cross_entropy(h(cap["z"]), yaux[:16])
        loss.backward()
        hk.remove()
        r["grad_norm_added"] = {k: float(dict(m.named_parameters())[k].grad.norm()) for k in r["added"]}
        # (4) accounting
        params = list(m.parameters()) + list(h.parameters())
        opt = torch.optim.AdamW(params, lr=OPT["BASE"]["lr"], weight_decay=0.0, betas=OPT["BASE"]["betas"])
        r["n_params"] = sum(p.numel() for p in params)
        r["n_added"] = sum(dict(m.named_parameters())[k].numel() for k in r["added"])
        r["optimizer"] = [{"n_tensors": len(g["params"]), "lr": g["lr"], "wd": g["weight_decay"], "betas": list(g["betas"])} for g in opt.param_groups]
        # (5) causality with non-zero added parameters
        att = m.blocks[0].attn
        with torch.no_grad():
            for k in r["added"]:
                if k.startswith("blocks.0."):
                    p = dict(m.named_parameters())[k]
                    p.copy_(torch.randn(p.shape, generator=torch.Generator().manual_seed(5)) * 0.1)
            hh = torch.randn(2, G2.T, 64, generator=torch.Generator().manual_seed(6))
            ok = True
            for pnt in (60, 120, 181):
                h2 = hh.clone(); h2[:, pnt:] += torch.randn(2, G2.T - pnt, 64, generator=torch.Generator().manual_seed(pnt))
                ok &= torch.allclose(att(hh)[0][:, :pnt], att(h2)[0][:, :pnt], atol=0, rtol=0)
            r["causal_block0_nonzero_added"] = bool(ok)
        res[cond] = r
        print(cond, {k: v for k, v in r.items() if k != "grad_norm_added"}, r["grad_norm_added"], flush=True)
    res["B"] = {"n_params": sum(p.numel() for p in list(mB.parameters()) + list(hB.parameters()))}
    # (6) timing: 30 steps per condition
    tm = {}
    for cond in ("B", "a", "b"):
        m, h = ST.build(cond, SEED)
        cap = {}
        m.nf.register_forward_hook(lambda mod, i, o_: cap.__setitem__("z", o_[:, -1]))
        params = list(m.parameters()) + list(h.parameters())
        opt = torch.optim.AdamW(params, lr=OPT["BASE"]["lr"], weight_decay=0.0, betas=OPT["BASE"]["betas"])
        xb, yb, ab = batch(16 * 30, f"SF2P-timing-{cond}")
        t0 = time.time()
        for i in range(30):
            sl = slice(16 * i, 16 * i + 16)
            loss = F.cross_entropy(m(xb[sl]), yb[sl]) + LAMBDA * F.cross_entropy(h(cap["z"]), ab[sl])
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step()
        s = (time.time() - t0) / 30
        tm[cond] = {"s_per_step": s, "est_48k_h": s * 48000 / 3600, "rss_mb": round(M1.rss_mb())}
        print("TIME", cond, tm[cond], flush=True)
    res["timing"] = tm
    (OUT / "IMPL_CHECKS.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
