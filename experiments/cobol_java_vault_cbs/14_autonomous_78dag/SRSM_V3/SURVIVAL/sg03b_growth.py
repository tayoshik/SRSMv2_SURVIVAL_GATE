#!/usr/bin/env python3
"""SG03b — RSS growth over sequential forwards (diagnostic). Validation split in corpus file
order (as the T22 memory run iterates the test split), within MAX_LEN, first N examples.
Usage: python sg03b_growth.py ROLE VARIANT N   (VARIANT: original | forced_laminar | no_diagnostics)"""
import gc
import json
import resource
import sys

from sg02_sg03_profile import load, rss_mb, run, torch  # noqa: E402
import h_dom22_common as c  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

role, variant, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
ent, model, cfg, tok, _ = load(role)
recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
val = [r for r in recs if r.get("split") == "validation" and len(r["rendered_input"]) <= MAX_LEN][:n]
for b in model.structured.model.blocks:
    a = b.attention
    if variant == "forced_laminar":
        a.regularity.forward = lambda h: (h.new_zeros(h.shape[0], h.shape[1]), torch.ones(h.shape[0], h.shape[1], dtype=torch.bool), None)
    if variant == "no_diagnostics" and hasattr(a, "_compute_diagnostics"):
        a._compute_diagnostics = lambda *x, **k: {}
curve = []
for i, r in enumerate(val):
    run(model, tok, r["rendered_input"])
    if i % 10 == 9 or i == len(val) - 1:
        gc.collect()
        curve.append([i + 1, round(rss_mb()), round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)])
print(json.dumps({"role": role, "variant": variant, "n": len(val), "max_T": max(len(tok.encode(r["rendered_input"])) for r in val),
                  "curve_[n, rss_MB, peak_MB]": curve}))
