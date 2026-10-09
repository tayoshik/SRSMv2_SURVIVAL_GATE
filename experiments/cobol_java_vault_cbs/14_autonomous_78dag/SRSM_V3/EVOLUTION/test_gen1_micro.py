#!/usr/bin/env python3
"""EV08 micro-falsification for generation-1 candidates (no data, no training).
  T1 CAND-001 computes SF2's function (max abs diff <= 1e-4, float32, eval mode) for several T
  T2 CAND-002/003/004 equal SF2 exactly at initialisation (single-cause, zero-init new paths)
  T3 causality: perturbing positions > i never changes outputs <= i (all candidates)
  T4 gradient reaches every new parameter (after one perturbation of the zero-init output path)
Prints one JSON line per test and MICRO_OK / MICRO_FAIL.
"""
import json
import sys

import torch

from ev_candidates import CANDIDATES, SF2Attention

D, H = 256, 4
ok_all = True


def report(name, ok, **kw):
    global ok_all
    ok_all &= bool(ok)
    print(json.dumps({"test": name, "pass": bool(ok), **kw}))


def pair(cls, seed=0):
    torch.manual_seed(seed)
    ref = SF2Attention(D, H, window=16, topk=16, dropout=0.0)
    cand = cls(D, H, window=16, topk=16, dropout=0.0)
    missing = cand.load_state_dict(ref.state_dict(), strict=False)
    ref.eval(); cand.eval()
    return ref, cand, missing


torch.manual_seed(1)
for T in (40, 200, 700, 1443):
    ref, cand, _ = pair(CANDIDATES["CAND_SF2_001"])
    # train-like salience scale so top-k selection is non-trivial
    torch.nn.init.normal_(ref.salience.weight, std=0.5); cand.salience.weight.data.copy_(ref.salience.weight.data)
    h = torch.randn(1, T, D)
    with torch.no_grad():
        a, _ = ref(h); b, _ = cand(h)
    d = float((a - b).abs().max())
    report(f"T1_streaming_equivalence_T{T}", d <= 1e-4, max_abs_diff=d)

h = torch.randn(1, 300, D)
for name in ("CAND_SF2_002", "CAND_SF2_003", "CAND_SF2_004"):
    ref, cand, missing = pair(CANDIDATES[name])
    with torch.no_grad():
        a, _ = ref(h); b, _ = cand(h)
    report(f"T2_init_equivalence_{name}", float((a - b).abs().max()) == 0.0, new_params=missing.missing_keys,
           max_abs_diff=float((a - b).abs().max()))

for name, cls in CANDIDATES.items():
    _, cand, _ = pair(cls)
    for p in cand.parameters():  # move off the zero-init so every path is live
        p.data.add_(0.02 * torch.randn_like(p))
    x = torch.randn(1, 120, D)
    i = 70
    x2 = x.clone(); x2[:, i + 1:] += 5.0
    with torch.no_grad():
        o1, _ = cand(x); o2, _ = cand(x2)
    report(f"T3_causality_{name}", float((o1[:, :i + 1] - o2[:, :i + 1]).abs().max()) < 1e-5,
           max_leak=float((o1[:, :i + 1] - o2[:, :i + 1]).abs().max()))
    cand.train()
    out, _ = cand(x)
    out.pow(2).mean().backward()
    new = [n for n in dict(cand.named_parameters()) if n not in dict(SF2Attention(D, H).named_parameters())]
    g = {n: float(dict(cand.named_parameters())[n].grad.abs().sum()) if dict(cand.named_parameters())[n].grad is not None else 0.0 for n in new}
    report(f"T4_gradient_new_params_{name}", all(v > 0 for v in g.values()), grads=g)

print("MICRO_OK" if ok_all else "MICRO_FAIL")
sys.exit(0 if ok_all else 1)
