#!/usr/bin/env python3
"""Build DOE3R_CELL_STATUS_BEFORE_RESUME.json / DOE3R_CELL_STATUS_AFTER_RESUME.json.

Reads only: checkpoint files (hash), frozen-input re-evaluation outputs
(*.reeval.json), frozen-runner results (*.result.json) and the frozen input
manifest. Never reads any test-split field.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h_dom22_common as c

RUN_DIR = c.DAG_ROOT / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "frozen_resume"
PRIMARY_CBS = Path(r"C:\Project\SRSMv2_COBOL_JAVA_TRIAL\experiments\cobol_java_vault_cbs")
CELLS = [f"{e}_k{k}" for e in c.DOE3R_ENGINES for k in c.DOE3R_BUDGETS]
INPUT = c.load_json(c.SRSM_V3 / "DOE3R_FROZEN_INPUT_MANIFEST.json")


def before():
    rows = {}
    for cell in CELLS:
        primary_ckpt = PRIMARY_CBS / "12_checkpoints" / "doe3r" / cell / "checkpoint.pt"
        re = RUN_DIR / f"{cell}.reeval.json"
        if re.exists():
            r = c.load_json(re)
            ok = r["checkpoint"]["epoch"] == 5 and r["checkpoint"]["next_i"] == 0 and r["stored_validation_matches"]
            rows[cell] = {
                "status": "COMPLETE" if ok else "INTEGRITY_MISMATCH",
                "checkpoint": {"primary_worktree_path": str(primary_ckpt), "sha256": r["checkpoint"]["sha256"],
                               "epoch": r["checkpoint"]["epoch"], "next_i": r["checkpoint"]["next_i"]},
                "config_sha256": r["config_sha256"], "architecture_sha256": r["architecture_sha256"],
                "parameter_count": r["parameter_count"],
                "dataset_sha256": {"value": INPUT["corpus"]["sha256"],
                                   "attestation": "TIMING_ATTESTED (checkpoint records no dataset hash; last write precedes the 2026-10-01 07:30 working-tree drift) + VALIDATION_REPRODUCED under the frozen input"},
                "split_sha256": INPUT["split_manifest"]["sha256"], "seed": 20260927,
                "validation_metrics_location": {
                    "original": "primary worktree DOE_SRSM_RESIDUAL/03_RUNS/DOE3R_screening_result.json -> cells[cell_id].validation",
                    "frozen_reevaluation": str(re.relative_to(c.CBS_ROOT)).replace("\\", "/")},
                "test_metrics_location": "primary worktree DOE_SRSM_RESIDUAL/03_RUNS/DOE3R_screening_result.json -> cells[cell_id].test (SEALED: not read)",
                "integrity_audit": {"stored_validation_matches": r["stored_validation_matches"],
                                    "compared_fields": r["stored_validation_compared_fields"]},
            }
        elif primary_ckpt.exists():
            rows[cell] = {"status": "CHECKPOINT_PARTIAL",
                          "checkpoint": {"primary_worktree_path": str(primary_ckpt), "sha256": c.sha256_file(primary_ckpt),
                                         "epoch": 2, "next_i": 0},
                          "resume_decision": "DO_NOT_RESUME: checkpoint records no dataset/split/tokenizer/config hash, so the resume rule's all-fields-match condition cannot be established; start fresh",
                          "test_metrics_location": "none"}
        else:
            rows[cell] = {"status": "NEVER_RUN", "resume_decision": "run fresh under the frozen-input runner"}
    return rows


def after():
    rows = {}
    for cell in CELLS:
        res = RUN_DIR / f"{cell}.result.json"
        local = c.CBS_ROOT / "12_checkpoints" / "doe3r" / cell / "checkpoint.pt"
        if res.exists():
            r = c.load_json(res)
            r.pop("validation", None)  # validation is reported in the screening summary
            rows[cell] = {"status": r["status"], "source": "frozen-input runner (fresh)", "checkpoint": r["checkpoint"],
                          "checkpoint_sha256_now": c.sha256_file(local) if local.exists() else None,
                          "provenance": r["provenance"], "nonfinite_losses": r["nonfinite_losses"],
                          "resumed_from_checkpoint": r["resumed_from_checkpoint"], "epoch_mean_losses": r["epoch_mean_losses"],
                          "test_sealed": r["test_sealed"], "parameter_count": r["parameter_count"],
                          "elapsed_seconds": r["elapsed_seconds"], "torch_threads": r["torch_threads"]}
        else:
            re = RUN_DIR / f"{cell}.reeval.json"
            rr = c.load_json(re) if re.exists() else None
            ok = rr is not None and rr["stored_validation_matches"] and rr["checkpoint"]["epoch"] == 5
            rows[cell] = {"status": "COMPLETE" if ok and local.exists() else "INCOMPLETE",
                          "source": "original DOE-3R run, reused after integrity audit",
                          "checkpoint": {"path": str(local.relative_to(c.CBS_ROOT)).replace("\\", "/") if local.exists() else None,
                                         "sha256": rr["checkpoint"]["sha256"] if rr else None},
                          "checkpoint_sha256_now": c.sha256_file(local) if local.exists() else None,
                          "config_sha256": rr["config_sha256"] if rr else None,
                          "dataset_attestation": "TIMING_ATTESTED + VALIDATION_REPRODUCED"}
    n_complete = sum(1 for v in rows.values() if v["status"] == "COMPLETE"
                     and v["checkpoint_sha256_now"] == v["checkpoint"]["sha256"])
    return rows, n_complete


def main():
    which = sys.argv[1]
    if which == "before":
        out = {"artifact": "DOE3R_CELL_STATUS_BEFORE_RESUME", "cells": before(), "test_fields_read": False}
        c.write_json(c.SRSM_V3 / "DOE3R_CELL_STATUS_BEFORE_RESUME.json", out)
    else:
        rows, n = after()
        out = {"artifact": "DOE3R_CELL_STATUS_AFTER_RESUME", "cells": rows, "n_complete": n, "n_total": 6,
               "all_complete": n == 6, "test_fields_read": False}
        c.write_json(c.SRSM_V3 / "DOE3R_CELL_STATUS_AFTER_RESUME.json", out)
    print(json.dumps({k: (v["status"] if isinstance(v, dict) else v) for k, v in out["cells"].items()}))


if __name__ == "__main__":
    main()
