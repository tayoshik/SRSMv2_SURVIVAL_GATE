#!/usr/bin/env python3
"""SF2 C1 implementation checks (GEN4/SF2_C1_CARD.md section 5), before any training run. Inputs from RNG 'SF2C1-impl-check'
(no evaluation items). (1) initial state bit-identical to condition (b) of the SF2 port (same seed); (2) unified_on off -> output
equal to (b) exactly, selection equal to frozen SF2; (3) unified softmax: rows sum to 1 on the allowed set and are 0 outside;
(4) one backward at init: gradient norms, far_gate / mix receive no gradient; (5) causality of block 0 with a non-zero shift;
(6) oracle hook selects the forced positions; (7) timing: 30 training steps -> 48k estimate, RSS.
Usage (WSL venv): python sf2c1_checks.py -> RESULTS_SF2C1/IMPL_CHECKS.json (refuses overwrite)"""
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
import sf2c1_train as CT  # noqa: E402
import sf2p_train as ST  # noqa: E402
import sf2p_checks as PC  # noqa: E402
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

OUT = HERE / "RESULTS_SF2C1"
SEED = 40


def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    p = OUT / "IMPL_CHECKS.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    x, y, yaux = PC.batch(100, "SF2C1-impl-check")
    r = {}
    mb, hb = ST.build("b", SEED)
    m, h = CT.build(SEED)
    sb, sm = mb.state_dict(), m.state_dict()
    r["init_state_equal_to_b"] = sorted(sb) == sorted(sm) and all(torch.equal(sb[k], sm[k]) for k in sb)
    r["head_equal_to_b"] = all(torch.equal(a, b) for a, b in zip(hb.state_dict().values(), h.state_dict().values()))
    mb.eval(); m.eval()
    mB, _ = ST.build("B", SEED)
    mB.eval()
    for b in m.blocks:
        b.attn.unified_on = False
    with torch.no_grad():
        r["unified_off_output_equal_to_b"] = torch.equal(m(x), mb(x))
    r["selection_equal_to_frozen"] = all(torch.equal(a, b) for a, b in zip(PC.sel_sets(m, x), PC.sel_sets(mB, x)))
    for b in m.blocks:
        b.attn.unified_on = True
    # (3) unified softmax on a captured block-0 call
    att = m.blocks[0].attn
    with torch.no_grad():
        hh = m.blocks[0].n1(m.emb(x[:4]) + m.pos(torch.arange(G2.T)))
        lam = att.laminar(hh)[0]
        mask, bias, far = att.allowed_mask(hh, lam)
        sc = torch.randn(4, att.n_heads, G2.T, G2.T, generator=torch.Generator().manual_seed(3)) + bias
        w = att.normalize(sc, mask, far)
    r["softmax_rows_sum_1"] = bool(torch.allclose(w.sum(-1), torch.ones(()), atol=1e-5))
    r["softmax_zero_outside_mask"] = bool((w.masked_fill(mask, 0) == 0).all())
    r["far_selected_per_row_182"] = int(far[0, 0, -1].sum())
    # (4) gradient at init
    m.train()
    cap = {}
    hk = m.nf.register_forward_hook(lambda mod, i, o_: cap.__setitem__("z", o_[:, -1]))
    loss = F.cross_entropy(m(x[:16]), y[:16]) + LAMBDA * F.cross_entropy(h(cap["z"]), yaux[:16])
    loss.backward()
    hk.remove()
    gn = {n: (None if q.grad is None else float(q.grad.norm())) for n, q in m.named_parameters()
          if any(k in n for k in ("shift", "salience", "far_gate", "mix", "q_proj"))}
    r["grad_norm"] = gn
    r["far_gate_mix_no_grad"] = all(v is None for n, v in gn.items() if "far_gate" in n or ".mix" in n)
    params = list(m.parameters()) + list(h.parameters())
    r["n_params"] = sum(q.numel() for q in params)
    # (5) causality, block 0, non-zero shift
    with torch.no_grad():
        att.shift.weight.copy_(torch.randn(att.shift.weight.shape, generator=torch.Generator().manual_seed(5)) * 0.1)
        hh = torch.randn(2, G2.T, 64, generator=torch.Generator().manual_seed(6))
        ok = True
        for pnt in (60, 120, 181):
            h2 = hh.clone(); h2[:, pnt:] += torch.randn(2, G2.T - pnt, 64, generator=torch.Generator().manual_seed(pnt))
            ok &= torch.equal(att(hh)[0][:, :pnt], att(h2)[0][:, :pnt])
        r["causal_block0_nonzero_shift"] = bool(ok)
        # (6) oracle hook
        fm = torch.zeros(2, G2.T, dtype=torch.bool)
        fm[:, [62, 63, 64]] = True
        att.force = fm
        sel = att.allowed_mask(hh, att.laminar(hh)[0])[2]
        att.force = None
        r["force_selects_forced"] = bool(sel[:, 0, -1, [62, 63, 64]].all())
    print({k: v for k, v in r.items() if k != "grad_norm"}, flush=True)
    # (7) timing
    m, h = CT.build(SEED)
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o_: cap.__setitem__("z", o_[:, -1]))
    params = list(m.parameters()) + list(h.parameters())
    opt = torch.optim.AdamW(params, lr=OPT["BASE"]["lr"], weight_decay=0.0, betas=OPT["BASE"]["betas"])
    xb, yb, ab = PC.batch(16 * 30, "SF2C1-timing")
    t0 = time.time()
    for i in range(30):
        sl = slice(16 * i, 16 * i + 16)
        loss = F.cross_entropy(m(xb[sl]), yb[sl]) + LAMBDA * F.cross_entropy(h(cap["z"]), ab[sl])
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step()
    s = (time.time() - t0) / 30
    r["timing"] = {"s_per_step": s, "est_48k_h": s * 48000 / 3600, "rss_mb": round(M1.rss_mb())}
    print("TIME", r["timing"], flush=True)
    keys = ["init_state_equal_to_b", "head_equal_to_b", "unified_off_output_equal_to_b", "selection_equal_to_frozen",
            "softmax_rows_sum_1", "softmax_zero_outside_mask", "far_gate_mix_no_grad", "causal_block0_nonzero_shift", "force_selects_forced"]
    r["ALL_PASS"] = all(r[k] for k in keys) and r["far_selected_per_row_182"] == 16
    p.write_text(json.dumps(r, indent=1) + "\n")
    print("ALL_PASS", r["ALL_PASS"])


if __name__ == "__main__":
    main()
