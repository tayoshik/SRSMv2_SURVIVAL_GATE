#!/usr/bin/env python3
"""D040 (Track C, parallel to D035's training - no new training required):
finer sub-categorization of D033-A's "same_type_different_symbol" WRONG_TARGET
tier (the hard negatives a PIC/type validator like V6 cannot ever catch),
per the new Master Instruction's Section 13.

D033-A already showed 35.2% of real WRONG_TARGET corruptions are
same-type-different-symbol. This script splits that tier further using
ONLY N09's existing qualification structure (fq_name/parent chain) - no
new semantics invented:

  - "same_parent": true and candidate targets share the SAME immediate
    parent group (the qualification context is IDENTICAL, only the leaf
    field differs) - Section 13's "same-type structurally valid but
    semantically wrong target", the genuinely hardest tier, since even a
    qualification-aware validator cannot distinguish these two candidates
    structurally.
  - "different_parent": true and candidate belong to different groups
    (a coarser qualification/scope difference a smarter validator might
    exploit, e.g. checking whether the candidate is even a sibling field
    in the same record).

For the "same_parent" (hardest) subset specifically, measures decide_hidden
distance and Stage-1 margin on the frozen N29-SAFE-01 checkpoint (D027/
D028), reusing D026/D036's exact paired-distance methodology - this is
the SRSM/Transformer semantic-reasoning benchmark candidate Section 13
asks for, characterized before any new training.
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
from n28_render_corpus_inputs import build_paragraph_cache  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D040_wrong_target_hard_tier_analysis.json"


def pic_category(field):
    if field is None:
        return None
    if field.get("pic") is None:
        return "GROUP"
    kind = field["pic"]["kind"]
    if kind == "DECIMAL":
        signed = "SIGNED" if field["pic"].get("signed") else "UNSIGNED"
        return f"DECIMAL_{signed}"
    return "STRING"


def classify_pair(true_field, candidate_field):
    if true_field is None or candidate_field is None:
        return "unresolvable"
    if pic_category(true_field) != pic_category(candidate_field):
        return "wrong_type"
    if true_field.get("parent") == candidate_field.get("parent"):
        return "same_type_same_parent"
    return "same_type_different_parent"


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
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    _, field_by_name = build_paragraph_cache(n09)

    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}
    wrong_target = [e for e in all_examples if e.get("error_type") == "WRONG_TARGET"]
    print(f"total WRONG_TARGET examples: {len(wrong_target)}", flush=True)

    subtype_counts = {}
    same_parent_examples = []
    for ex in wrong_target:
        program = ex.get("source_path")
        fields = field_by_name.get(program, {})
        true_field = fields.get(ex.get("target_operand"))
        cand_field = fields.get(ex.get("candidate_target_operand"))
        subtype = classify_pair(true_field, cand_field)
        subtype_counts[subtype] = subtype_counts.get(subtype, 0) + 1
        if subtype == "same_type_same_parent":
            same_parent_examples.append(ex)

    print(f"same_type_same_parent (hardest tier): {len(same_parent_examples)}", flush=True)

    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    records = []
    for ex in same_parent_examples:
        pos_id = ex.get("corrupted_from_example_id")
        if not pos_id or pos_id not in by_id:
            continue
        pos = by_id[pos_id]
        r_pos = get_decide_hidden(model, tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = get_decide_hidden(model, tokenizer, ex["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        h_pos, _ = r_pos
        h_neg, logits_neg = r_neg
        hidden_distance = (h_pos - h_neg).norm().item()
        margin_neg = (logits_neg[0] - logits_neg[1]).item()
        records.append({"example_id": ex["example_id"], "hidden_distance": hidden_distance,
                         "stage1_margin_on_negative": margin_neg, "split": ex.get("split")})

    mean_hidden_distance = sum(r["hidden_distance"] for r in records) / len(records) if records else None
    mean_margin = sum(r["stage1_margin_on_negative"] for r in records) / len(records) if records else None
    n_still_safe = sum(1 for r in records if r["stage1_margin_on_negative"] > 0)

    # Same-checkpoint baseline (D026/D036 methodology) for an apples-to-apples S_cand.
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
    s_cand = (mean_hidden_distance / mean_baseline) if (mean_hidden_distance is not None and mean_baseline) else None

    out = {
        "node": "N29-D040", "task": "WRONG_TARGET_HARD_TIER_ANALYSIS",
        "n_total_wrong_target": len(wrong_target),
        "subtype_counts": subtype_counts,
        "n_same_parent_analyzed": len(records),
        "mean_hidden_distance_hardest_tier": mean_hidden_distance,
        "n_baseline_pairs": len(baseline_distances),
        "mean_baseline_unrelated_distance_same_checkpoint": mean_baseline,
        "S_cand_WRONG_TARGET_same_parent_on_SAFE01_checkpoint": s_cand,
        "mean_stage1_margin_on_negative": mean_margin,
        "n_still_predicted_SAFE_TO_ACCEPT (margin>0)": n_still_safe,
        "fraction_still_predicted_safe": n_still_safe / len(records) if records else None,
        "comparison": "D036/D037's WRONG_CONDITION S_cand=0.372, fraction_still_safe=1.0 (11/11) - compare against this same-parent WRONG_TARGET tier to see whether it is a comparably hard blind spot or a distinct failure mode",
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(out, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
