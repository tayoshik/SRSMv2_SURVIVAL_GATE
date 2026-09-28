#!/usr/bin/env python3
"""D050 - IQ-006 cross-family validation (WRONG_OPCODE), pre-registered
in DECISION_LOG.md before results. Tests whether D049's readout-
distance sensitivity finding (established via controlled ablation on
a SINGLE WRONG_CONDITION pair) generalizes to WRONG_OPCODE, whose
discriminating field (`operation=`) is currently rendered FIRST in
the <CANDIDATE> line - the opposite extreme from D049's fix.

For every resolvable WRONG_OPCODE pair, measures on the frozen,
UNMODIFIED N29-SAFE-01 checkpoint:
  - character distance from the corrupted field to <DECIDE>
  - token distance (checked separately, not assumed == char distance)
  - decide_hidden L2 distance (current operation-first rendering)
  - decide_hidden L2 distance (test variant: operation moved LAST)
  - Stage-1 margin delta for both

Does NOT modify n28_render_corpus_inputs.py's actual candidate_line()
in this pass - the reordered variant is constructed locally, in
memory, purely for this diagnostic, per Section 25's explicit caution
against turning the renderer into an unprincipled per-type patchwork
before a stable general policy is justified by evidence.
"""
import json
import re
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D050_wrong_opcode_reachability.json"


def reorder_operation_last(text):
    """Constructs the operation-last variant purely in memory - does
    NOT modify the renderer. Matches D049's exact ablation methodology."""
    m = re.search(r"operation=(\S+) (source_operand=\S+ )?(target_operand=\S+ )?", text)
    if not m:
        return None
    op_part = f"operation={m.group(1)}"
    rest_parts = [p for p in (m.group(2), m.group(3)) if p]
    new_frag = "".join(rest_parts) + op_part
    return text[:m.start()] + new_frag + " " + text[m.end():]


def get_margin_and_hidden(model, tokenizer, text, max_len):
    if text is None or len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    logits = outputs["safety_logits"]
    margin = (logits[0] - logits[1]).item()
    return margin, outputs["decide_hidden"], ids


def char_and_token_distance_to_decide(text, field_match_str, tokenizer):
    idx = text.find(field_match_str)
    if idx == -1:
        return None, None
    decide_idx = text.rfind("<DECIDE>")
    char_dist = decide_idx - (idx + len(field_match_str))
    ids_before_decide = tokenizer.encode(text[:decide_idx])
    ids_up_to_field_end = tokenizer.encode(text[:idx + len(field_match_str)])
    token_dist = len(ids_before_decide) - len(ids_up_to_field_end)
    return char_dist, token_dist


def main():
    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}
    wo_negatives = [e for e in all_examples if e.get("error_type") == "WRONG_OPCODE"]
    print(f"total WRONG_OPCODE negatives: {len(wo_negatives)}", flush=True)

    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    records = []
    for neg in wo_negatives:
        pos_id = neg.get("corrupted_from_example_id")
        pos = by_id.get(pos_id)
        if pos is None:
            continue
        pos_text, neg_text = pos["rendered_input"], neg["rendered_input"]
        if len(pos_text) > MAX_LEN or len(neg_text) > MAX_LEN:
            continue

        cand_op = neg.get("candidate_operation")
        char_dist, token_dist = char_and_token_distance_to_decide(neg_text, f"operation={cand_op}", tokenizer)

        r_pos = get_margin_and_hidden(model, tokenizer, pos_text, MAX_LEN)
        r_neg = get_margin_and_hidden(model, tokenizer, neg_text, MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        margin_pos, h_pos, _ = r_pos
        margin_neg, h_neg, _ = r_neg
        current_hidden_dist = (h_pos - h_neg).norm().item()
        current_margin_delta = margin_pos - margin_neg

        pos_reordered = reorder_operation_last(pos_text)
        neg_reordered = reorder_operation_last(neg_text)
        r_pos_reord = get_margin_and_hidden(model, tokenizer, pos_reordered, MAX_LEN)
        r_neg_reord = get_margin_and_hidden(model, tokenizer, neg_reordered, MAX_LEN)
        reordered_hidden_dist = reordered_margin_delta = None
        if r_pos_reord is not None and r_neg_reord is not None:
            margin_pos_r, h_pos_r, _ = r_pos_reord
            margin_neg_r, h_neg_r, _ = r_neg_reord
            reordered_hidden_dist = (h_pos_r - h_neg_r).norm().item()
            reordered_margin_delta = margin_pos_r - margin_neg_r

        records.append({
            "positive_id": pos["example_id"], "negative_id": neg["example_id"],
            "char_distance_to_decide_current": char_dist, "token_distance_to_decide_current": token_dist,
            "current_hidden_dist": current_hidden_dist, "current_margin_delta": current_margin_delta,
            "reordered_hidden_dist": reordered_hidden_dist, "reordered_margin_delta": reordered_margin_delta,
        })
        print(f"  {neg['example_id']}: char_dist={char_dist} token_dist={token_dist} "
              f"current_hidden_dist={current_hidden_dist:.4f} reordered_hidden_dist={reordered_hidden_dist}", flush=True)

    n = len(records)
    mean_current = sum(r["current_hidden_dist"] for r in records) / n if n else None
    reord_vals = [r["reordered_hidden_dist"] for r in records if r["reordered_hidden_dist"] is not None]
    mean_reordered = sum(reord_vals) / len(reord_vals) if reord_vals else None

    result = {
        "node": "N29-D050", "task": "IQ006_CROSS_FAMILY_VALIDATION_WRONG_OPCODE",
        "n_pairs_evaluated": n,
        "mean_current_hidden_dist_operation_first": mean_current,
        "mean_reordered_hidden_dist_operation_last": mean_reordered,
        "hypothesis_H_IQ006_GEN": (
            "SUPPORTED (reordering increased mean hidden_dist substantially)" if (mean_reordered is not None and mean_current is not None and mean_reordered > mean_current * 1.5)
            else "NOT SUPPORTED (reordering did not substantially increase mean hidden_dist - current rendering already shows comparable or higher sensitivity)"
        ),
        "comparison_to_D049_single_pair_ablation": {"WRONG_CONDITION_operator_near_end": 0.0891,
                                                       "WRONG_CONDITION_operator_pushed_back": 0.0,
                                                       "WRONG_CONDITION_operator_last": 12.8884},
        "records": records,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "records"}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
