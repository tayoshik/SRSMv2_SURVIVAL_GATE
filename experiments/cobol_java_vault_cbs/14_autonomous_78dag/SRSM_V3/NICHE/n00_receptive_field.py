#!/usr/bin/env python3
"""N00 — effective receptive field at the decision position (diagnostic; validation inputs, no labels).
For each frozen champion (seed 20260927): replace the character at distance d before the last
position with a different vocabulary character and check whether the decision logits change
(|diff| > 1e-6). Reports, per d, the fraction of probes whose decision is affected.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "SURVIVAL"))
from sg02_sg03_profile import load, torch  # noqa: E402  (process-local GIT_DIR + import binding)
import h_dom22_common as c  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

DISTS = [5, 10, 20, 40, 55, 60, 61, 62, 64, 70, 80, 100, 120, 150, 200, 300, 500, 800]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 24
out = {"artifact": "N00_RECEPTIVE_FIELD", "distances": DISTS, "roles": {}}
for role in ("T_star", "S_star"):
    ent, model, cfg, tok, _ = load(role)
    recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    val = sorted((r for r in recs if r.get("split") == "validation" and 900 <= len(r["rendered_input"]) <= MAX_LEN),
                 key=lambda r: r["example_id"])[:N]
    chars = sorted(set("".join(r["rendered_input"] for r in val)))
    frac = {}
    for d in DISTS:
        hit = 0
        for r in val:
            ids = tok.encode(r["rendered_input"])
            pos = len(ids) - 1 - d
            if pos < 0:
                continue
            ids2 = list(ids)
            alt = tok.encode("Q" if r["rendered_input"][pos] != "Q" else "Z")[0]
            ids2[pos] = alt
            with torch.no_grad():
                a, _ = model(torch.tensor([ids]), len(ids) - 1)
                b, _ = model(torch.tensor([ids2]), len(ids2) - 1)
            hit += int(float((a["safety_logits"] - b["safety_logits"]).abs().max()) > 1e-6)
        frac[d] = hit / len(val)
        print(role, d, frac[d], flush=True)
    out["roles"][role] = {"cell": ent["cell_id"], "n_probes": len(val), "fraction_decisions_affected": frac}
(HERE / "N00_RECEPTIVE_FIELD.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
