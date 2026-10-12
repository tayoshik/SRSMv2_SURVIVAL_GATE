#!/usr/bin/env python3
"""Micro-falsification of the N2 mechanism arms (no data, no training):
  D  design: 8 arms, 2^(4-1) Res IV (M4 = M1 M2 M3), balanced, T_GLOBAL included
  E  every arm == FixedWindowCausalAttention(window = MAX_LEN+1) exactly at initialisation
  C  causality after random perturbation of all parameters
  G  gradient reaches every mechanism parameter (after moving off zero-init)
"""
import itertools
import json
import sys

import torch

from n2_mech_attention import FLAGS, FixedWindowCausalAttention, MechAttention, design

D_MODEL, H, WIN = 256, 4, 1501
ok_all = True


def rep(name, ok, **kw):
    global ok_all
    ok_all &= bool(ok)
    print(json.dumps({"test": name, "pass": bool(ok), **kw}))


arms = design()
cols = {f: [2 * a[f] - 1 for a in arms] for f in FLAGS}
orth = all(sum(x * y for x, y in zip(cols[f], cols[g])) == 0 for f, g in itertools.combinations(FLAGS, 2))
two_alias_main = any(tuple(x * y for x, y in zip(cols[f], cols[g])) in {tuple(cols[m]) for m in FLAGS}
                     for f, g in itertools.combinations(FLAGS, 2))
rep("D_design", len(arms) == 8 and orth and not two_alias_main and arms[0]["arm"] == "TG"
    and all(sum(cols[f]) == 0 for f in FLAGS), arms=[a["arm"] for a in arms])

x = torch.randn(1, 200, D_MODEL)
for a in arms:
    torch.manual_seed(0)
    ref = FixedWindowCausalAttention(d_model=D_MODEL, n_heads=H, window_size=WIN, dropout=0.0)
    m = MechAttention(D_MODEL, H, WIN, dropout=0.0, **{f: a[f] for f in FLAGS})
    m.load_state_dict(ref.state_dict(), strict=False)
    ref.eval(); m.eval()
    with torch.no_grad():
        d = float((ref(x)[0] - m(x)[0]).abs().max())
    rep(f"E_init_equals_T_GLOBAL_{a['arm']}", d == 0.0, max_abs_diff=d)
    base = set(dict(ref.named_parameters()))
    for p in m.parameters():
        p.data.add_(0.02 * torch.randn_like(p))
    x2 = x.clone(); x2[:, 121:] += 5.0
    with torch.no_grad():
        leak = float((m(x)[0][:, :121] - m(x2)[0][:, :121]).abs().max())
    rep(f"C_causality_{a['arm']}", leak < 1e-5, max_leak=leak)
    m.train()
    m(x)[0].pow(2).mean().backward()
    g = {n: float(p.grad.abs().sum()) for n, p in m.named_parameters() if n not in base}
    rep(f"G_gradient_{a['arm']}", all(v > 0 for v in g.values()), grads=g)

print("N2_MICRO_OK" if ok_all else "N2_MICRO_FAIL")
sys.exit(0 if ok_all else 1)
