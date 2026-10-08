#!/usr/bin/env python3
"""N00c — trace where a far edit (EX-000793 pos 500) first reaches the decision region."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "SURVIVAL"))
from sg02_sg03_profile import load, torch  # noqa: E402
import h_dom22_common as c  # noqa: E402

ent, model, cfg, tok, _ = load("S_star")
recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
r = next(x for x in recs if x["example_id"] == "EX-000793")
ids = tok.encode(r["rendered_input"]); T = len(ids)
ids2 = list(ids); ids2[500] = tok.encode("Q" if r["rendered_input"][500] != "Q" else "Z")[0]
cap = {}
def hook(name):
    def f(m, i, o):
        cap.setdefault(name, []).append((o[0] if isinstance(o, tuple) else o).detach().clone())
    return f
for li, b in enumerate(model.structured.model.blocks):
    a = b.attention
    b.register_forward_hook(hook(f"L{li}.block_out"))
    a.register_forward_hook(hook(f"L{li}.attn_out"))
    a.renewal.register_forward_hook(hook(f"L{li}.renewal_mask"))
    a.regularity.register_forward_hook(lambda m, i, o, li=li: cap.setdefault(f"L{li}.is_laminar", []).append(o[1].clone()))
with torch.no_grad():
    model(torch.tensor([ids]), T - 1); model(torch.tensor([ids2]), T - 1)
for name, (x, y) in cap.items():
    if x.dtype == torch.bool:
        d = (x != y)
        if d.ndim == 4:
            rows = d[0, 0].any(dim=-1).nonzero().flatten().tolist()
            print(f"{name:18s} changed mask rows: n={len(rows)} min={min(rows) if rows else None} max={max(rows) if rows else None}")
        else:
            idx = d[0].nonzero().flatten().tolist(); print(f"{name:18s} flipped positions: {idx}")
    else:
        d = (x - y).abs()
        if d.ndim == 3:
            per = d[0].amax(dim=-1); nz = (per > 0).nonzero().flatten().tolist()
            print(f"{name:18s} positions changed: n={len(nz)} range=[{min(nz) if nz else None},{max(nz) if nz else None}] last60_max={float(per[-60:].max()):.2e}")
