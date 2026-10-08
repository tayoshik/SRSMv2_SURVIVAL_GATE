#!/usr/bin/env python3
"""N00b — S* far-influence channel: fine distance sweep with logit-change magnitude and the
absolute position of the edit (diagnostic; validation inputs, no labels). Also records, per edit,
whether any layer's is_laminar vector changed at the decision position's attention window."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "SURVIVAL"))
from sg02_sg03_profile import load, torch  # noqa: E402
import h_dom22_common as c  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

N = int(sys.argv[1])
ent, model, cfg, tok, _ = load("S_star")
recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
val = sorted((r for r in recs if r.get("split") == "validation" and 900 <= len(r["rendered_input"]) <= MAX_LEN),
             key=lambda r: r["example_id"])[:N]
regs = [b.attention.regularity for b in model.structured.model.blocks]
cap = {}
hs = [rg.register_forward_hook(lambda m, i, o, k=k: cap.__setitem__(k, o[1].clone())) for k, rg in enumerate(regs)]
rows = []
for r in val:
    ids = tok.encode(r["rendered_input"])
    T = len(ids)
    with torch.no_grad():
        a, _ = model(torch.tensor([ids]), T - 1)
    lam_a = {k: v.clone() for k, v in cap.items()}
    for pos in sorted({0, 3, 4, 8, 16, 32, 64, 100, 200, 300, 400, 500, 600, 700, 800, T - 300, T - 100, T - 60}):
        if not 0 <= pos < T - 1:
            continue
        ids2 = list(ids)
        ids2[pos] = tok.encode("Q" if r["rendered_input"][pos] != "Q" else "Z")[0]
        with torch.no_grad():
            b, _ = model(torch.tensor([ids2]), T - 1)
        flips = {k: int((lam_a[k] != cap[k]).sum()) for k in cap}
        flips_tail = {k: int((lam_a[k][0, -60:] != cap[k][0, -60:]).sum()) for k in cap}
        rows.append({"example": r["example_id"], "T": T, "pos": pos, "dist_from_end": T - 1 - pos,
                     "max_abs_dlogit": float((a["safety_logits"] - b["safety_logits"]).abs().max()),
                     "laminar_flips_by_layer": flips, "laminar_flips_in_last60_by_layer": flips_tail})
        print(json.dumps(rows[-1]), flush=True)
(HERE / "N00B_FAR_CHANNEL.json").write_text(json.dumps({"artifact": "N00B_FAR_CHANNEL", "rows": rows}, indent=1) + "\n",
                                           encoding="utf-8")
