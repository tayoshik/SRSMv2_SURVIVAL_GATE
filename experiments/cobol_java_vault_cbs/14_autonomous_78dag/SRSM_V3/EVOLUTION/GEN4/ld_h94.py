#!/usr/bin/env python3
"""H94 SF2 with far_gate initialised at 0 (GEN4/H94_GATE_INIT_CARD.md). ld_h88.py unchanged (SF2 in-memory arm, H85 data and recipe,
24,000 updates); far_gate is filled after construction (no RNG consumed); dev evaluations also log the far-gate values; RSS guard 1,800 MB.
Usage (WSL venv): python ld_h94.py D3 SEED -> GEN4/RESULTS_H94/H68_D3_s<SEED>.json (+ .pt, dev logits, train fingerprint)
Smoke test: H94_GATE_INIT=-4 H94_STEPS=500 H94_RES=RESULTS_H94_SMOKE python ld_h94.py D3 6  (must reproduce H88 s6 step 500)"""
import json
import os
import sys

import ld_h88 as X

T, M1 = X.T, X.M1
assert T.STEPS == 24000 and M1.RSS_LIMIT_MB == 1400
GATE0 = float(os.environ.get("H94_GATE_INIT", "0.0"))
T.STEPS = int(os.environ.get("H94_STEPS", "24000"))
T.RES = T.HERE / os.environ.get("H94_RES", "RESULTS_H94")
M1.RSS_LIMIT_MB = 1800
_net, _dev = M1.Net, T.dev_eval


def net(arm, *a, **kw):
    m = _net(arm, *a, **kw)
    for b in m.blocks:
        b.attn.far_gate.data.fill_(GATE0)
    return m


def dev_eval(model, data):
    v, L = _dev(model, data)
    v["far_gate"] = [float(b.attn.far_gate) for b in model.blocks]
    return v, L


M1.Net, T.dev_eval = net, dev_eval

if __name__ == "__main__":
    assert sys.argv[1] == X.CELL and int(sys.argv[2]) in X.SEEDS
    gate = json.loads(T.GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["hashes"]["mt_subj_v3d2l.py"] == T.GC.file_sha256(T.HERE / "mt_subj_v3d2l.py"), "2L generator not gated"
    T.main()
