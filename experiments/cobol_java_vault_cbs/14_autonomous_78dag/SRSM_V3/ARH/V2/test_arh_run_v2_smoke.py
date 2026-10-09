#!/usr/bin/env python3
"""Smoke test for arh_run_v2 (WSL venv): tiny generated data, MAX_EPOCHS 2, every arm trains/evals."""
import json
import sys
from pathlib import Path

import arh_run_v2 as R
import arh_generator_v2 as G

tmp = Path(sys.argv[1]); tmp.mkdir(parents=True, exist_ok=True)
for split, n in (("train", 30), ("test", 9)):
    rows = G.build("E04", split)[:n]
    (tmp / f"E04_{split}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in rows))
R.MAX_EPOCHS = 2
print("val units in 30 train rows:", sum(R.is_val(e) for e in G.build("E04", "train")[:30]))
for arm in R.A.ARMS:
    for mode in ("train", "eval"):
        sys.argv = ["x", mode, "E04", arm, str(tmp), str(tmp / "out")]
        assert R.main() == 0
print("SMOKE_OK")
