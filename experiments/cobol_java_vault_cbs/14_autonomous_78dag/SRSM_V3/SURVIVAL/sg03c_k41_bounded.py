#!/usr/bin/env python3
"""SG03c — K41 bias cache: exact bounded variant (candidate SEMANTICS_PRESERVING optimization).

Original K41ScalingBias.precompute_bias caches one [1,1,T,T] bias per distinct T, unbounded.
Bounded variant: keep ONE bias at the largest T seen and return its leading [T,T] slice
(the bias depends only on |i-j|, so the slice is element-wise identical).
Checks on the first N validation examples (no labels read): decision logits bitwise equal
to the original, the bias tensors themselves bitwise equal, and RSS growth.
Usage: python sg03c_k41_bounded.py N
"""
import gc
import json
import sys

import torch  # noqa: F401
from sg02_sg03_profile import load, rss_mb, run, torch  # noqa: E402,F811
import h_dom22_common as c  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

n = int(sys.argv[1])
_, orig, cfg, tok, _ = load("S_star")
_, opt, _, _, _ = load("S_star")


def bounded(self, T, device, dtype, _orig=type(opt.structured.model.blocks[0].attention.k41).precompute_bias):
    big = getattr(self, "_bounded_bias", None)
    if big is None or big.shape[-1] < T or big.dtype != dtype or big.device != torch.device(device):
        self._cache = {}
        big = _orig(self, T, device, dtype)
        self._cache = {}
        self._bounded_bias = big
    return big[:, :, :T, :T]


for b in opt.structured.model.blocks:
    k = b.attention.k41
    k.precompute_bias = bounded.__get__(k)
recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
val = [r for r in recs if r.get("split") == "validation" and len(r["rendered_input"]) <= MAX_LEN][:n]
same, max_abs, bias_same = 0, 0.0, True
k_orig = orig.structured.model.blocks[0].attention.k41
k_opt = opt.structured.model.blocks[0].attention.k41
for r in val:
    a, _ = run(orig, tok, r["rendered_input"])
    b, _ = run(opt, tok, r["rendered_input"])
    same += int(torch.equal(a["safety_logits"], b["safety_logits"]))
    max_abs = max(max_abs, float((a["safety_logits"] - b["safety_logits"]).abs().max()))
    T = len(tok.encode(r["rendered_input"]))
    bias_same &= torch.equal(k_orig._cache[(T, "cpu", "torch.float32")], k_opt.precompute_bias(T, "cpu", torch.float32))
gc.collect()
cache_orig = sum(sum(t.numel() * t.element_size() for t in b.attention.k41._cache.values()) for b in orig.structured.model.blocks)
cache_opt = sum(b.attention.k41._bounded_bias.numel() * 4 for b in opt.structured.model.blocks)
print(json.dumps({"n": len(val), "decision_logits_bitwise_identical": f"{same}/{len(val)}", "max_abs_logit_diff": max_abs,
                  "bias_tensors_bitwise_identical": bias_same, "k41_cache_MB_original_after_n": cache_orig / 2**20,
                  "k41_cache_MB_bounded": cache_opt / 2**20}))
