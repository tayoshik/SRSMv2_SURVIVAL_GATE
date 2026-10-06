#!/usr/bin/env python3
"""Apply the frozen DOE-3R champion-selection rule (DOE3R_CHAMPION_SELECTION_FREEZE.json).

Validation evidence only:
  completed original cells -> *.reeval.json  (frozen-input re-evaluation, equal to stored original)
  frozen-runner cells      -> *.result.json  (validation field only)
Sealed test files are never opened. Writes:
  DOE_SRSM_RESIDUAL/03_RUNS/DOE3R_screening_result.json  (6-cell validation summary, no test fields)
  SRSM_V3/DOE3R_FROZEN_CHAMPIONS.json                     (full declaration)
  SRSM_V3/H_DOM22_CHAMPIONS.json                          (manifest consumed by check_h_dom22_readiness.py)
"""
from __future__ import annotations

import json
import math

import h_dom22_common as c
import check_h_dom22_readiness as rd

RUN_DIR = c.DAG_ROOT / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "frozen_resume"
FREEZE = c.SRSM_V3 / "DOE3R_CHAMPION_SELECTION_FREEZE.json"
STATUS_AFTER = c.SRSM_V3 / "DOE3R_CELL_STATUS_AFTER_RESUME.json"
INPUT = c.load_json(c.SRSM_V3 / "DOE3R_FROZEN_INPUT_MANIFEST.json")


def cell_evidence(cell):
    res, re = RUN_DIR / f"{cell}.result.json", RUN_DIR / f"{cell}.reeval.json"
    if res.exists():
        r = c.load_json(res)
        return {"source": "frozen-input runner", "validation": r["validation"], "config_sha256": r["provenance"]["config_sha256"],
                "architecture_sha256": r["provenance"]["architecture_sha256"], "parameter_count": r["parameter_count"],
                "checkpoint_sha256": r["checkpoint"]["sha256"], "nonfinite": r["nonfinite_losses"],
                "integrity_ok": True, "dataset_attestation": "HASH_BOUND (provenance embedded in checkpoint)",
                "epochs_complete": len(r["epoch_mean_losses"]) == 5}
    rr = c.load_json(re)
    return {"source": "original DOE-3R run (integrity-audited)", "validation": rr["reevaluated_validation"],
            "config_sha256": rr["config_sha256"], "architecture_sha256": rr["architecture_sha256"],
            "parameter_count": rr["parameter_count"], "checkpoint_sha256": rr["checkpoint"]["sha256"], "nonfinite": 0,
            "integrity_ok": bool(rr["stored_validation_matches"]),
            "dataset_attestation": "TIMING_ATTESTED + VALIDATION_REPRODUCED",
            "epochs_complete": rr["checkpoint"]["epoch"] == 5 and rr["checkpoint"]["next_i"] == 0}


def key(v, k):
    far, prec, bal = v.get("false_accept_rate"), v.get("accept_precision"), v.get("balanced_accuracy")
    return (far if far is not None else math.inf, -(prec if prec is not None else -math.inf),
            -(bal if bal is not None else -math.inf), k)


