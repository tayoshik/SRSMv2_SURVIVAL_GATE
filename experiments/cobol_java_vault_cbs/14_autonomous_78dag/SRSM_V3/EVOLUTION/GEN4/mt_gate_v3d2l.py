#!/usr/bin/env python3
"""GENERATOR_SHORTCUT_GATE for MT-SUBJ-v3-DIST-2L (H85 card section 2). Reuses mt_gate_v3 probes unchanged with the 2L generator.
Usage (WSL venv): python mt_gate_v3d2l.py CFG    (CFG in D3, D5, v1, null) -> GATE_V3D2L/<CFG>.json (refuses overwrite)
       python mt_gate_v3d2l.py --collect         -> MT_SUBJ_V3D2L_GATE_RESULTS.json"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mt_gate_v3 as B  # noqa: E402
import mt_subj_v3d2l as D  # noqa: E402

GC = B.GC
PARTS = HERE / "GATE_V3D2L"
OUT = HERE / "MT_SUBJ_V3D2L_GATE_RESULTS.json"
B.G = D                                                     # same probes, 2L generator (identical row geometry and helpers)
B.OUT = None
CELLS = ["D3", "D5"]


def gen(cfg, split):
    rng = random.Random(f"MTv3d2l-GATE-{cfg}-{split}")
    return [D.example_v3(rng, cfg) for _ in range(B.N)]


def one(cfg):
    PARTS.mkdir(exist_ok=True)
    p = PARTS / f"{cfg}.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    if cfg == "v1":
        r = B.run("v1", B.gen_v1("fit"), B.gen_v1("eval"))
    elif cfg == "null":
        ev = gen("D5", "eval")
        yp = [e[1] for e in ev]
        random.Random("gate-null").shuffle(yp)
        r = B.run("null", gen("D5", "fit"), ev, np.array(yp))
    else:
        assert cfg in CELLS
        r = B.run(cfg, gen(cfg, "fit"), gen(cfg, "eval"))
    p.write_text(json.dumps(r, indent=1) + "\n")


def collect():
    if OUT.exists():
        raise SystemExit("STOP: exists")
    v = {c: json.loads((PARTS / f"{c}.json").read_text()) for c in CELLS + ["v1", "null"]}
    cfgs = {c: v[c] for c in CELLS}
    pc = v["v1"]
    via = any(f[0] == "R_COUNT" for f in pc["failing"])
    oracle_ok = all(c["oracle_acc"] == 1.0 for c in cfgs.values()) and pc["oracle_acc"] == 1.0
    ctrl = via and v["null"]["PASS"] and oracle_ok and not pc["PASS"]
    blocked = [c for c, r in cfgs.items() if not r["PASS"]]
    res = {"card": "GEN4/H85_TWO_LETTER_CARD.md", "threshold": GC.THRESHOLD, "N": B.N,
           "hashes": {f: GC.file_sha256(HERE / f) for f in ("mt_subj_v3.py", "mt_subj_v3d.py", "mt_subj_v3d2l.py", "test_mt_subj_v3d_invariants.py",
                                                         "test_mt_subj_v3d2l_invariants.py", "mt_gate_v3.py", "mt_gate_v3d2l.py")}
           | {"gate_core.py": GC.file_sha256(HERE.parent / "BENCH_GATE" / "gate_core.py")},
           "controls": {"POSITIVE_CONTROL_v1": pc, "POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT": via, "NULL_LABEL": v["null"]},
           "configs": cfgs, "oracle_all_1.0": oracle_ok, "blocked_configs": blocked,
           "verdict": "IMPLEMENTATION_BUG_GATE_CONTROL_FAILED" if not ctrl else "ALL_PASS" if not blocked else "SOME_BLOCKED"}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(res["verdict"], blocked)


if __name__ == "__main__":
    collect() if sys.argv[1] == "--collect" else one(sys.argv[1])
