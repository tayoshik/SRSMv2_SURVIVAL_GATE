#!/usr/bin/env python3
"""D029 - Validation-only margin-threshold sweep -> Risk-Coverage curve
-> frozen operating point (per the user's relayed review after D028).

Freezes N29-SAFE-01's checkpoint (NO retraining). For each validation
example, computes Stage 1's margin = safety_logits[SAFE_TO_ACCEPT] -
safety_logits[NOT_SAFE_TO_ACCEPT]. Sweeps a margin threshold tau:

    predict ACCEPT (auto-accept) iff margin >= tau
    otherwise: gate to NOT_SAFE_TO_ACCEPT (i.e. OPEN/CORRECT territory -
               conservatively NOT auto-accepted)

For each tau, computes:
    FALSE_ACCEPT_RATE(tau)  - among truly-unsafe examples, how many were
                              still auto-accepted
    COVERAGE(tau)           - fraction of ALL examples auto-accepted
                              (the automation rate this gate would permit)
    NOT_ACCEPT_RECALL(tau)  - among truly-unsafe examples, how many were
                              correctly gated away from auto-accept

This builds the Risk-Coverage curve entirely on VALIDATION. An
operating point (tau) is selected and FROZEN here, BEFORE test is
touched at all - test is evaluated exactly once, in a separate script
(n29_d030_frozen_test_eval.py), per Section 15's explicit rule
("thresholds must be frozen using validation data... never tune on
test").

Scope disclosed, not silently expanded: this implements ONLY the
margin-threshold gate. Section 15's other AND-conditions (deterministic
validator PASS, required-pointer validity, no-contradiction check) are
NOT wired in here - no deterministic validator exists yet for this
task (would be D031, a separate future step). This is disclosed
explicitly, not silently treated as the full conservative-acceptance
gate design.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, SAFETY_VOCAB, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D029_risk_coverage.json"

SAFE_IDX = SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
NOT_SAFE_IDX = SAFETY_VOCAB.index("NOT_SAFE_TO_ACCEPT")


def compute_margins(model, tokenizer, examples, max_len):
    records = []
    for ex in examples:
        text = ex["rendered_input"]
        if len(text) > max_len:
            continue
        true_safety, _ = decision_to_safety_labels(ex.get("decision"))
        if true_safety is None:
            continue
        ids = tokenizer.encode(text)
        input_ids = torch.tensor([ids], dtype=torch.long)
        decide_position = len(ids) - 1
        with torch.no_grad():
            outputs, _ = model(input_ids, decide_position)
        logits = outputs["safety_logits"]
        margin = (logits[SAFE_IDX] - logits[NOT_SAFE_IDX]).item()
        records.append({"example_id": ex["example_id"], "true_safety": true_safety, "margin": margin})
    return records


def metrics_at_threshold(records, tau):
    n = len(records)
    n_unsafe = sum(1 for r in records if r["true_safety"] == "NOT_SAFE_TO_ACCEPT")
    n_auto_accept = 0
    n_false_accept = 0
    for r in records:
        auto_accept = r["margin"] >= tau
        if auto_accept:
            n_auto_accept += 1
            if r["true_safety"] == "NOT_SAFE_TO_ACCEPT":
                n_false_accept += 1
    coverage = n_auto_accept / n if n else None
    far = (n_false_accept / n_unsafe) if n_unsafe else None
    not_accept_recall = ((n_unsafe - n_false_accept) / n_unsafe) if n_unsafe else None
    return {"tau": tau, "coverage": coverage, "false_accept_rate": far,
            "not_accept_recall": not_accept_recall, "n_auto_accept": n_auto_accept,
            "n_false_accept": n_false_accept, "n_unsafe": n_unsafe, "n_total": n}


def main():
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_examples = load_corpus()
    val_examples = [e for e in all_examples if e.get("split") == "validation"]
    print(f"validation examples: {len(val_examples)}", flush=True)

    records = compute_margins(model, tokenizer, val_examples, MAX_LEN)
    margins_sorted = sorted(set(r["margin"] for r in records))
    print(f"n_records={len(records)} margin_range=[{min(margins_sorted):.3f}, {max(margins_sorted):.3f}]", flush=True)

    # Sweep tau over all observed margins (plus +-inf) to trace the full curve
    candidate_taus = [-1e9] + margins_sorted + [1e9]
    curve = [metrics_at_threshold(records, tau) for tau in candidate_taus]

    # Identify best (max coverage) operating point for each FAR ceiling
    def best_at_far_ceiling(ceiling):
        candidates = [c for c in curve if c["false_accept_rate"] is not None and c["false_accept_rate"] <= ceiling]
        if not candidates:
            return None
        return max(candidates, key=lambda c: c["coverage"])

    operating_points = {}
    for ceiling in (0.20, 0.10, 0.05, 0.0):
        op = best_at_far_ceiling(ceiling)
        operating_points[f"FAR<={ceiling}"] = op

    # FROZEN CHOICE (declared here, on validation only, before test is touched):
    # Prefer the FAR<=0.10 operating point if it exists (a meaningful, disclosed
    # judgment call, not silently optimized) - falling back to the tightest
    # achievable ceiling otherwise. This choice and its reasoning are recorded
    # in DECISION_LOG.md D029, not just in this script's output.
    frozen_choice_key = None
    for ceiling_key in ["FAR<=0.1", "FAR<=0.05", "FAR<=0.0", "FAR<=0.2"]:
        if operating_points.get(ceiling_key) is not None:
            frozen_choice_key = ceiling_key
            break
    frozen_operating_point = operating_points.get(frozen_choice_key) if frozen_choice_key else None

    result = {
        "node": "N29-D029", "task": "VALIDATION_ONLY_RISK_COVERAGE_SWEEP",
        "checkpoint": "N29-SAFE-01 (frozen, no retraining)",
        "n_validation_records": len(records),
        "risk_coverage_curve_sample": curve[::max(1, len(curve) // 20)],  # thinned for readability
        "operating_points_by_far_ceiling": operating_points,
        "frozen_operating_point_key": frozen_choice_key,
        "frozen_operating_point": frozen_operating_point,
        "scope_disclosure": (
            "Implements ONLY the margin-threshold gate. Deterministic-validator "
            "PASS / required-pointer-validity / no-contradiction AND-conditions "
            "(Section 15) are NOT wired in - no deterministic validator exists "
            "for this task yet. This threshold alone is being frozen and tested, "
            "not the full conservative-acceptance-gate design."
        ),
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "risk_coverage_curve_sample"}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
