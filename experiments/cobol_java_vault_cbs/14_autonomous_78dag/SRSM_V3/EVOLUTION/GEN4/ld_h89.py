#!/usr/bin/env python3
"""H89 frozen SF2 at 48,000 (GEN4/H89_SF2_48K_CARD.md). ld_h88.py unchanged (SF2 in-memory arm, H85 data and recipe), with 48,000 updates
and the RSS guard raised in memory to 1,800 MB as H88b (mt_subj.py unchanged).
Usage (WSL venv): python ld_h89.py D3 SEED -> GEN4/RESULTS_H89/H68_D3_s<SEED>.json (+ .pt, dev logits, train fingerprint)"""
import json
import sys

import ld_h88 as X

T, M1 = X.T, X.M1
assert T.STEPS == 24000 and M1.RSS_LIMIT_MB == 1400
T.STEPS = 48000
T.RES = T.HERE / "RESULTS_H89"
M1.RSS_LIMIT_MB = 1800

if __name__ == "__main__":
    assert sys.argv[1] == X.CELL and int(sys.argv[2]) in X.SEEDS
    gate = json.loads(T.GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["hashes"]["mt_subj_v3d2l.py"] == T.GC.file_sha256(T.HERE / "mt_subj_v3d2l.py"), "2L generator not gated"
    T.main()
