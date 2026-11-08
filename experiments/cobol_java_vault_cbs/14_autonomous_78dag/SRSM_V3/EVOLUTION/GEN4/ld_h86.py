#!/usr/bin/env python3
"""H86 2L budget extension (GEN4/H86_2L_BUDGET_CARD.md). ld_h85.py unchanged (2L generator, H85 data names), with 48,000 updates.
Usage (WSL venv): python ld_h86.py CELL SEED -> GEN4/RESULTS_H86/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, train fingerprint)"""
import json

import ld_h85 as E

T = E.T
assert T.STEPS == 24000 and T.LAMBDA == 1.0 and T.G is E.G2
T.STEPS = 48000
T.RES = T.HERE / "RESULTS_H86"

if __name__ == "__main__":
    gate = json.loads(T.GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["hashes"]["mt_subj_v3d2l.py"] == T.GC.file_sha256(T.HERE / "mt_subj_v3d2l.py"), "2L generator not gated"
    T.main()