def main():
    rule = c.load_json(FREEZE)
    status = c.load_json(STATUS_AFTER)
    if not status["all_complete"]:
        raise SystemExit("BLOCK: DOE-3R is not 6/6 COMPLETE; champions not selected")
    cells, evid, disq = [], {}, {}
    for fam, members in rule["eligible_cells"].items():
        for cell in members:
            e = evid[cell] = cell_evidence(cell)
            local = c.CBS_ROOT / "12_checkpoints" / "doe3r" / cell / "checkpoint.pt"
            reasons = []
            if not e["epochs_complete"]:
                reasons.append("training not complete")
            if e["nonfinite"]:
                reasons.append("non-finite training loss")
            if not e["integrity_ok"]:
                reasons.append("integrity audit failed")
            if e["validation"].get("n_evaluated") != 234:
                reasons.append(f"validation n_evaluated {e['validation'].get('n_evaluated')} != 234")
            if not local.exists() or c.sha256_file(local) != e["checkpoint_sha256"]:
                reasons.append("checkpoint sha256 differs from recorded")
            if reasons:
                disq[cell] = reasons
            engine, k = cell.rsplit("_k", 1)
            cells.append({"cell_id": cell, "engine": engine, "renewal_k": int(k), "validation": e["validation"],
                          "validation_source": e["source"]})
    selected = {}
    for fam, members in rule["eligible_cells"].items():
        cand = [cl for cl in cells if cl["cell_id"] in members and cl["cell_id"] not in disq]
        if not cand:
            raise SystemExit(f"BLOCK: no eligible champion for {fam}")
        selected[fam] = min(cand, key=lambda cl: key(cl["validation"], cl["renewal_k"]))["cell_id"]
    # cross-check against the H-DOM22 readiness implementation of the same rule
    xs = rd.select_champion(cells, c.SRSM_ENGINES)
    xt = rd.select_champion(cells, c.TRANSFORMER_ENGINES)
    if (xs, xt) != (selected["S_star"], selected["T_star"]) and not disq:
        raise SystemExit(f"STOP: selection mismatch {selected} vs readiness ({xs}, {xt})")

    summary = {"node": "DOE-3R-SCREENING", "variant": "FROZEN_RESUME_VALIDATION_SUMMARY", "n_cells_total": 6,
               "n_cells_complete": len(cells), "contains_test_fields": False,
               "note": "validation only; test metrics of new cells are sealed under 03_RUNS/frozen_resume/sealed_test; original cells' test metrics remain unread in the primary worktree",
               "cells": cells}
    c.write_json(c.DOE3R_SCREENING, summary)

    def ent(cell):
        e = evid[cell]
        return {"cell_id": cell, "engine": cell.rsplit("_k", 1)[0], "renewal_k": int(cell.rsplit("_k", 1)[1]),
                "checkpoint_relpath": f"12_checkpoints/doe3r/{cell}/checkpoint.pt", "checkpoint_sha256": e["checkpoint_sha256"],
                "config_sha256": e["config_sha256"], "architecture_sha256": e["architecture_sha256"],
                "parameter_count": e["parameter_count"], "training_corpus_sha256": INPUT["corpus"]["sha256"],
                "split_sha256": INPUT["split_manifest"]["sha256"], "dataset_attestation": e["dataset_attestation"],
                "validation_metrics_used": {x: e["validation"].get(x) for x in
                                            ("false_accept_rate", "accept_precision", "balanced_accuracy", "n_evaluated")}}
    ranking = {fam: [{"cell_id": cl["cell_id"], "key": list(key(cl["validation"], cl["renewal_k"]))}
                     for cl in sorted([cl for cl in cells if cl["cell_id"] in members],
                                      key=lambda cl: key(cl["validation"], cl["renewal_k"]))]
               for fam, members in rule["eligible_cells"].items()}
    decl = {"artifact": "DOE3R_FROZEN_CHAMPIONS", "selection_rule": "DOE3R_CHAMPION_SELECTION_FREEZE.json",
            "selection_rule_sha256": c.sha256_file(FREEZE),
            "selection_provenance": rule["provenance_classification"],
            "S_star": ent(selected["S_star"]), "T_star": ent(selected["T_star"]),
            "disqualified": disq, "ranking_validation_only": ranking,
            "rationale": "lexicographic validation (FAR asc, accept_precision desc, balanced_accuracy desc, k asc) within each family; no test-split field consulted",
            "immutability": "S* and T* are immutable for H-DOM22 once this file is committed"}
    c.write_json(c.SRSM_V3 / "DOE3R_FROZEN_CHAMPIONS.json", decl)
    c.write_json(c.CHAMPIONS_PATH, {"artifact": "H_DOM22_CHAMPIONS", "derived_from": "DOE3R_FROZEN_CHAMPIONS.json",
                                    "S_star": decl["S_star"], "T_star": decl["T_star"]})
    print(json.dumps({"S_star": selected["S_star"], "T_star": selected["T_star"], "disqualified": disq}))


if __name__ == "__main__":
    main()
