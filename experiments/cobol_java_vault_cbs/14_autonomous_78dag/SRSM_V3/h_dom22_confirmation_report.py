#!/usr/bin/env python3
"""D098 post-scoring confirmation record (run after run_h_dom22.py, WSL venv).

1. Verifies the re-scored H_DOM22_RESULTS.json is identical to the Phase-1 snapshot on every
   axis except T21/T22 (STOP otherwise: the confirmation phase must not change other axes).
2. Reports T21/T22 per seed with the frozen compute_axes (seed 20260927 = Phase-1 screening
   seed; 20260928/20260929 = confirmation seeds). Per-seed bootstrap intervals use the frozen
   B / bootstrap seed and the axis's Phase-1 Holm level; they are DESCRIPTIVE ONLY. The
   classification is taken verbatim from the frozen driver output (seed_policy: WIN only if
   every confirmation seed's point estimate is beyond the margin in the screening direction).
3. Writes H_DOM22_T21_T22_CONFIRMATION.json. Exit 0 on success, 2 on STOP.
"""
from __future__ import annotations

import json
import sys

import h_dom22_common as c
import h_dom22_metrics as m
import run_h_dom22 as r

AXES = ("T21", "T22")
SEEDS = (20260927, 20260928, 20260929)


class ConfirmationStop(SystemExit):
    pass


def build(p1, now, th, prereg, load_obs=None):
    """Pure core: Phase-1 snapshot + re-scored results + observations loader -> confirmation record."""
    load_obs = load_obs or r.load_obs
    st = th["statistics"]
    if tuple(st["confirmation_seeds"]) != SEEDS:
        raise ConfirmationStop("STOP: confirmation seeds differ from the preregistration")
    p1_rows = {x["test_id"]: x for x in p1["rows"]}
    now_rows = {x["test_id"]: x for x in now["rows"]}
    changed = sorted(t for t in c.TEST_IDS if t not in AXES and p1_rows.get(t) != now_rows.get(t))
    if set(now_rows) != set(c.TEST_IDS) or changed:
        raise ConfirmationStop(f"STOP: re-scoring changed non-confirmation axes {changed}")
    per_axis = {}
    for tid in AXES:
        level = p1_rows[tid]["metrics"]["holm"]["level"]
        margin = th["axes"][tid]["delta"]
        seeds = []
        for seed in SEEDS:
            S, T = load_obs("S_star", seed), load_obs("T_star", seed)
            if S is None or T is None:
                raise ConfirmationStop(f"STOP: observations missing for seed {seed}")
            pt, ms, mt, n, n_ok, dfn, nb = r.compute_axes(S, T, th)[tid]
            samples = m.paired_bootstrap(dfn, nb, st["bootstrap_replicates"], st["bootstrap_seed"])
            lo, hi = m.percentile_ci(samples, 1.0 - level)
            seeds.append({"seed": seed, "role": "screening" if seed == SEEDS[0] else "confirmation",
                          "n": n, "n_ok": n_ok, "srsm": ms, "transformer": mt,
                          "ratio_srsm_over_transformer": ms / mt if mt else None,
                          "delta_log_ratio": pt, "ci_descriptive": [lo, hi], "ci_level": 1.0 - level,
                          "beyond_minus_margin": pt is not None and pt < -margin,
                          "beyond_plus_margin": pt is not None and pt > margin})
        per_axis[tid] = {"margin": margin, "metric_scale": th["axes"][tid]["scale"], "seeds": seeds,
                         "phase1_status": p1_rows[tid]["status"], "phase1_reason": p1_rows[tid]["status_detail"],
                         "frozen_driver_status": now_rows[tid]["status"],
                         "frozen_driver_reason": now_rows[tid]["status_detail"]}
    return {"program_id": "H-DOM22", "artifact": "H_DOM22_T21_T22_CONFIRMATION", "decision": "D098",
            "rule": {k: prereg["statistics"][k] for k in ("win_rule", "seed_policy")},
            "phase1_accounting": p1["decision"], "phase2_accounting": now["decision"],
            "non_confirmation_axes_identical_to_phase1": True, "axes": per_axis}


def main():
    try:
        out = build(c.load_json(c.SRSM_V3 / "H_DOM22_PHASE1_RESULTS.json"), c.load_json(c.SRSM_V3 / "H_DOM22_RESULTS.json"),
                    c.load_json(c.THRESHOLDS_PATH), c.load_json(c.PREREG_PATH))
    except ConfirmationStop as e:
        print(str(e), file=sys.stderr)
        return 2
    with open(c.SRSM_V3 / "H_DOM22_T21_T22_CONFIRMATION.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(json.dumps({t: [out["axes"][t]["frozen_driver_status"]] + [round(s["delta_log_ratio"], 4)
                                                                     for s in out["axes"][t]["seeds"]] for t in AXES}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
