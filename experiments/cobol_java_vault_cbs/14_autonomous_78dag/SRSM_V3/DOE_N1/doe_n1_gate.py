#!/usr/bin/env python3
"""DOE-N1 Amendment 2 feasibility gate (frozen before any DOE-N1 model). Absolute T_GLOBAL performance only.
FAIL (DOE_N1_INFEASIBLE_AT_SCALE) if > 10 of 20 cells have primary score < 0.60, or if >= 90% of all T_GLOBAL
predictions are a single class. Usage: python doe_n1_gate.py RESULTS_DIR"""
import collections, json, sys
from pathlib import Path

rows = [json.loads(l) for l in open(Path(sys.argv[1]) / "N1_T_GLOBAL_test_scores.jsonl")]
cells = collections.defaultdict(list)
for r in rows:
    cells[r["cell"]].append(r["pred"] == r["label"])
score = {c: sum(v) / len(v) for c, v in cells.items()}
low = sorted(c for c, s in score.items() if s < 0.60)
top = collections.Counter(r["pred"] for r in rows).most_common(1)[0]
collapsed = top[1] / len(rows) >= 0.90
verdict = "DOE_N1_INFEASIBLE_AT_SCALE" if (len(low) > 10 or collapsed) else "GATE_PASSED"
out = {"artifact": "DOE_N1_FEASIBILITY_GATE", "n_cells": len(score), "cells_below_0.60": low, "n_below": len(low),
       "top_prediction": top[0], "top_prediction_frac": top[1] / len(rows), "constant_output": collapsed,
       "cell_scores": score, "verdict": verdict}
(Path(sys.argv[1]).parent / "FEASIBILITY_GATE.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: out[k] for k in ("n_below", "top_prediction_frac", "verdict")}))
