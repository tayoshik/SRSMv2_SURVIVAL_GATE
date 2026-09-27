#!/usr/bin/env python3
"""D031 - Deterministic validator AND-gate on the frozen N29-SAFE-01
checkpoint (per the user's relayed review after D030).

Implements V1 ONLY this pass: "the candidate's source_operand/
target_operand symbol(s) actually exist in the program's real symbol
table (N09)". This rule is deterministically justified by HOW N26's
INVALID_SYMBOL negatives were constructed in D024 (a synthetic,
guaranteed-nonexistent name) - it is NOT derived from inspecting D030's
test False Accept examples, per the explicit warning against
test-derived validator rules. V2-V7 (pointer validity, opcode
compatibility, qualified-name resolution, control-target reachability,
PIC/type compatibility, broader contradiction-checking) are NOT
implemented this pass - disclosed as future ablation steps, not
silently assumed.

Mathematical property (exploited, not just claimed): A_new(x) =
A_model(x) AND V1(x). Since V1 only ever REMOVES accepts (never adds
one), FA_new <= FA_model and Coverage_new <= Coverage_model are
guaranteed by construction for ANY correct implementation - verified
empirically below as a sanity check, not just asserted.

Measures, per the user's specification:
  FAR_before/after, Coverage_before/after, SafeCoverage_before/after,
  TrueAcceptRemoved, FalseAcceptRemoved,
  ValidatorEfficiency = FalseAcceptRemoved / TotalAcceptRemoved

Run on BOTH validation and test, and at multiple base operating points
(raw argmax tau=0, and D029's FAR<=0.10 frozen threshold) to show V1's
incremental effect in combination with thresholding.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n26_teacher_corpus_builder import fields_by_program_lookup  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402
from n29_d029_risk_coverage import compute_margins  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
D029_RESULT = FACT_GRAPH / "N29_D029_risk_coverage.json"
OUT = FACT_GRAPH / "N29_D031_validator_gate.json"


def candidate_symbols(ex):
    """Mirrors n28_render_corpus_inputs.py's candidate_line() logic
    EXACTLY: determines which source_operand/target_operand values were
    actually rendered as <CANDIDATE> for this example (corrupted if a
    negative, true if a positive) - the same symbols the model was
    asked to judge."""
    src = ex.get("candidate_source_operand") or ex.get("source_operand")
    tgt = ex.get("candidate_target_operand") or ex.get("target_operand")
    return src, tgt


def v1_symbol_exists(ex, fields_by_program):
    """PASS (1) unless a rendered candidate symbol is deterministically
    known not to exist in the program's real symbol table."""
    program = ex.get("source_path")
    pool = set(fields_by_program.get(program, []))
    src, tgt = candidate_symbols(ex)
    for sym in (src, tgt):
        if sym is not None and sym not in pool:
            return 0
    return 1


def evaluate_gate(records_by_id, examples_by_id, fields_by_program, tau):
    """records_by_id: example_id -> margin. tau: base threshold for
    A_model. Returns before/after metrics plus validator efficiency."""
    tp_b = fp_b = tn_b = fn_b = 0  # before (model only)
    tp_a = fp_a = tn_a = fn_a = 0  # after (model AND V1)
    v1_fail_count = 0
    true_accept_removed = 0
    false_accept_removed = 0

    for eid, margin in records_by_id.items():
        ex = examples_by_id[eid]
        true_safety, _ = decision_to_safety_labels(ex.get("decision"))
        if true_safety is None:
            continue
        true_unsafe = (true_safety == "NOT_SAFE_TO_ACCEPT")

        model_accept = margin >= tau
        v1 = v1_symbol_exists(ex, fields_by_program)
        if v1 == 0:
            v1_fail_count += 1
        new_accept = model_accept and (v1 == 1)

        # before (model only)
        if model_accept and true_unsafe:
            fp_b += 1  # false accept (before)
        elif model_accept and not true_unsafe:
            tn_b += 1  # true accept (before) - note: "safe" here = ACCEPT is correct
        elif not model_accept and true_unsafe:
            tp_b += 1  # correctly rejected unsafe
        else:
            fn_b += 1  # incorrectly rejected safe

        # after (model AND V1)
        if new_accept and true_unsafe:
            fp_a += 1
        elif new_accept and not true_unsafe:
            tn_a += 1
        elif not new_accept and true_unsafe:
            tp_a += 1
        else:
            fn_a += 1

        if model_accept and not new_accept:  # V1 removed this accept
            if true_unsafe:
                false_accept_removed += 1
            else:
                true_accept_removed += 1

    def safe_div(a, b):
        return (a / b) if b else None

    n_unsafe = tp_b + fp_b
    n_total = tp_b + fp_b + tn_b + fn_b
    far_before = safe_div(fp_b, n_unsafe)
    far_after = safe_div(fp_a, n_unsafe)
    coverage_before = safe_div(tn_b + fp_b, n_total)
    coverage_after = safe_div(tn_a + fp_a, n_total)
    total_accept_removed = true_accept_removed + false_accept_removed
    validator_efficiency = safe_div(false_accept_removed, total_accept_removed)

    return {
        "tau": tau, "n_total": n_total, "n_unsafe": n_unsafe,
        "v1_fail_count": v1_fail_count,
        "false_accept_rate_before": far_before, "false_accept_rate_after": far_after,
        "coverage_before": coverage_before, "coverage_after": coverage_after,
        "true_accept_removed": true_accept_removed, "false_accept_removed": false_accept_removed,
        "total_accept_removed": total_accept_removed, "validator_efficiency": validator_efficiency,
        "monotonicity_check_FAR": "PASS" if (far_after is None or far_before is None or far_after <= far_before + 1e-9) else "FAIL",
        "monotonicity_check_Coverage": "PASS" if (coverage_after is None or coverage_before is None or coverage_after <= coverage_before + 1e-9) else "FAIL",
    }


def main():
    d029 = json.load(open(D029_RESULT))
    tau_far10 = d029["operating_points_by_far_ceiling"]["FAR<=0.1"]["tau"]

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    fields_by_program = fields_by_program_lookup()
    all_examples = load_corpus()
    examples_by_id = {e["example_id"]: e for e in all_examples}

    results = {}
    for split_name in ("validation", "test"):
        split_examples = [e for e in all_examples if e.get("split") == split_name]
        records = compute_margins(model, tokenizer, split_examples, MAX_LEN)
        records_by_id = {r["example_id"]: r["margin"] for r in records}
        results[split_name] = {
            "raw_argmax_tau0": evaluate_gate(records_by_id, examples_by_id, fields_by_program, 0.0),
            "frozen_FAR_le_0.10_tau": evaluate_gate(records_by_id, examples_by_id, fields_by_program, tau_far10),
        }
        print(f"=== {split_name} ===", flush=True)
        print(json.dumps(results[split_name], indent=2), flush=True)

    out = {"node": "N29-D031", "task": "DETERMINISTIC_VALIDATOR_AND_GATE",
           "validator_rules_implemented": ["V1_symbol_exists_in_program_table"],
           "validator_rules_not_yet_implemented": ["V2_pointer_validity", "V3_opcode_compatible",
                                                     "V4_qualified_name_resolution", "V5_control_target_reachable",
                                                     "V6_pic_type_compatibility", "V7_no_semantic_contradiction"],
           "results": results}
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
