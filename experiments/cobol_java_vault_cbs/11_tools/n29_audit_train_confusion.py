#!/usr/bin/env python3
"""Phase N29-AUDIT (per Master Instruction Section 11/54).

Critical branch determination: does the model ALSO collapse on TRAIN
minority examples (decision=CORRECT/OPEN), or does it fit train fine
and only fail to generalize to held-out data?

    if TRAIN minority also collapses -> training/loss/data bug
    if TRAIN minority succeeds but heldout collapses -> generalization failure

Reuses n29_structured_eval.py's evaluate_split() UNCHANGED, applied to
the exact same 581-example TRAIN smoke_set used for training (not
held-out). Does not modify any existing N29 artifact - writes a
separate, clearly-named audit file.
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
from n29_structured_eval import (  # noqa: E402
    rebuild_train_tokenizer, evaluate_split, CKPT_PATH,
)
import random

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_AUDIT_train_confusion.json"


def main():
    n_smoke = 581
    max_len_env = 1500

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    assert ckpt.get("smoke_set_size") == n_smoke and ckpt.get("max_len") == max_len_env, \
        f"checkpoint config mismatch: {ckpt.get('smoke_set_size')}/{ckpt.get('max_len')}"
    assert ckpt.get("epoch") == 5 and ckpt.get("next_i") == 0, \
        f"checkpoint is not from the fully-completed run: epoch={ckpt.get('epoch')} next_i={ckpt.get('next_i')}"

    tokenizer = rebuild_train_tokenizer(n_smoke, max_len_env)
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    # Reconstruct the EXACT train smoke_set used by n28_train_structured.py's main()
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    smoke_set = examples[:n_smoke]
    print(f"train smoke_set reconstructed: {len(smoke_set)} examples (should be 581)")

    train_result = evaluate_split(model, tokenizer, smoke_set, max_len_env)

    out = {
        "node": "N29-AUDIT", "task": "TRAIN_CONFUSION_MATRIX_FOR_CRITICAL_BRANCH_DETERMINATION",
        "checkpoint_epoch": ckpt.get("epoch"), "checkpoint_next_i": ckpt.get("next_i"),
        "train": train_result,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "train"}, indent=2))
    print("TRAIN field_accuracy:", train_result["field_accuracy"])
    print("TRAIN exact_semantic_tuple_accuracy:", train_result["exact_semantic_tuple_accuracy"])
    print("TRAIN false_accept_rate:", train_result["false_accept_rate"],
          f"({train_result['false_accept_count']}/{train_result['known_incorrect_count']})")
    print("TRAIN open_recall:", train_result["open_recall"],
          f"(tp={train_result['open_tp']} fn={train_result['open_fn']})")
    print("TRAIN decision_confusion_matrix:", train_result["decision_confusion_matrix"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
