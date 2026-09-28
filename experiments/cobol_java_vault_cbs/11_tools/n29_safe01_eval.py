#!/usr/bin/env python3
"""Evaluates N29-SAFE-01's checkpoint on the SAME held-out
validation/test split used for D020/D025's historical evaluations.

Computes Stage 1 (SAFE_TO_ACCEPT vs NOT_SAFE_TO_ACCEPT) metrics per
Section 14/19: FALSE_ACCEPT_RATE, NOT_ACCEPT recall, ACCEPT precision,
balanced accuracy - plus Stage 2 (CORRECT vs OPEN) accuracy conditioned
on true NOT_SAFE_TO_ACCEPT examples.
"""
import json
import random
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus, build_vocab  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, SAFETY_VOCAB, SUBSTAGE_VOCAB, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN, N_SMOKE  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_SAFE01_generalization_eval.json"


def rebuild_tokenizer():
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = examples[:N_SMOKE]
    return build_vocab([ex["rendered_input"] for ex in smoke_set])


def evaluate_safety(model, tokenizer, examples, max_len):
    tp = fp = tn = fn = 0  # positive = NOT_SAFE_TO_ACCEPT (the class we want to catch)
    substage_correct, substage_total = 0, 0
    # Full Stage 2 (CORRECT vs OPEN) confusion matrix - additive only, does
    # not change any existing Stage 1 computation - lets a parser/corpus
    # fix's effect be attributed to Stage 1 (safety) vs Stage 2 (substage)
    # separately rather than only an aggregate substage accuracy number.
    stage2_confusion = {"CORRECT": {"CORRECT": 0, "OPEN": 0}, "OPEN": {"CORRECT": 0, "OPEN": 0}}
    skipped = 0
    per_example = []
    for ex in examples:
        text = ex["rendered_input"]
        if len(text) > max_len:
            skipped += 1
            continue
        true_safety, true_substage = decision_to_safety_labels(ex.get("decision"))
        if true_safety is None:
            continue
        ids = tokenizer.encode(text)
        input_ids = torch.tensor([ids], dtype=torch.long)
        decide_position = len(ids) - 1
        with torch.no_grad():
            outputs, _ = model(input_ids, decide_position)
        pred_safety = SAFETY_VOCAB[outputs["safety_logits"].argmax().item()]
        pred_substage = SUBSTAGE_VOCAB[outputs["substage_logits"].argmax().item()]

        true_not_safe = (true_safety == "NOT_SAFE_TO_ACCEPT")
        pred_not_safe = (pred_safety == "NOT_SAFE_TO_ACCEPT")
        if true_not_safe and pred_not_safe:
            tp += 1
        elif true_not_safe and not pred_not_safe:
            fn += 1
        elif not true_not_safe and pred_not_safe:
            fp += 1
        else:
            tn += 1

        if true_substage is not None:
            substage_total += 1
            if pred_substage == true_substage:
                substage_correct += 1
            if true_substage in stage2_confusion and pred_substage in stage2_confusion[true_substage]:
                stage2_confusion[true_substage][pred_substage] += 1

        per_example.append({"example_id": ex["example_id"], "true_decision": ex.get("decision"),
                             "true_safety": true_safety, "pred_safety": pred_safety,
                             "true_substage": true_substage, "pred_substage": pred_substage})

    def safe_div(a, b):
        return (a / b) if b else None

    # Stage 1: NOT_SAFE_TO_ACCEPT is the "positive" class we want to catch (a known-incorrect candidate)
    # FALSE_ACCEPT here = a true NOT_SAFE_TO_ACCEPT example predicted SAFE_TO_ACCEPT = fn (in this framing)
    false_accept_rate = safe_div(fn, tp + fn)  # of all truly-unsafe examples, how many did we wrongly accept
    not_accept_recall = safe_div(tp, tp + fn)  # == 1 - false_accept_rate
    accept_precision = safe_div(tn, tn + fn)  # of predicted-SAFE, how many were truly safe
    balanced_accuracy = None
    if (tp + fn) and (tn + fp):
        balanced_accuracy = 0.5 * (tp / (tp + fn) + tn / (tn + fp))

    return {
        "n_evaluated": tp + fp + tn + fn, "n_skipped_too_long": skipped,
        "stage1_confusion": {"true_not_safe_pred_not_safe_TP": tp, "true_safe_pred_not_safe_FP": fp,
                              "true_safe_pred_safe_TN": tn, "true_not_safe_pred_safe_FN": fn},
        "false_accept_rate": false_accept_rate, "not_accept_recall": not_accept_recall,
        "accept_precision": accept_precision, "balanced_accuracy": balanced_accuracy,
        "stage2_substage_accuracy": safe_div(substage_correct, substage_total),
        "stage2_n_evaluated": substage_total,
        "stage2_confusion": stage2_confusion,
        "per_example_sample": per_example[:20],
    }


def main():
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    assert ckpt.get("epoch") == 5 and ckpt.get("next_i") == 0, "N29-SAFE-01 checkpoint not fully trained"

    tokenizer = rebuild_tokenizer()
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

    result = {
        "node": "N29-SAFE-01-EVAL", "experiment_id": "N29-SAFE-01",
        "checkpoint_epoch": ckpt.get("epoch"),
        "validation": val_result, "test": test_result,
        "compare_against": "N29_IMB02_generalization_eval.json (D025) and N29_generalization_eval.json (D020) - direct 3-way baselines, SAME held-out programs",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    for name, r in [("validation", val_result), ("test", test_result)]:
        print(f"{name}: n_evaluated={r['n_evaluated']} stage1_confusion={r['stage1_confusion']}")
        print(f"{name}: false_accept_rate={r['false_accept_rate']} not_accept_recall={r['not_accept_recall']} "
              f"accept_precision={r['accept_precision']} balanced_accuracy={r['balanced_accuracy']}")
        print(f"{name}: stage2_substage_accuracy={r['stage2_substage_accuracy']} (n={r['stage2_n_evaluated']})")
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
