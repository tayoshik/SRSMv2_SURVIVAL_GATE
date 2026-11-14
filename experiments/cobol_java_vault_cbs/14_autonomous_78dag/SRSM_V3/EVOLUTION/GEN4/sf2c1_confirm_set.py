#!/usr/bin/env python3
"""SF2 C1 card section 6: record the unopened confirmation set (items and seeds) at freeze time. No model is evaluated.
Usage (WSL venv): python sf2c1_confirm_set.py -> RESULTS_SF2C1/CONFIRM_SET.json (refuses overwrite)"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2c1_eval as EV  # noqa: E402


def sha(r):
    return hashlib.sha256(json.dumps([e[0] for e in r]).encode()).hexdigest()


def toks(r):
    return {" ".join(e[0][0]) for e in r}


p = HERE / "RESULTS_SF2C1" / "CONFIRM_SET.json"
if p.exists():
    raise SystemExit("STOP: exists")
cf, cn = EV.items("MTv3d2l-SF2C1-confirm-eval")
df, dn = EV.items("MTv3d2l-SF2C1-dev-eval")
rec = {"confirm_items_rng": "MTv3d2l-SF2C1-confirm-eval", "n_far": len(cf), "n_near": len(cn), "sha256_far": sha(cf), "sha256_near": sha(cn),
       "confirm_seeds": [50, 51, 52, 53], "dev_items_rng": "MTv3d2l-SF2C1-dev-eval", "sha256_dev_far": sha(df), "sha256_dev_near": sha(dn),
       "token_overlap_confirm_dev_far": len(toks(cf) & toks(df)), "opened": False}
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(rec, indent=1) + "\n")
print(rec)
