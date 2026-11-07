#!/usr/bin/env python3
"""H82 transition check (GEN4/H82_TRANSITION_CARD.md). ld_h81.py unchanged (fresh H81 training items), rerun to 36,000 updates.
Usage (WSL venv): python ld_h82.py CELL SEED -> GEN4/RESULTS_H82/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, H81 train fingerprint)"""
import sys

import ld_h81 as D

T = D.T
assert T.STEPS == 24000
T.STEPS = 36000
T.RES = T.HERE / "RESULTS_H82"
RUNS = [("D3", 6), ("D5", 8)]

if __name__ == "__main__":
    assert (sys.argv[1], int(sys.argv[2])) in RUNS
    T.main()
