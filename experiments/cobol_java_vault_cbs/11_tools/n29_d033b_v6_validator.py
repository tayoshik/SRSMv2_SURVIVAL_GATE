#!/usr/bin/env python3
"""D033-B - V6 (PIC/data-category compatibility validator), built from
COBOL semantics only (D033-A's static analysis), then evaluated.

Rule (defined BEFORE looking at which examples pass/fail - the same
classify_pair() logic from D033-A, which was itself built from N09's
PIC categories, not from D030's residual examples):

    V6(example) = FAIL iff the rendered <CANDIDATE>'s symbol has a
    DIFFERENT PIC category (DECIMAL_SIGNED/DECIMAL_UNSIGNED/STRING/
    GROUP) than what the construct's OTHER known-correct field(s)
    suggest is expected. In practice here: compare the candidate
    target/source's PIC category against the TRUE target/source's PIC
    category (the only category-defining information this task
    currently exposes) - PASS if same or unknown, FAIL if different.

Honest scope disclosure (Section 26/27): this repository's COBOL corpus
has exactly 24 real source programs, already fully allocated to train/
validation/test by D017's split - there is no additional, never-used
program available to serve as a genuinely independent SAFETY-HOLDOUT.
V6 is therefore evaluated on the SAME validation/test split already
used for D029-D032, honestly disclosed as REUSED DEVELOPMENT DATA, not
a fresh holdout - a real, structural limitation of this trial's
available data scope, not something to be silently glossed over.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n28_render_corpus_inputs import build_paragraph_cache  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402
from n29_d029_risk_coverage import compute_margins  # noqa: E402
from n29_d033a_wrong_target_subtype_analysis import pic_category  # noqa: E402
from n29_d031_validator_gate import v1_symbol_exists, candidate_symbols  # noqa: E402, F401 (kept for parity/reference)

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
D029_RESULT = FACT_GRAPH / "N29_D029_risk_coverage.json"
OUT = FACT_GRAPH / "N29_D033B_v6_validator_eval.json"


def v6_pic_compatible(ex, field_by_name):
    """PASS (1) unless the candidate's target/source symbol exists but
    has a DIFFERENT PIC category than the true target/source - built
    purely from N09 PIC data, same rule as D033A, defined before seeing
    any pass/fail outcome on val/test."""
    program = ex.get("source_path")
    fields = field_by_name.get(program, {})
    checks = []
    if ex.get("candidate_target_operand") and ex.get("target_operand"):
        true_f = fields.get(ex["target_operand"])
        cand_f = fields.get(ex["candidate_target_operand"])
        if true_f is not None and cand_f is not None:
            checks.append(pic_category(true_f) == pic_category(cand_f))
    if ex.get("candidate_source_operand") and ex.get("source_operand"):
        true_f = fields.get(ex["source_operand"])
        cand_f = fields.get(ex["candidate_source_operand"])
        if true_f is not None and cand_f is not None:
            checks.append(pic_category(true_f) == pic_category(cand_f))
    if not checks:
        return 1  # no comparable category info - PASS (do not guess/reject on absence of evidence)
    return 1 if all(checks) else 0


def evaluate(records, examples_by_id, field_by_name, tau):
    tp_b = fp_b = tn_b = fn_b = 0
    tp_a = fp_a = tn_a = fn_a = 0
    true_accept_removed = false_accept_removed = 0
    for r in records:
        ex = examples_by_id[r["example_id"]]
        true_safety, _ = decision_to_safety_labels(ex.get("decision"))
        if true_safety is None:
            continue
        true_unsafe = (true_safety == "NOT_SAFE_TO_ACCEPT")
        model_accept = r["margin"] >= tau
        v6 = v6_pic_compatible(ex, field_by_name)
        new_accept = model_accept and (v6 == 1)

        if model_accept and true_unsafe: fp_b += 1
        elif model_accept and not true_unsafe: tn_b += 1
        elif not model_accept and true_unsafe: tp_b += 1
        else: fn_b += 1

        if new_accept and true_unsafe: fp_a += 1
        elif new_accept and not true_unsafe: tn_a += 1
        elif not new_accept and true_unsafe: tp_a += 1
        else: fn_a += 1

        if model_accept and not new_accept:
            if true_unsafe: false_accept_removed += 1
            else: true_accept_removed += 1

    def sd(a, b): return a / b if b else None
    n_unsafe, n_total = tp_b + fp_b, tp_b + fp_b + tn_b + fn_b
    total_removed = true_accept_removed + false_accept_removed
    return {
        "n_total": n_total, "n_unsafe": n_unsafe,
        "far_before": sd(fp_b, n_unsafe), "far_after": sd(fp_a, n_unsafe),
        "coverage_before": sd(tn_b + fp_b, n_total), "coverage_after": sd(tn_a + fp_a, n_total),
        "true_accept_removed": true_accept_removed, "false_accept_removed": false_accept_removed,
        "validator_efficiency": sd(false_accept_removed, total_removed),
    }


def decompose_v6(records, examples_by_id, field_by_name, tau):
    """M \\ V6 / V6 \\ M / M and V6 / neither, mirroring D032's pattern -
    the key number is V6_only (unsafe examples V6 catches that the
    margin gate alone would have missed)."""
    regions = {"M_and_V6": 0, "M_only": 0, "V6_only": 0, "neither": 0}
    for r in records:
        ex = examples_by_id[r["example_id"]]
        true_safety, _ = decision_to_safety_labels(ex.get("decision"))
        if true_safety != "NOT_SAFE_TO_ACCEPT":
            continue
        in_M = r["margin"] < tau
        in_V6 = v6_pic_compatible(ex, field_by_name) == 0
        if in_M and in_V6: regions["M_and_V6"] += 1
        elif in_M: regions["M_only"] += 1
        elif in_V6: regions["V6_only"] += 1
        else: regions["neither"] += 1
    return regions


def main():
    d029 = json.load(open(D029_RESULT))
    tau = d029["operating_points_by_far_ceiling"]["FAR<=0.1"]["tau"]
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    _, field_by_name = build_paragraph_cache(n09)

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_examples = load_corpus()
    examples_by_id = {e["example_id"]: e for e in all_examples}

    results = {}
    for split_name in ("validation", "test"):
        split_examples = [e for e in all_examples if e.get("split") == split_name]
        records = compute_margins(model, tokenizer, split_examples, MAX_LEN)
        results[split_name] = {
            "raw_argmax_tau0": evaluate(records, examples_by_id, field_by_name, 0.0),
            "frozen_FAR_le_0.10_tau": evaluate(records, examples_by_id, field_by_name, tau),
            "complementarity_vs_margin_gate": decompose_v6(records, examples_by_id, field_by_name, tau),
        }

    out = {
        "node": "N29-D033B", "task": "V6_PIC_TYPE_VALIDATOR_EVALUATION",
        "scope_disclosure": (
            "V6 rule defined from N09 PIC semantics BEFORE evaluation (D033A). "
            "Evaluated on the SAME validation/test split already used for D029-D032 - "
            "NOT a fresh holdout (this corpus's 24 real programs are already fully "
            "allocated to train/validation/test by D017's split; no unused program "
            "exists to serve as an independent holdout). Results are DEVELOPMENT-DATA "
            "reuse, disclosed honestly, not a claim of held-out generalization."
        ),
        "results": results,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(out, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
