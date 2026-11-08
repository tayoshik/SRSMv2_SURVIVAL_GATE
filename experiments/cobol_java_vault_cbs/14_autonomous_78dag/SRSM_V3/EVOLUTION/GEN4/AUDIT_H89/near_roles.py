"""Per-role dev accuracy (near / far) from saved dev logits; dev items regenerated with metadata (no model forward)."""
import json
import random
import sys
from pathlib import Path

G4 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G4))
import mt_subj_v3d2l as G2  # noqa: E402

out = {}
for cell in ("D3", "D5"):
    first = json.loads((G4 / "RESULTS_H85" / f"H68_{cell}_s6_dev_logits.json").read_text())
    n = len(first["y"])
    rng = random.Random(f"MTv3d2l-dev-{cell}")
    items = [G2.example_v3(rng, cell, with_meta=True) for _ in range(n)]
    ys = [ex[1] for ex, _ in items]
    roles = [m["role"] for _, m in items]
    for tag in ("RESULTS_H85", "RESULTS_H86", "RESULTS_H88"):
        for s in (6, 7, 8, 9, 10):
            f = G4 / tag / f"H68_{cell}_s{s}_dev_logits.json"
            if not f.exists():
                continue
            d = json.loads(f.read_text())
            assert d["y"] == ys, (tag, cell, s, "dev order mismatch")
            pred = [max(range(3), key=lambda k: row[k]) for row in d["logits"]]
            row = {}
            for band in (False, True):
                for r in ("H", "P1", "P2"):
                    idx = [i for i in range(n) if d["far"][i] == band and roles[i] == r]
                    row[f"{'far' if band else 'near'}_{r}"] = (round(sum(pred[i] == ys[i] for i in idx) / len(idx), 3), len(idx))
                idx = [i for i in range(n) if d["far"][i] == band]
                row[f"{'far' if band else 'near'}_all"] = (round(sum(pred[i] == ys[i] for i in idx) / len(idx), 3), len(idx))
            out[f"{tag} {cell} s{s}"] = row
            print(tag, cell, s, {k: v[0] for k, v in row.items()}, "n_near", row["near_all"][1])
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
