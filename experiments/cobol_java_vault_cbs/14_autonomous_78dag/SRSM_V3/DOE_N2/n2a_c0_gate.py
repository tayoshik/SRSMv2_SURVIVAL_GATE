#!/usr/bin/env python3
"""DOE-N2-A irreversible-BLOCKED detector (owner rule 2026-10-21). Monitoring tooling only: it changes nothing in
the run and adds no stopping rule. It evaluates the C-S0 integrity clauses frozen in bb0b82e
(STATISTICAL_ANALYSIS_PLAN.md §3 C-S0 and §7) on the artifacts that already exist. A clause that has failed on an
existing artifact cannot be repaired by remaining computation, so the final state is then logically fixed to
BLOCKED_INVALID (doe_n2_analyze.final_state: `if not C_S0 -> BLOCKED_INVALID`).

Clauses (frozen):
  K1 generator audit READY
  K2 checkpoint hash in every eval meta == train meta
  K3 T_LOCAL AUC_far <= 0.55 (on its merged TEST scores)
  K4 no arm x seed with >= 90% of TEST predictions in one class (on each merged TEST score file)
Uses the frozen analysis functions (doe_n2_analyze) for K3 / K4 definitions.
Human output: only PASS / PENDING / BLOCKED and the clause + arm. Measured values go to
RESULTS/quarantine/C0_GATE_DETAIL.json (not displayed; read only at the preregistered analysis stage).
Usage: python n2a_c0_gate.py   (from DOE_N2/; needs numpy only)
"""
import datetime
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doe_n2_analyze as AN  # noqa: E402

R = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "RESULTS"   # argument only for fixture tests


def main():
    detail, fails, pending = {}, [], []
    audit = json.load(open(HERE / "GENERATOR_AUDIT.json", encoding="utf-8"))["overall"] == "READY"
    if not audit:
        fails.append(("K1", "generator audit"))
    tags = [f"{a}_s{s}" for a in AN.ARMS for s in AN.SEEDS] + [f"{AN.DIAG[0]}_s{AN.DIAG[1][0]}"]
    for tag in tags:
        tm = R / f"N2_{tag}_train_meta.json"
        sc = R / f"N2_{tag}_test_scores.jsonl"
        if tm.exists():
            ck = json.load(open(tm, encoding="utf-8"))["checkpoint_sha256"]
            for m in R.glob(f"N2_{tag}_*_eval_meta.json"):
                if json.load(open(m, encoding="utf-8"))["checkpoint_sha256"] != ck:
                    fails.append(("K2", tag))
        if not sc.exists():
            pending.append(tag)
            continue
        with open(sc, encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh]
        share = max(np.mean([r["pred"] == v for r in rows]) for v in ("YES", "NO", AN.I))   # as analyse(): max_single_class_share
        detail[tag] = {"max_single_class_share": float(share)}
        if share >= 0.9:
            fails.append(("K4", tag))
        if tag.startswith(AN.DIAG[0]):
            meta = {r["cell"]: {k: r["factors"][k] for k in "ABCDEGH"} for r in rows}
            _, far, _, _ = AN.design(meta)
            org = AN.organise(rows)
            auc_far = float(np.mean([AN.kmat(org[c][1], org[c][2]).mean() for c in far]))   # as analyse(): auc_far
            detail[tag]["auc_far"] = auc_far
            if auc_far > AN.T_LOCAL_MAX:
                fails.append(("K3", tag))
    (R / "quarantine").mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    (R / "quarantine" / "C0_GATE_DETAIL.json").write_text(json.dumps({"time": now, "detail": detail, "fails": fails}, indent=1) + "\n")
    if fails:
        rec = {"time": now, "state_logically_fixed": "BLOCKED_INVALID", "frozen_rule": "SAP §3 C-S0 / §7 (bb0b82e); final_state: not C_S0 -> BLOCKED_INVALID",
               "failed_clauses": [{"clause": c, "arm_seed": t} for c, t in fails]}
        (R / "C0_IRREVERSIBLE_BLOCK.json").write_text(json.dumps(rec, indent=1) + "\n")
        print("BLOCKED (irreversible):", ", ".join(f"{c}:{t}" for c, t in fails))
        return 2
    print("PASS so far" if not pending else f"PENDING ({len(pending)} TEST score files not yet merged); no C-S0 clause failed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
