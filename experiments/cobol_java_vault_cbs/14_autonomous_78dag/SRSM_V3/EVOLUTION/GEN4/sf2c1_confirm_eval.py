#!/usr/bin/env python3
"""SF2 C1 confirmation evaluation (GEN4/SF2_C1_CONFIRM_CARD.md). Fail-closed: nothing is computed or written unless the marker
CONF_FROZEN exists, all 4 runs (seeds 50-53) are complete (final file cond c1, seed, 48,000 steps; 'done' line), the output
directory has no case-insensitive collision, and the regenerated confirmation items match the sha256 recorded at the C1 freeze
(RESULTS_SF2C1/CONFIRM_SET.json).
Primary: L1 addendum-A FAR_PASS per seed on the confirmation set; k / 4; label CONFIRMED (k >= 3), SEED_DEPENDENT (1-2), NOT_CONFIRMED (0).
Secondary (registered, does not change the label): the E0 battery (e0_battery.contexts / variants / metrics, frozen E0 thresholds) on
all 4 models; E0_ALL_PASSING = every FAR_PASS model has E0_PASS.
Usage (WSL venv): python sf2c1_confirm_eval.py OUTDIR -> OUTDIR/SF2C1_CONFIRM_EVAL.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2c1_train as CT  # noqa: E402
import sf2c1_eval as EV  # noqa: E402
import h95_diag as X  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402
import e0_battery as E  # noqa: E402

SEEDS = [50, 51, 52, 53]


def gate(out):
    if not (out / "CONF_FROZEN").exists():
        raise SystemExit("STOP: confirmation card not frozen (marker missing)")
    low = [f.name.lower() for f in out.iterdir()]
    if len(set(low)) != len(low):
        raise SystemExit("STOP: case-insensitive file-name collision in " + str(out))
    done = [json.loads(l) for l in (out / "run.log").read_text().splitlines() if '"done"' in l]
    man = {}
    for s in SEEDS:
        t = f"SF2C1_s{s}"
        f = out / f"{t}.pt"
        if not f.exists():
            raise SystemExit(f"STOP: missing {f.name}")
        st = torch.load(f, map_location="cpu", weights_only=False)
        if not (st["cond"] == CT.COND and st["seed"] == s and st["steps"] == 48000):
            raise SystemExit(f"STOP: manifest mismatch {f.name}")
        if not any(d["tag"] == t and d["steps"] == 48000 for d in done):
            raise SystemExit(f"STOP: no done line for {t}")
        man[t] = hashlib.sha256(f.read_bytes()).hexdigest()
    return man


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    man = gate(out)
    p = out / "SF2C1_CONFIRM_EVAL.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    rec = json.loads((HERE / "RESULTS_SF2C1" / "CONFIRM_SET.json").read_text())
    rf, rn = EV.items(rec["confirm_items_rng"])
    sha = lambda r: hashlib.sha256(json.dumps([e[0] for e in r]).encode()).hexdigest()  # noqa: E731
    if sha(rf) != rec["sha256_far"] or sha(rn) != rec["sha256_near"]:
        raise SystemExit("STOP: confirmation items do not match the recorded sha256")
    far, near = X.items(rf), X.items(rn)
    res, t0 = {"card": "GEN4/SF2_C1_CONFIRM_CARD.md", "manifest_sha256": man, "items_sha256_verified": True, "runs": {}}, time.time()
    models = {}
    for s in SEEDS:
        m = CT.load(out / f"SF2C1_s{s}.pt", s)
        models[s] = m
        fn = LH.model_fn(m)
        r = {"far": CA.one(fn, far, f"sf2c1c-far-{s}"), "near": CA.one(fn, near, f"sf2c1c-near-{s}")}
        r["checks"] = CA.far_checks(r["far"])
        r["NEAR_COLLAPSE"] = r["near"]["min_q_C_m"]["lo"] < CA.NEAR_COLLAPSE
        res["runs"][f"s{s}"] = r
        print("RUN", s, r["checks"], round(r["far"]["min_q_C_m"]["point"], 3), round(time.time() - t0), flush=True)
    k = sum(res["runs"][f"s{s}"]["checks"]["FAR_PASS"] for s in SEEDS)
    res["k"] = k
    res["label"] = "CONFIRMED" if k >= 3 else ("SEED_DEPENDENT" if k >= 1 else "NOT_CONFIRMED")
    print("LABEL", res["label"], k, flush=True)
    # secondary: E0 battery with the frozen E0 thresholds
    cf, cn = E.contexts()
    sets = {"far": (E.variants(cf), E.N_FAR), "near": (E.variants(cn), E.N_NEAR)}
    e0 = {}
    for s, m in models.items():
        e0[f"s{s}"] = {}
        for band, (recs, n) in sets.items():
            L = X.logits_for(m, [{"toks": x["toks"], "oracle": []} for x in recs], "orig")
            e0[f"s{s}"][band] = E.metrics(recs, L.argmax(-1).tolist(), n, f"sf2c1c-e0-{s}-{band}")
        print("E0", s, e0[f"s{s}"]["far"]["checks"], flush=True)
    res["e0"] = e0
    res["e0_thresholds"] = E.TH
    passing = [s for s in SEEDS if res["runs"][f"s{s}"]["checks"]["FAR_PASS"]]
    res["E0_ALL_PASSING"] = bool(passing) and all(e0[f"s{s}"]["far"]["checks"]["E0_PASS"] for s in passing)
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("E0_ALL_PASSING", res["E0_ALL_PASSING"], flush=True)


if __name__ == "__main__":
    main()
