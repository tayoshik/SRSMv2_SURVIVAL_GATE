#!/usr/bin/env python3
"""H80 updates vs repetition (GEN4/H80_UPDATES_REPETITION_CARD.md). ld_h81.py unchanged (H81 training stream, 24,000 updates), with 262,144 items.
Usage (WSL venv): python ld_h80.py CELL SEED -> GEN4/RESULTS_H80/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, train fingerprint)"""
import ld_h81 as D

T = D.T
assert T.STEPS == 24000 and T.N_TRAIN == 131072
T.N_TRAIN = 262144
T.RES = T.HERE / "RESULTS_H80"

if __name__ == "__main__":
    T.main()
