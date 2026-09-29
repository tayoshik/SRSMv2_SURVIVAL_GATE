#!/usr/bin/env python3
"""D052 - controlled magnitude sweep (MECHANISM_DIAGNOSTIC), pre-
registered in DECISION_LOG.md before results. Isolates perturbation
MAGNITUDE from DISTANCE, which D050/D051's real-family comparison
(WRONG_CONDITION vs WRONG_OPCODE) necessarily conflated with corruption
content/domain.

Embeds a controlled synthetic substitution (positive="A"*L vs
negative="B"*L, single-character-type repetition, no internal
delimiters - isolating raw length from the separate delimiter-density
question) into a REAL WRONG_CONDITION example's rendered COBOL context,
at a FIXED character-distance to <DECIDE>, varying ONLY the
substitution length L. This is a MECHANISM_DIAGNOSTIC (Section 21) -
not real-task generalization evidence.
"""
import json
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
OUT = FACT_GRAPH / "N29_D052_magnitude_sweep.json"

FIXED_DISTANCE_TO_DECIDE = 30  # characters, held constant across every condition
SWEEP_LENGTHS = [1, 2, 4, 8, 16, 32]


def build_variant(prefix_context, length):
    """prefix_context ends right where the differing span should start.
    Appends an L-character differing span, then pads with filler so the
    distance from the END of the differing span to <DECIDE> is fixed."""
    pos_span = "A" * length
    neg_span = "B" * length
    filler = "x" * FIXED_DISTANCE_TO_DECIDE
    suffix = f" {filler}\n<DECIDE>"
    return prefix_context + pos_span + suffix, prefix_context + neg_span + suffix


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


def main():
    all_examples = load_corpus()
    wc_examples = [e for e in all_examples if e.get("error_type") == "WRONG_CONDITION"]
    candidates = [e for e in wc_examples if len(e["rendered_input"]) <= 1000]
    if len(sys.argv) > 1 and sys.argv[1] == "all":
        base_examples = candidates
    else:
        base_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
        base_examples = [candidates[base_idx]]

    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_results = []
    for base_example in base_examples:
        text = base_example["rendered_input"]
        anchor = text.rfind("<CANDIDATE>")
        prefix_context = text[:anchor] + "<CANDIDATE> operation=CONDITION_TEST "
        print(f"=== base example: {base_example['example_id']}, prefix_context length: {len(prefix_context)} ===", flush=True)

        records = []
        for L in SWEEP_LENGTHS:
            pos_text, neg_text = build_variant(prefix_context, L)
            r_pos = get_margin_and_hidden(model, tokenizer, pos_text, MAX_LEN)
            r_neg = get_margin_and_hidden(model, tokenizer, neg_text, MAX_LEN)
            if r_pos is None or r_neg is None:
                print(f"  L={L}: SKIPPED (exceeds MAX_LEN)", flush=True)
                continue
            margin_pos, h_pos = r_pos
            margin_neg, h_neg = r_neg
            hidden_dist = (h_pos - h_neg).norm().item()
            margin_delta = margin_pos - margin_neg
            records.append({"L": L, "hidden_dist": hidden_dist, "margin_delta": margin_delta,
                             "total_len_pos": len(pos_text), "total_len_neg": len(neg_text)})
            print(f"  L={L}: hidden_dist={hidden_dist:.6f} margin_delta={margin_delta:.6f}", flush=True)

        dists = [r["hidden_dist"] for r in records]
        is_monotonic_nondecreasing = all(dists[i] <= dists[i + 1] + 1e-6 for i in range(len(dists) - 1)) if len(dists) > 1 else None
        n_increases = sum(1 for i in range(len(dists) - 1) if dists[i + 1] > dists[i])

        all_results.append({
            "base_example_id": base_example["example_id"], "prefix_context_length": len(prefix_context),
            "fixed_distance_to_decide": FIXED_DISTANCE_TO_DECIDE, "sweep_lengths": SWEEP_LENGTHS,
            "records": records, "is_monotonic_nondecreasing": is_monotonic_nondecreasing,
            "n_length_increases_out_of": f"{n_increases}/{len(dists) - 1}" if len(dists) > 1 else None,
            "min_hidden_dist": min(dists) if dists else None, "max_hidden_dist": max(dists) if dists else None,
        })

    n_monotonic = sum(1 for r in all_results if r["is_monotonic_nondecreasing"])
    max_across_examples = max(r["max_hidden_dist"] for r in all_results if r["max_hidden_dist"] is not None)
    min_across_examples = min(r["min_hidden_dist"] for r in all_results if r["min_hidden_dist"] is not None)

    result = {
        "node": "N29-D052", "task": "MECHANISM_DIAGNOSTIC_MAGNITUDE_SWEEP",
        "n_base_examples": len(base_examples),
        "n_monotonic_out_of": f"{n_monotonic}/{len(all_results)}",
        "hidden_dist_range_across_all_examples": [min_across_examples, max_across_examples],
        "context_effect_ratio_max_over_min": (max_across_examples / min_across_examples) if min_across_examples > 0 else None,
        "hypothesis_H_IQ006_MAGNITUDE": (
            "SUPPORTED (monotonic in most/all examples)" if n_monotonic >= len(all_results) * 0.8
            else "NOT SUPPORTED (monotonic relationship absent in most examples)"
        ),
        "per_example_results": all_results,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "per_example_results"}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
