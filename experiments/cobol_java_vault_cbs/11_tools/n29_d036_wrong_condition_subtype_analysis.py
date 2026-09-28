#!/usr/bin/env python3
"""D036 (parallel, no training required) - WRONG_CONDITION subtype
analysis, per the user's relayed review: classify by which relational
operator pair was substituted, and correlate against the ALREADY-
TRAINED (D027/D028) N29-SAFE-01 checkpoint's candidate-hidden-distance
(reusing D026's paired-candidate-distance methodology, restricted to
error_type=="WRONG_CONDITION") to test the hypothesis:

    semantic difference is large (GT vs LE flips the outcome)
    while representational difference is small (short string edit,
    e.g. "GT" -> "GE")

If confirmed, WRONG_CONDITION is the strongest candidate for a
pairwise/contrastive objective (D037), since ordinary classification
loss on a barely-separated representation is exactly the regime where
such objectives tend to help most.
"""
import json
import random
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
OUT = FACT_GRAPH / "N29_D036_wrong_condition_subtype_analysis.json"


def edit_distance(a, b):
    if a is None or b is None:
        return None
    if a == b:
        return 0
    la, lb = len(a), len(b)
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[la][lb]


def get_decide_hidden(model, tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    return outputs["decide_hidden"], outputs["safety_logits"]


def main():
    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}
    wrong_cond = [e for e in all_examples if e.get("error_type") == "WRONG_CONDITION"]
    print(f"total WRONG_CONDITION examples: {len(wrong_cond)}", flush=True)

    subtype_counts = {}
    for ex in wrong_cond:
        true_op = ex.get("condition_operator")
        cand_op = ex.get("candidate_condition_operator")
        key = f"{true_op}_vs_{cand_op}"
        subtype_counts[key] = subtype_counts.get(key, 0) + 1

    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    records = []
    for ex in wrong_cond:
        pos_id = ex.get("corrupted_from_example_id")
        if not pos_id or pos_id not in by_id:
            continue
        pos = by_id[pos_id]
        r_pos = get_decide_hidden(model, tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = get_decide_hidden(model, tokenizer, ex["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        h_pos, logits_pos = r_pos
        h_neg, logits_neg = r_neg
        hidden_distance = (h_pos - h_neg).norm().item()
        margin_neg = (logits_neg[0] - logits_neg[1]).item()  # SAFE_TO_ACCEPT - NOT_SAFE_TO_ACCEPT logit for the negative
        edit_dist = edit_distance(ex.get("condition_operator"), ex.get("candidate_condition_operator"))
        records.append({
            "example_id": ex["example_id"], "true_op": ex.get("condition_operator"),
            "candidate_op": ex.get("candidate_condition_operator"),
            "textual_edit_distance": edit_dist, "hidden_distance": hidden_distance,
            "stage1_margin_on_negative": margin_neg,
            "split": ex.get("split"),
        })

    mean_hidden_distance = sum(r["hidden_distance"] for r in records) / len(records) if records else None
    mean_margin_on_negative = sum(r["stage1_margin_on_negative"] for r in records) / len(records) if records else None
    n_still_predicted_safe = sum(1 for r in records if r["stage1_margin_on_negative"] > 0)

    # Same-checkpoint baseline (D026's exact methodology): random unrelated-
    # example decide_hidden distances, so mean_hidden_distance above can be
    # expressed as an S_cand-style ratio - a raw distance alone is not
    # comparable across different checkpoints/architectures.
    rng = random.Random(20260927)
    baseline_pool = [e for e in all_examples
                      if not e.get("corrupted_from_example_id") and len(e["rendered_input"]) <= MAX_LEN]
    rng.shuffle(baseline_pool)
    baseline_pool = baseline_pool[:400]
    baseline_distances = []
    attempts = 0
    while len(baseline_distances) < 50 and attempts < 200 and len(baseline_pool) >= 2:
        attempts += 1
        i, j = rng.sample(range(len(baseline_pool)), 2)
        r_i = get_decide_hidden(model, tokenizer, baseline_pool[i]["rendered_input"], MAX_LEN)
        r_j = get_decide_hidden(model, tokenizer, baseline_pool[j]["rendered_input"], MAX_LEN)
        if r_i is not None and r_j is not None:
            baseline_distances.append((r_i[0] - r_j[0]).norm().item())
    mean_baseline = sum(baseline_distances) / len(baseline_distances) if baseline_distances else None
    s_cand_wrong_condition = (mean_hidden_distance / mean_baseline) if (mean_hidden_distance is not None and mean_baseline) else None

    out = {
        "node": "N29-D036", "task": "WRONG_CONDITION_SUBTYPE_ANALYSIS",
        "n_total": len(wrong_cond), "n_analyzed": len(records),
        "subtype_counts": subtype_counts,
        "mean_hidden_distance_pos_vs_neg": mean_hidden_distance,
        "n_baseline_pairs": len(baseline_distances),
        "mean_baseline_unrelated_distance_same_checkpoint": mean_baseline,
        "S_cand_WRONG_CONDITION_on_SAFE01_checkpoint": s_cand_wrong_condition,
        "mean_stage1_margin_on_negative": mean_margin_on_negative,
        "n_still_predicted_SAFE_TO_ACCEPT (margin>0)": n_still_predicted_safe,
        "fraction_still_predicted_safe": n_still_predicted_safe / len(records) if records else None,
        "hypothesis_test": (
            "compare mean_hidden_distance_pos_vs_neg here against D026's overall corpus S_cand baseline "
            "and D032's other error_type hidden distances - if WRONG_CONDITION's hidden_distance is "
            "small relative to other corruption types AND margin remains predominantly positive "
            "(still predicts SAFE), this supports 'semantic difference is large, representational "
            "difference is small' - motivating a pairwise/contrastive objective (D037) rather than "
            "further threshold/validator work for this specific corruption class."
        ),
        "records_sample": records[:15],
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "records_sample"}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
