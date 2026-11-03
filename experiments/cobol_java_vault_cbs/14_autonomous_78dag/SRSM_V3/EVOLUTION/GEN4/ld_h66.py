#!/usr/bin/env python3
"""H66 budget test (GEN4/H66_BUDGET_CARD.md): the unchanged ld_h68 trainer with STEPS 24,000 and its own results folder.
Usage (WSL venv): python ld_h66.py CELL SEED -> GEN4/RESULTS_H66/H68_<CELL>_s<SEED>.json (+ .pt, dev logits); refuses to overwrite."""
from __future__ import annotations

import ld_h68 as T

assert T.STEPS == 12000
T.STEPS = 24000
T.RES = T.HERE / "RESULTS_H66"

if __name__ == "__main__":
    T.main()
