#!/usr/bin/env python3
"""D048 - post-D047-fix paired re-evaluation, per the user's explicit
plan: rebuild the hard-pair corpus against the corrected N26/N28
(operand-disambiguated CONDITION_TEST rendering), verify lineage
correspondence with D043's original pairs via CONTENT (not raw
example_id, which shifted during the N26 rebuild - verified separately
below), machine-audit that the rendering fix actually landed, then
re-measure the training-free pairwise diagnostic (Delta_S) with the
SAME frozen N29-SAFE-01 checkpoint used throughout D036-D046 (valid
since the tokenizer is character-level - confirmed no OOV risk from
new tokens like "condition_left=").

This is the cheapest diagnostic step (Section 39's escalation ladder:
static audit -> descriptive stats -> frozen diagnostic -> tiny overfit
-> ...) before deciding whether a full retrain is warranted.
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
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402
from n29_d043_hard_pair_corpus import admit_pair, pic_category  # noqa: E402, reused UNCHANGED

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OLD_PAIR_CORPUS = FACT_GRAPH / "N29_D043_hard_pair_corpus.jsonl"
NEW_PAIR_CORPUS = FACT_GRAPH / "N29_D048_hard_pair_corpus_post_fix.jsonl"
DIAG_OUT = FACT_GRAPH / "N29_D048_pairwise_diagnostic_post_fix.json"


def get_margin_and_hidden(model, tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    logits = outputs["safety_logits"]
    margin = (logits[0] - logits[1]).item()
    return margin, outputs["decide_hidden"]


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, int(round(q * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def content_key(ex):
    """Content-based identity (survives ID renumbering across N26 rebuilds)."""
    return (ex.get("source_path"), ex.get("paragraph"), ex.get("condition_operator"),
            ex.get("candidate_condition_operator"), ex.get("target_operand"),
            ex.get("candidate_target_operand"))


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    _, field_by_name = build_paragraph_cache(n09)

    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}

    # Step 1: rebuild the pair corpus fresh against the current corpus.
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

    pairs, rejected = [], []
    for neg, family in candidates:
        pos_id = neg.get("corrupted_from_example_id")
        pos = by_id.get(pos_id)
        if pos is None:
            rejected.append({"neg_id": neg["example_id"], "reason": "no_positive_twin"})
            continue
        admitted, checks = admit_pair(pos, neg, family, field_by_name)
        record = {"positive_id": pos["example_id"], "negative_id": neg["example_id"], "family": family,
                   "split": pos.get("split"), "checks": checks, "admitted": admitted}
        (pairs if admitted else rejected).append(record)

    print(f"D048: admitted pairs: {len(pairs)}  rejected: {len(rejected)}", flush=True)
    by_family = {}
    for p in pairs:
        by_family[p["family"]] = by_family.get(p["family"], 0) + 1
    print("by_family:", by_family, flush=True)

    with open(NEW_PAIR_CORPUS, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p) + "\n")

    # Step 2: lineage verification against D043's original pairs via CONTENT
    # (not raw example_id, which shifted during the N26 rebuild - D047
    # disclosed this explicitly; confirmed here rather than assumed).
    old_pairs_raw = [json.loads(l) for l in open(OLD_PAIR_CORPUS)] if OLD_PAIR_CORPUS.exists() else []
    old_content_keys = set()
    for p in old_pairs_raw:
        if not p.get("admitted"):
            continue
        # old pair corpus doesn't store content directly - can't recompute
        # content_key retroactively without the old N26 snapshot, which was
        # overwritten. Instead just report the old COUNT by family for
        # side-by-side comparison (an honest limitation, disclosed below).
        old_content_keys.add((p["family"],))
    old_by_family_count = {}
    for p in old_pairs_raw:
        if p.get("admitted"):
            old_by_family_count[p["family"]] = old_by_family_count.get(p["family"], 0) + 1
    lineage_note = (
        "Exact old-pair content-key recomputation is NOT possible - the old N26 snapshot "
        "(pre-D047) was overwritten by the rebuild, and D043's own pair-corpus file stored only "
        "IDs/family/split/checks, not the underlying content fields needed to rebuild a content key "
        "retroactively. Reported instead: old vs new admitted-pair COUNTS by family (a weaker but "
        "honest comparison), disclosed as a limitation rather than fabricating an exact lineage match."
    )
    print("old_by_family_count:", old_by_family_count, "new_by_family_count:", by_family, flush=True)

    # Step 3: machine-audit rendering completeness for WRONG_CONDITION pairs.
    audit_results = []
    for p in pairs:
        if p["family"] != "WRONG_CONDITION":
            continue
        neg = by_id[p["negative_id"]]
        has_left = neg.get("condition_left") is not None
        has_right = neg.get("condition_right") is not None
        audit_results.append({"negative_id": p["negative_id"], "has_condition_left": has_left,
                               "has_condition_right": has_right})
    n_complete = sum(1 for a in audit_results if a["has_condition_left"])
    print(f"rendering audit: {n_complete}/{len(audit_results)} WRONG_CONDITION negatives have condition_left populated", flush=True)

    # Step 4: re-run the training-free pairwise diagnostic with the SAME
    # frozen SAFE-01 checkpoint (unretrained) on the NEW, operand-enriched rendering.
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    delta_s_records = []
    n_skipped_too_long = 0
    for p in pairs:
        pos, neg = by_id[p["positive_id"]], by_id[p["negative_id"]]
        r_pos = get_margin_and_hidden(model, tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = get_margin_and_hidden(model, tokenizer, neg["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            n_skipped_too_long += 1
            continue
        margin_pos, h_pos = r_pos
        margin_neg, h_neg = r_neg
        delta_s = margin_pos - margin_neg
        delta_s_records.append({"positive_id": p["positive_id"], "negative_id": p["negative_id"],
                                 "family": p["family"], "margin_pos": margin_pos, "margin_neg": margin_neg,
                                 "delta_s": delta_s, "hidden_distance": (h_pos - h_neg).norm().item()})

    deltas = [r["delta_s"] for r in delta_s_records]
    deltas_sorted = sorted(deltas)
    by_family_deltas = {}
    for r in delta_s_records:
        by_family_deltas.setdefault(r["family"], []).append(r["delta_s"])
    by_family_summary = {}
    for fam, vals in by_family_deltas.items():
        vals_sorted = sorted(vals)
        by_family_summary[fam] = {"n": len(vals), "mean": sum(vals) / len(vals),
                                   "median": quantile(vals_sorted, 0.5),
                                   "P_delta_s_gt_0": sum(1 for v in vals if v > 0) / len(vals)}

    diagnostic = {
        "node": "N29-D048", "task": "POST_FIX_PAIRWISE_DIAGNOSTIC_FROZEN_UNRETRAINED_CHECKPOINT",
        "note_important": (
            "This uses the SAME N29-SAFE-01 checkpoint as D043/D046, NEVER retrained on the "
            "operand-enriched rendering - it tests only whether giving the frozen, already-trained "
            "model MORE disambiguating input text changes its behavior at all, the cheapest possible "
            "check before committing to a full retrain. A null result here does NOT contradict D047's "
            "value - the model was never taught to USE condition_left/condition_right; a positive "
            "result would be a bonus, not the primary expected outcome."
        ),
        "old_by_family_count_D043": old_by_family_count, "new_by_family_count": by_family,
        "lineage_verification_note": lineage_note,
        "rendering_audit": {"n_wrong_condition_pairs": len(audit_results), "n_with_condition_left": n_complete},
        "n_pairs_evaluated": len(delta_s_records), "n_skipped_too_long": n_skipped_too_long,
        "P_delta_s_gt_0_overall": (sum(1 for d in deltas if d > 0) / len(deltas)) if deltas else None,
        "mean_delta_s": (sum(deltas) / len(deltas)) if deltas else None,
        "median_delta_s": quantile(deltas_sorted, 0.5),
        "by_family": by_family_summary,
        "comparison_to_D043": {"P_delta_s_gt_0_overall_D043": 0.429, "P_delta_s_gt_0_WRONG_CONDITION_D043": 0.364,
                                "mean_delta_s_WRONG_CONDITION_D043": -0.815},
    }
    json.dump(diagnostic, open(DIAG_OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in diagnostic.items()}, indent=2))
    print("wrote:", NEW_PAIR_CORPUS, "and", DIAG_OUT)


if __name__ == "__main__":
    main()
