#!/usr/bin/env python3
"""SG03 — T22 peak-memory attribution (diagnostic; one fresh process per call).

Usage: python sg03_memory.py ROLE VARIANT   (VARIANT: original | forced_laminar)
Runs the 6 validation length-quantile probes in increasing length (no labels read), and
reports VmRSS / ru_maxrss after model load and after each forward, plus parameter bytes and
the theoretical size of one [1,H,T,T] fp32 attention tensor at each length.
"""
import json
import resource
import sys

from sg02_sg03_profile import load, rss_mb, run, torch  # noqa: E402

role, variant = sys.argv[1], sys.argv[2]
ent, model, cfg, tok, probes = load(role)
rec = {"role": role, "variant": variant, "param_MB": sum(p.numel() * p.element_size() for p in model.parameters()) / 2**20,
       "rss_after_load_MB": rss_mb(), "peak_after_load_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
       "probes": []}
if variant == "forced_laminar":
    for b in model.structured.model.blocks:
        rg = b.attention.regularity
        rg.forward = lambda h: (h.new_zeros(h.shape[0], h.shape[1]), torch.ones(h.shape[0], h.shape[1], dtype=torch.bool), None)
for pr in probes:
    T = len(tok.encode(pr["rendered_input"]))
    run(model, tok, pr["rendered_input"])
    rec["probes"].append({"T": T, "rss_MB": rss_mb(), "peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                          "one_HxTxT_fp32_MB": cfg.n_heads * T * T * 4 / 2**20})
print(json.dumps(rec))
