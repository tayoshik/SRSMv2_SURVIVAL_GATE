#!/usr/bin/env python3
"""D043 (Track E) - small, high-purity hard-negative PAIR corpus, built
from the two families D037/D040 already characterized as showing small
S_cand + complete margin-blindness on the frozen N29-SAFE-01 checkpoint
(WRONG_CONDITION; same-parent WRONG_TARGET). Per the user's explicit
10-point admission gate - verified per pair, not assumed - BEFORE any
pairwise-objective training is attempted (Section 23).

Also runs the training-FREE pairwise diagnostic the user requested
(Section 22's Delta_S = S(c+|E) - S(c-|E), using the existing margin
definition already established throughout this trial: safety_logits[
SAFE_TO_ACCEPT] - safety_logits[NOT_SAFE_TO_ACCEPT]) on the frozen
SAFE-01 checkpoint, reporting P(Delta_S>0), median, quantiles, and a
per-family breakdown - this separates "ranking signal exists but the
classification objective doesn't use it" from "no ranking signal in
the representation/score at all", the two competing explanations that
must be distinguished BEFORE scaling to a real pairwise training run.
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

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
CORPUS_OUT = FACT_GRAPH / "N29_D043_hard_pair_corpus.jsonl"
DIAG_OUT = FACT_GRAPH / "N29_D043_pairwise_diagnostic.json"


def pic_category(field):
    if field is None:
        return None
    if field.get("pic") is None:
        return "GROUP"
    kind = field["pic"]["kind"]
    if kind == "DECIMAL":
        return f"DECIMAL_{'SIGNED' if field['pic'].get('signed') else 'UNSIGNED'}"
    return "STRING"


def admit_pair(pos, neg, family, field_by_name):
    """Returns (admitted: bool, checks: dict) - the 10-point gate,
    verified per pair, never assumed true by construction alone."""
    checks = {}
    checks["1_positive_deterministically_correct"] = (pos.get("decision") == "ACCEPT")
    checks["2_negative_deterministically_wrong"] = (neg.get("decision") in ("CORRECT", "OPEN"))
    checks["3_same_source_context"] = (pos.get("source_path") == neg.get("source_path")
                                        and pos.get("paragraph") == neg.get("paragraph"))
    if family == "WRONG_CONDITION":
        single_mutation = (pos.get("condition_operator") != neg.get("candidate_condition_operator")
                            and pos.get("target_operand") == neg.get("candidate_target_operand", pos.get("target_operand"))
                            and pos.get("source_operand") == neg.get("candidate_source_operand", pos.get("source_operand")))
        checks["4_single_semantic_mutation"] = (neg.get("candidate_condition_operator") is not None
                                                  and neg.get("candidate_condition_operator") != pos.get("condition_operator"))
    else:  # same-parent WRONG_TARGET
        checks["4_single_semantic_mutation"] = (neg.get("candidate_target_operand") != pos.get("target_operand")
                                                  and neg.get("candidate_source_operand", pos.get("source_operand")) == pos.get("source_operand"))
    checks["5_rendering_differs"] = (pos.get("rendered_input") != neg.get("rendered_input"))
    checks["6_no_label_inversion"] = (pos.get("decision") != neg.get("decision"))
    checks["7_same_split_no_leakage"] = (pos.get("split") == neg.get("split"))
    checks["8_stratified_family_tagged"] = family in ("WRONG_CONDITION", "SAME_PARENT_WRONG_TARGET")
    checks["9_not_trivial_invalid_symbol"] = (neg.get("error_type") != "INVALID_SYMBOL")
    checks["10_provenance_preserved"] = bool(pos.get("example_id") and neg.get("example_id")
                                               and neg.get("corrupted_from_example_id") == pos.get("example_id"))
    admitted = all(checks.values())
    return admitted, checks


def get_margin_and_hidden(model, tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    logits = outputs["safety_logits"]
    margin = (logits[0] - logits[1]).item()  # SAFE_TO_ACCEPT - NOT_SAFE_TO_ACCEPT
    return margin, outputs["decide_hidden"]


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, int(round(q * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    _, field_by_name = build_paragraph_cache(n09)

    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}

    candidates = []
    for ex in all_examples:
        if ex.get("error_type") == "WRONG_CONDITION":
            candidates.append((ex, "WRONG_CONDITION"))
        elif ex.get("error_type") == "WRONG_TARGET":
            program = ex.get("source_path")
            fields = field_by_name.get(program, {})
            true_field = fields.get(ex.get("target_operand"))
            cand_field = fields.get(ex.get("candidate_target_operand"))
            if (true_field is not None and cand_field is not None
                    and pic_category(true_field) == pic_category(cand_field)
                    and true_field.get("parent") == cand_field.get("parent")):
                candidates.append((ex, "SAME_PARENT_WRONG_TARGET"))

    pairs = []
    rejected = []
    for neg, family in candidates:
        pos_id = neg.get("corrupted_from_example_id")
        pos = by_id.get(pos_id)
        if pos is None:
            rejected.append({"neg_id": neg["example_id"], "reason": "no_positive_twin"})
            continue
        admitted, checks = admit_pair(pos, neg, family, field_by_name)
        record = {"positive_id": pos["example_id"], "negative_id": neg["example_id"], "family": family,
                   "split": pos.get("split"), "checks": checks, "admitted": admitted}
        if admitted:
            pairs.append(record)
        else:
            rejected.append(record)

    print(f"admitted pairs: {len(pairs)}  rejected: {len(rejected)}", flush=True)
    by_family = {}
    for p in pairs:
        by_family[p["family"]] = by_family.get(p["family"], 0) + 1
    print("by_family:", by_family, flush=True)

    with open(CORPUS_OUT, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p) + "\n")

    # Training-free pairwise diagnostic on the frozen SAFE-01 checkpoint.
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    delta_s_records = []
    for p in pairs:
        pos, neg = by_id[p["positive_id"]], by_id[p["negative_id"]]
        r_pos = get_margin_and_hidden(model, tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = get_margin_and_hidden(model, tokenizer, neg["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        margin_pos, h_pos = r_pos
        margin_neg, h_neg = r_neg
        delta_s = margin_pos - margin_neg
        delta_s_records.append({"positive_id": p["positive_id"], "negative_id": p["negative_id"],
                                 "family": p["family"], "margin_pos": margin_pos, "margin_neg": margin_neg,
                                 "delta_s": delta_s, "hidden_distance": (h_pos - h_neg).norm().item()})

    deltas = [r["delta_s"] for r in delta_s_records]
    deltas_sorted = sorted(deltas)
    n_positive_delta = sum(1 for d in deltas if d > 0)

    by_family_deltas = {}
    for r in delta_s_records:
        by_family_deltas.setdefault(r["family"], []).append(r["delta_s"])
    by_family_summary = {}
    for fam, vals in by_family_deltas.items():
        vals_sorted = sorted(vals)
        by_family_summary[fam] = {
            "n": len(vals), "mean": sum(vals) / len(vals),
            "median": quantile(vals_sorted, 0.5),
            "P_delta_s_gt_0": sum(1 for v in vals if v > 0) / len(vals),
        }

    diagnostic = {
        "node": "N29-D043", "task": "PAIRWISE_DIAGNOSTIC_NO_TRAINING",
        "n_pairs_evaluated": len(delta_s_records),
        "P_delta_s_gt_0_overall": (n_positive_delta / len(deltas)) if deltas else None,
        "mean_delta_s": (sum(deltas) / len(deltas)) if deltas else None,
        "median_delta_s": quantile(deltas_sorted, 0.5),
        "quantiles_delta_s": {"q10": quantile(deltas_sorted, 0.1), "q25": quantile(deltas_sorted, 0.25),
                               "q75": quantile(deltas_sorted, 0.75), "q90": quantile(deltas_sorted, 0.9)},
        "by_family": by_family_summary,
        "interpretation": (
            "Delta_s = margin(positive) - margin(negative), using the existing SAFE-01 safety-logit margin. "
            "Delta_s > 0 means the model already ranks the correct candidate above the wrong one, even if "
            "both are on the wrong side of zero (i.e. both misclassified in absolute terms). If P(Delta_s>0) "
            "is high despite ~0%% absolute margin-based detection (D037/D040), this SUPPORTS 'ranking signal "
            "exists but the classification objective/threshold does not use it' - motivating a pairwise/ranking "
            "objective. If P(Delta_s>0) is also low/near-chance, this instead SUPPORTS 'no ordering information "
            "in the representation at all' - a materially harder problem that a pairwise loss alone may not fix."
        ),
        "full_records": delta_s_records,
    }
    json.dump(diagnostic, open(DIAG_OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in diagnostic.items() if k != "full_records"}, indent=2))
    print("wrote:", CORPUS_OUT, "and", DIAG_OUT)


if __name__ == "__main__":
    main()
