#!/usr/bin/env python3
"""Evaluates D035's SAFE-01-FIXED-CORPUS checkpoint on the SAME held-out
validation/test split used for the original N29-SAFE-01 (D027/D028)
evaluation - identical protocol (n29_safe01_eval.py), the ONLY
difference being which checkpoint/tokenizer is loaded (D035's, built
from the D031b-corrected corpus). This lets D035's result be compared
directly against N29_SAFE01_generalization_eval.json (D028) to compute
the four delta metrics the user requested: DeltaFAR_parserfix,
DeltaNOT_ACCEPT_recall, Deltamargin_separation, DeltaCoverage.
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
from n29_d035_safe01_fixed_corpus_train import CKPT_PATH, MAX_LEN, N_SMOKE  # noqa: E402, reused UNCHANGED
from n29_safe01_eval import evaluate_safety  # noqa: E402, reused UNCHANGED

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D035_generalization_eval.json"


def rebuild_tokenizer_d035():
    import random
    from n28_train_structured import build_vocab as _build_vocab
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = examples[:N_SMOKE]
    return _build_vocab([ex["rendered_input"] for ex in smoke_set])


def main():
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    assert ckpt.get("epoch") == 5 and ckpt.get("next_i") == 0, \
        f"D035 checkpoint not fully trained yet: epoch={ckpt.get('epoch')} next_i={ckpt.get('next_i')}"

    tokenizer = rebuild_tokenizer_d035()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_examples = load_corpus()
    val_examples = [e for e in all_examples if e.get("split") == "validation"]
    test_examples = [e for e in all_examples if e.get("split") == "test"]
    print(f"validation examples: {len(val_examples)}, test examples: {len(test_examples)}", flush=True)

    val_result = evaluate_safety(model, tokenizer, val_examples, MAX_LEN)
    test_result = evaluate_safety(model, tokenizer, test_examples, MAX_LEN)

    # Direct comparison against the original SAFE-01 result (D028), read
    # from its own committed artifact rather than hardcoded, so this stays
    # correct if that file is ever regenerated.
    orig_path = FACT_GRAPH / "N29_SAFE01_generalization_eval.json"
    orig = json.load(open(orig_path)) if orig_path.exists() else None
    deltas = None
    if orig is not None:
        def delta_block(split):
            o, n = orig[split], (val_result if split == "validation" else test_result)
            return {
                "delta_FAR_parserfix": (n["false_accept_rate"] - o["false_accept_rate"])
                    if n["false_accept_rate"] is not None and o["false_accept_rate"] is not None else None,
                "delta_NOT_ACCEPT_recall": (n["not_accept_recall"] - o["not_accept_recall"])
                    if n["not_accept_recall"] is not None and o["not_accept_recall"] is not None else None,
                "delta_Coverage_n_evaluated": n["n_evaluated"] - o["n_evaluated"],
                "original_FAR": o["false_accept_rate"], "new_FAR": n["false_accept_rate"],
            }
        deltas = {"validation": delta_block("validation"), "test": delta_block("test")}

    result = {
        "node": "N29-D035-EVAL", "experiment_id": "SAFE-01-FIXED-CORPUS",
        "checkpoint_epoch": ckpt.get("epoch"),
        "validation": val_result, "test": test_result,
        "deltas_vs_original_SAFE01": deltas,
        "note": "margin/score-separation delta requires the D029-style risk-coverage sweep on THIS checkpoint - not computed here (this script mirrors D028's raw-argmax eval only); a follow-up entry will add the margin-separation comparison if pursued.",
        "compare_against": "N29_SAFE01_generalization_eval.json (D028) - IDENTICAL split/protocol, only the corpus (D031b fix) and resulting checkpoint differ",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    for name, r in [("validation", val_result), ("test", test_result)]:
        print(f"{name}: n_evaluated={r['n_evaluated']} stage1_confusion={r['stage1_confusion']}")
        print(f"{name}: false_accept_rate={r['false_accept_rate']} not_accept_recall={r['not_accept_recall']} "
              f"accept_precision={r['accept_precision']} balanced_accuracy={r['balanced_accuracy']}")
    if deltas:
        print("deltas_vs_original_SAFE01:", json.dumps(deltas, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
