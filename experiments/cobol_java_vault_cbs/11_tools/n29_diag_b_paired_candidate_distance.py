#!/usr/bin/env python3
"""N29-DIAG-B - Paired Counterfactual Candidate Distance Test.

Per ChatGPT's review of D023/D025 (relayed by the user, 2026-09-27):
for the SAME COBOL source/context, compare decide_hidden for the
CORRECT candidate (h+) vs a WRONG candidate (h-). If ||h+ - h-|| ~ 0,
the representation itself doesn't distinguish candidate validity - a
MORE fundamental problem than the decision head, unfixable by head/loss
changes alone. If the distance is real AND consistent, the
representation IS candidate-sensitive and the problem is more likely in
the head/objective (motivating N29-SAFE-01 with more confidence).

Zero new training required - uses each negative's own
corrupted_from_example_id to find its exact positive twin (same
<COBOL>/<LOCAL_FACTS>, only <CANDIDATE> differs), extracts decide_hidden
from an EXISTING checkpoint, and measures paired distance.

Runs this on BOTH the D020 (pre-hard-negative-expansion) and D025/
N29-IMB-02 (post-expansion) checkpoints, per the user's relayed
recommendation to compare hidden geometry across the two to see
whether hard-negative expansion changed the REPRESENTATION or just the
decision head's usage of it.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_structured_eval import rebuild_train_tokenizer  # noqa: E402
from n29_imb02_train import CKPT_PATH as IMB02_CKPT, MAX_LEN as IMB02_MAXLEN, N_SMOKE as IMB02_NSMOKE  # noqa: E402
from n28_train_structured import CKPT_PATH as N28_CKPT  # noqa: E402

import random  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_DIAG_B_paired_distance.json"

N28_MAXLEN, N28_NSMOKE = 1500, 581


def load_model(ckpt_path, tokenizer):
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(ckpt_path, map_location="cpu")
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model


def rebuild_tokenizer_for(n_smoke, max_len):
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len]
    smoke_set = examples[:n_smoke]
    from n28_train_structured import build_vocab
    return build_vocab([ex["rendered_input"] for ex in smoke_set])


def get_decide_hidden(model, tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    return outputs["decide_hidden"]


def analyze(model, tokenizer, max_len, all_examples, by_id):
    """For each negative with a real positive twin, compute
    ||h(positive) - h(negative)|| (candidate changes, context identical)
    and compare against a baseline: ||h(example_i) - h(example_j)|| for
    random UNRELATED example pairs (different context AND candidate) -
    the denominator of ChatGPT's candidate-sensitivity ratio S_cand."""
    pair_distances = []
    pair_details = []
    for ex in all_examples:
        pos_id = ex.get("corrupted_from_example_id")
        if not pos_id or pos_id not in by_id:
            continue
        pos = by_id[pos_id]
        h_pos = get_decide_hidden(model, tokenizer, pos["rendered_input"], max_len)
        h_neg = get_decide_hidden(model, tokenizer, ex["rendered_input"], max_len)
        if h_pos is None or h_neg is None:
            continue
        dist = (h_pos - h_neg).norm().item()
        pair_distances.append(dist)
        pair_details.append({"positive_id": pos_id, "negative_id": ex["example_id"],
                              "error_type": ex.get("error_type"), "distance": dist})

    # Baseline: random unrelated-example distances (different context).
    # Pre-filter by max_len FIRST (not after sampling) so the sample
    # actually yields ~50 valid pairs instead of mostly None (a real bug
    # in the first pass of this script - fixed here, disclosed not hidden).
    rng = random.Random(20260927)
    baseline_pool = [e for e in all_examples
                      if not e.get("corrupted_from_example_id") and len(e["rendered_input"]) <= max_len]
    rng.shuffle(baseline_pool)
    baseline_pool = baseline_pool[:400]
    baseline_distances = []
    attempts = 0
    while len(baseline_distances) < 50 and attempts < 200 and len(baseline_pool) >= 2:
        attempts += 1
        i, j = rng.sample(range(len(baseline_pool)), 2)
        h_i = get_decide_hidden(model, tokenizer, baseline_pool[i]["rendered_input"], max_len)
        h_j = get_decide_hidden(model, tokenizer, baseline_pool[j]["rendered_input"], max_len)
        if h_i is not None and h_j is not None:
            baseline_distances.append((h_i - h_j).norm().item())

    mean_pair = sum(pair_distances) / len(pair_distances) if pair_distances else None
    mean_baseline = sum(baseline_distances) / len(baseline_distances) if baseline_distances else None
    s_cand = (mean_pair / mean_baseline) if (mean_pair is not None and mean_baseline) else None

    by_error_type = {}
    for d in pair_details:
        by_error_type.setdefault(d["error_type"], []).append(d["distance"])
    by_error_type_summary = {k: {"n": len(v), "mean_distance": sum(v) / len(v), "min": min(v), "max": max(v)}
                              for k, v in by_error_type.items()}

    return {
        "n_pairs": len(pair_distances),
        "mean_paired_candidate_distance": mean_pair,
        "min_paired_distance": min(pair_distances) if pair_distances else None,
        "max_paired_distance": max(pair_distances) if pair_distances else None,
        "n_baseline_pairs": len(baseline_distances),
        "mean_baseline_unrelated_distance": mean_baseline,
        "candidate_sensitivity_ratio_S_cand": s_cand,
        "by_error_type": by_error_type_summary,
        "interpretation": (
            "S_cand << 1: decide_hidden barely reacts to candidate changes - representation-path problem"
            if (s_cand is not None and s_cand < 0.2) else
            "S_cand not small: representation IS candidate-sensitive - problem more likely in head/objective"
            if s_cand is not None else "insufficient data"
        ),
    }


def main():
    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}

    results = {}
    for name, ckpt_path, n_smoke, max_len in [
        ("N28_historical_D020", N28_CKPT, N28_NSMOKE, N28_MAXLEN),
        ("N29_IMB02_D025", IMB02_CKPT, IMB02_NSMOKE, IMB02_MAXLEN),
    ]:
        print(f"=== {name} ===", flush=True)
        tokenizer = rebuild_tokenizer_for(n_smoke, max_len)
        model = load_model(ckpt_path, tokenizer)
        result = analyze(model, tokenizer, max_len, all_examples, by_id)
        results[name] = result
        print(json.dumps(result, indent=2), flush=True)

    # direct comparison
    r1, r2 = results["N28_historical_D020"], results["N29_IMB02_D025"]
    comparison = {
        "mean_paired_distance_change": (
            (r2["mean_paired_candidate_distance"] - r1["mean_paired_candidate_distance"])
            if r1["mean_paired_candidate_distance"] and r2["mean_paired_candidate_distance"] else None
        ),
        "S_cand_change": (
            (r2["candidate_sensitivity_ratio_S_cand"] - r1["candidate_sensitivity_ratio_S_cand"])
            if r1["candidate_sensitivity_ratio_S_cand"] and r2["candidate_sensitivity_ratio_S_cand"] else None
        ),
    }
    out = {"node": "N29-DIAG-B", "results": results, "comparison": comparison}
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print("=== COMPARISON ===")
    print(json.dumps(comparison, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
