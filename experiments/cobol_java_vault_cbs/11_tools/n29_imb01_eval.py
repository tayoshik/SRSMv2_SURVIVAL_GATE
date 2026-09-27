#!/usr/bin/env python3
"""Evaluates N29-IMB-01's checkpoint on the SAME held-out validation/test
split used for D020's historical N29 evaluation - reuses
n29_structured_eval.py's evaluate_split()/rebuild_train_tokenizer()
UNCHANGED, only pointing at the new experiment's checkpoint. Does not
touch the historical N29_generalization_eval.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))
import torch  # noqa: E402

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_structured_eval import rebuild_train_tokenizer, evaluate_split  # noqa: E402
from n29_imb01_train import CKPT_PATH  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_IMB01_generalization_eval.json"


def main():
    n_smoke, max_len_env = 581, 1500
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    assert ckpt.get("epoch") == 5 and ckpt.get("next_i") == 0, "N29-IMB-01 checkpoint not fully trained"

    tokenizer = rebuild_train_tokenizer(n_smoke, max_len_env)
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    all_examples = load_corpus()
    val_examples = [e for e in all_examples if e.get("split") == "validation"]
    test_examples = [e for e in all_examples if e.get("split") == "test"]
    print(f"validation examples: {len(val_examples)}, test examples: {len(test_examples)}", flush=True)

    val_result = evaluate_split(model, tokenizer, val_examples, max_len_env)
    test_result = evaluate_split(model, tokenizer, test_examples, max_len_env)

    result = {
        "node": "N29-IMB-01-EVAL", "experiment_id": "N29-IMB-01",
        "checkpoint_epoch": ckpt.get("epoch"),
        "decision_class_weights": {"ACCEPT": 1.0, "CORRECT": 8.0, "REJECT": 1.0, "OPEN": 5.0},
        "validation": val_result, "test": test_result,
        "compare_against": "N29_generalization_eval.json (D020's historical result, SAME held-out split)",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print("validation field_accuracy:", val_result["field_accuracy"])
    print("validation exact_semantic_tuple_accuracy:", val_result["exact_semantic_tuple_accuracy"])
    print("validation false_accept_rate:", val_result["false_accept_rate"],
          f"({val_result['false_accept_count']}/{val_result['known_incorrect_count']})")
    print("validation open_recall:", val_result["open_recall"],
          f"(tp={val_result['open_tp']} fn={val_result['open_fn']})")
    print("validation confusion:", val_result["decision_confusion_matrix"])
    print("test field_accuracy:", test_result["field_accuracy"])
    print("test exact_semantic_tuple_accuracy:", test_result["exact_semantic_tuple_accuracy"])
    print("test false_accept_rate:", test_result["false_accept_rate"],
          f"({test_result['false_accept_count']}/{test_result['known_incorrect_count']})")
    print("test open_recall:", test_result["open_recall"],
          f"(tp={test_result['open_tp']} fn={test_result['open_fn']})")
    print("test confusion:", test_result["decision_confusion_matrix"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
