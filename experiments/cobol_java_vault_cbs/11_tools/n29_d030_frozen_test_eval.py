#!/usr/bin/env python3
"""D030 - Frozen TEST evaluation, exactly once, for all four operating
points predeclared on validation in D029.

Per Section 10/27: thresholds (tau) are read directly from D029's
already-written output (frozen BEFORE this script ever touches test).
This script computes test-side FALSE_ACCEPT_RATE/COVERAGE/NOT_ACCEPT_
RECALL at each of the four tau values - it does NOT search or adjust
any threshold based on test data. Run once; the result is evidence,
not a target to iterate against.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402
from n29_d029_risk_coverage import compute_margins, metrics_at_threshold  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
D029_RESULT = FACT_GRAPH / "N29_D029_risk_coverage.json"
OUT = FACT_GRAPH / "N29_D030_frozen_test_eval.json"


def main():
    d029 = json.load(open(D029_RESULT))
    frozen_taus = {k: v["tau"] for k, v in d029["operating_points_by_far_ceiling"].items() if v is not None}
    print("Frozen thresholds (from D029, validation-only, read-only here):", frozen_taus, flush=True)

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_examples = load_corpus()
    test_examples = [e for e in all_examples if e.get("split") == "test"]
    print(f"test examples: {len(test_examples)}", flush=True)

    records = compute_margins(model, tokenizer, test_examples, MAX_LEN)
    print(f"n_test_records={len(records)}", flush=True)

    # Also report the raw-argmax (tau=0) baseline for direct comparison to D028.
    baseline = metrics_at_threshold(records, 0.0)

    results_by_op = {}
    for key, tau in frozen_taus.items():
        results_by_op[key] = metrics_at_threshold(records, tau)

    result = {
        "node": "N29-D030", "task": "FROZEN_TEST_EVALUATION_ONE_SHOT",
        "checkpoint": "N29-SAFE-01 (frozen, no retraining)",
        "thresholds_source": "N29_D029_risk_coverage.json (validation-only, frozen before this evaluation)",
        "n_test_records": len(records),
        "raw_argmax_baseline_tau0": baseline,
        "frozen_operating_points_test_result": results_by_op,
        "note": "Each row's tau was fixed on validation in D029 and is applied here UNCHANGED - no threshold was searched or adjusted using this test data.",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
