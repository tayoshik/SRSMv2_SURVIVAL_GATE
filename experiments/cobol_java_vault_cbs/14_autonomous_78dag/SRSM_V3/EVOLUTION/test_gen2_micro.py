#!/usr/bin/env python3
"""Micro tests for gen-2 code: sparsemax definition, causality, gradient flow."""
import json
import sys

import torch

from ev_gen2 import GEN2, SF2Attention, sparsemax

ok_all = True


def rep(n, ok, **kw):
    global ok_all
    ok_all &= bool(ok)
    print(json.dumps({"test": n, "pass": bool(ok), **kw}))


z = torch.tensor([[1.0, 0.5, -1.0, 3.0]]); m = torch.tensor([[True, True, True, False]])
p = sparsemax(z, m)
rep("S1_sparsemax_known", torch.allclose(p, torch.tensor([[0.75, 0.25, 0.0, 0.0]])), p=p.tolist())
zz = torch.randn(64, 37); mm = torch.rand(64, 37) > 0.3; mm[:, 0] = True
pp = sparsemax(zz, mm)
rep("S2_simplex", bool(torch.allclose(pp.sum(-1), torch.ones(64), atol=1e-5) and (pp >= 0).all() and (pp[~mm] == 0).all()))
# projection property: sparsemax(z) = argmin ||p - z||^2 on the simplex -> compare with a brute-force check on support
zr = torch.randn(1, 6); pr = sparsemax(zr, torch.ones(1, 6, dtype=torch.bool)); s = pr > 0
tau = (zr[s].sum() - 1) / s.sum()
rep("S3_threshold_consistent", bool(torch.allclose(pr[s], zr[s] - tau, atol=1e-5) and (zr[~s] <= tau + 1e-6).all()))
for name, cls in GEN2.items():
    torch.manual_seed(0)
    a = cls(256, 4, window=16, topk=16, dropout=0.0)
    for prm in a.parameters():
        prm.data.add_(0.02 * torch.randn_like(prm))
    a.eval()
    x = torch.randn(1, 120, 256); x2 = x.clone(); x2[:, 71:] += 5.0
    with torch.no_grad():
        leak = float((a(x)[0][:, :71] - a(x2)[0][:, :71]).abs().max())
    rep(f"C_causality_{name}", leak < 1e-5, max_leak=leak)
    a.train(); a.zero_grad()
    a(x)[0].pow(2).mean().backward()
    rep(f"G_grad_qk_{name}", float(a.q_proj.weight.grad.norm()) > 0 and float(a.k_proj.weight.grad.norm()) > 0)
print("GEN2_MICRO_OK" if ok_all else "GEN2_MICRO_FAIL")
sys.exit(0 if ok_all else 1)
