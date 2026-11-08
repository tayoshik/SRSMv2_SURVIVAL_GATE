#!/usr/bin/env python3
"""H88 frozen SF2 on MT-SUBJ-v3-DIST-2L (GEN4/H88_SF2_TWO_LETTER_CARD.md). ld_h68.py, ld_h85.py and mt_subj.py unchanged:
H85 data, recipe and 24,000 updates; mt_subj.Net is replaced in memory so that the "TG" request of ld_h68 / h74_analysis builds "SF2".
Usage (WSL venv): python ld_h88.py D3 SEED -> GEN4/RESULTS_H88/H68_D3_s<SEED>.json (+ .pt, dev logits, train fingerprint)"""
import json
import sys

import ld_h85 as E

T = E.T
M1 = T.M1
assert T.STEPS == 24000 and T.LAMBDA == 1.0 and T.G is E.G2
T.RES = T.HERE / "RESULTS_H88"
ARM = "SF2"
CELL, SEEDS = "D3", [6, 7, 8, 9]
_NET = M1.Net


def net(arm, *a, **kw):
    assert arm == "TG", arm
    return _NET(ARM, *a, **kw)


M1.Net = net

if __name__ == "__main__":
    assert sys.argv[1] == CELL and int(sys.argv[2]) in SEEDS
    gate = json.loads(T.GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["hashes"]["mt_subj_v3d2l.py"] == T.GC.file_sha256(T.HERE / "mt_subj_v3d2l.py"), "2L generator not gated"
    T.main()
