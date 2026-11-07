#!/usr/bin/env python3
"""H83 H60 OFF control (GEN4/H83_H60_OFF_CARD.md). ld_h81.py unchanged (fresh H81 training items, 24,000 updates), with LAMBDA = 0.
ld_h68.py writes "h60": "ON" in its result json; the sidecar H83_<CELL>_s<SEED>_h60.json records the real setting.
Usage (WSL venv): python ld_h83.py CELL SEED -> GEN4/RESULTS_H83/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, train fingerprint, h60 sidecar)"""
import json
import sys

import ld_h81 as D

T = D.T
assert T.STEPS == 24000 and T.LAMBDA == 1.0
T.LAMBDA = 0.0
T.RES = T.HERE / "RESULTS_H83"

if __name__ == "__main__":
    cell, seed = sys.argv[1], int(sys.argv[2])
    assert cell in D.CELLS and seed in D.SEEDS
    if (T.RES / f"H68_{cell}_s{seed}.json").exists():
        raise SystemExit("STOP: exists")
    T.RES.mkdir(exist_ok=True)
    (T.RES / f"H83_{cell}_s{seed}_h60.json").write_text(json.dumps({"h60": "OFF", "lambda": T.LAMBDA}) + "\n")
    T.main()
