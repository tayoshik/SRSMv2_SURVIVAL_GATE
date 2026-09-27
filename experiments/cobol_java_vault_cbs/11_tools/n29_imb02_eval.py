#!/usr/bin/env python3
"""Evaluates N29-IMB-02's checkpoint on the SAME held-out validation/test
split used for D020's historical N29 evaluation. Reuses
n29_structured_eval.py's evaluate_split() unchanged.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))
import torch  # noqa: E402

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402
from n28_train_structured import load_corpus, build_vocab  # noqa: E402
from n29_structured_eval import evaluate_split  # noqa: E402
from n29_imb02_train import CKPT_PATH, MAX_LEN, N_SMOKE  # noqa: E402

import random  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_IMB02_generalization_eval.json"


def rebuild_tokenizer():
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = examples[:N_SMOKE]
    return build_vocab([ex["rendered_input"] for ex in smoke_set])


def main():
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    assert ckpt.get("epoch") == 5 and ckpt.get("next_i") == 0, "N29-IMB-02 checkpoint not fully trained"

    tokenizer = rebuild_tokenizer()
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

    val_result = evaluate_split(model, tokenizer, val_examples, MAX_LEN)
    test_result = evaluate_split(model, tokenizer, test_examples, MAX_LEN)

    result = {
        "node": "N29-IMB-02-EVAL", "experiment_id": "N29-IMB-02",
        "checkpoint_epoch": ckpt.get("epoch"),
        "validation": val_result, "test": test_result,
        "compare_against": "N29_generalization_eval.json (D020's historical result, SAME held-out split; NOTE: val/test example COUNTS now differ from D020 because N26 was expanded with new negatives - but D020's evaluation used validation=357/test=342 total pool BEFORE this expansion added held-out negatives too; see D025 for the exact accounting.)",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    for split_name, r in [("validation", val_result), ("test", test_result)]:
        print(f"{split_name} n_evaluated:", r["n_evaluated"])
        print(f"{split_name} field_accuracy:", r["field_accuracy"])
        print(f"{split_name} exact_semantic_tuple_accuracy:", r["exact_semantic_tuple_accuracy"])
        print(f"{split_name} false_accept_rate:", r["false_accept_rate"],
              f"({r['false_accept_count']}/{r['known_incorrect_count']})")
        print(f"{split_name} open_recall:", r["open_recall"], f"(tp={r['open_tp']} fn={r['open_fn']})")
        print(f"{split_name} confusion:", r["decision_confusion_matrix"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
