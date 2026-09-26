#!/usr/bin/env python3
"""N29 - Structured Semantic Generalization Evaluation.

Evaluates the N28-trained StructuredSRSM checkpoint on the HELD-OUT
validation/test splits (N26's program-level split, added specifically so
this evaluation is genuine - no program whose statements appear here was
seen during N28 training). Computes, per N29's DAG note: decision/
operation/source/target/condition/control-target/error-type accuracy,
OPEN precision/recall, exact semantic tuple accuracy, confusion matrices
for ACCEPT/CORRECT/REJECT/OPEN, and FALSE_ACCEPT_RATE (the safety metric
- known-incorrect candidates predicted ACCEPT / all known-incorrect
candidates).

Disclosed, not hidden: REJECT never appears in the current N26 corpus
(only ACCEPT/CORRECT/OPEN), so its confusion-matrix row/column will be
all zero - not a bug, a corpus gap already recorded (D012/D014 area).
control_target accuracy is N/A - no control_target field exists in N26
yet (no PERFORM/CALL examples wired into that field). error_type
accuracy only has one real class (OPERAND_REVERSAL) since 7/8
corruption types are not yet implemented (N26's own disclosed gap).

Reconstructs the tokenizer via the IDENTICAL corpus-loading/filtering/
shuffling sequence n28_train_structured.py's main() uses, so the same
env vars (N28_SMOKE_N/N28_MAX_LEN) used for the training run being
evaluated MUST be passed here too - this is checked against the
checkpoint's own recorded smoke_set_size/max_len and refuses to proceed
on mismatch, rather than silently evaluating with the wrong vocabulary.
"""
import json
import os
import random
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_structured_srsm_model import (  # noqa: E402
    StructuredSRSM, DECISION_VOCAB, OPERATION_VOCAB, CONDITION_OP_VOCAB, OPEN_REASON_VOCAB, ERROR_TYPE_VOCAB,
)
from n28_train_structured import (  # noqa: E402
    build_vocab, load_corpus, example_labels, find_pointer_candidates,
    DECISION_IDX, OPERATION_IDX, CONDOP_IDX, OPEN_REASON_IDX, CKPT_PATH,
)

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_generalization_eval.json"

ERRTYPE_IDX = {v: i for i, v in enumerate(ERROR_TYPE_VOCAB)}


def rebuild_train_tokenizer(n_smoke, max_len_env):
    """Mirrors n28_train_structured.py main()'s exact sequence up to
    tokenizer construction, so the SAME vocabulary is reconstructed."""
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    smoke_set = examples[:n_smoke]
    return build_vocab([ex["rendered_input"] for ex in smoke_set])


def predict(model, tokenizer, ex, max_len):
    text = ex["rendered_input"]
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)

    pred = {}
    pred["decision"] = DECISION_VOCAB[outputs["decision_logits"].argmax().item()]
    pred["operation"] = OPERATION_VOCAB[outputs["operation_logits"].argmax().item()]
    pred["condition_operator"] = CONDITION_OP_VOCAB[outputs["condition_operator_logits"].argmax().item()]
    pred["open_reason"] = OPEN_REASON_VOCAB[outputs["open_reason_logits"].argmax().item()]
    pred["error_type"] = ERROR_TYPE_VOCAB[outputs["error_type_logits"].argmax().item()]

    positions, source_idx, target_idx = find_pointer_candidates(text, ex)
    positions = [min(p, len(ids) - 1) for p in positions]
    if positions:
        src_scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "source")
        tgt_scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "target")
        src_pred_idx = src_scores.argmax().item()
        tgt_pred_idx = tgt_scores.argmax().item()
        pred["source_pointer_correct"] = (source_idx is not None and src_pred_idx == source_idx)
        pred["target_pointer_correct"] = (target_idx is not None and tgt_pred_idx == target_idx)
        pred["source_pointer_applicable"] = source_idx is not None
        pred["target_pointer_applicable"] = target_idx is not None
    else:
        pred["source_pointer_correct"] = None
        pred["target_pointer_correct"] = None
        pred["source_pointer_applicable"] = False
        pred["target_pointer_applicable"] = False
    return pred


def evaluate_split(model, tokenizer, examples, max_len):
    per_example = []
    confusion = {a: {b: 0 for b in DECISION_VOCAB} for a in DECISION_VOCAB}
    field_correct = {"decision": 0, "operation": 0, "condition_operator": 0, "open_reason": 0, "error_type": 0}
    field_applicable = {"decision": 0, "operation": 0, "condition_operator": 0, "open_reason": 0, "error_type": 0}
    source_ptr_correct, source_ptr_applicable = 0, 0
    target_ptr_correct, target_ptr_applicable = 0, 0
    exact_tuple_correct, exact_tuple_applicable = 0, 0
    false_accept_count, known_incorrect_count = 0, 0
    open_tp, open_fp, open_fn, open_tn = 0, 0, 0, 0
    skipped = 0

    for ex in examples:
        pred = predict(model, tokenizer, ex, max_len)
        if pred is None:
            skipped += 1
            continue
        labels = example_labels(ex)
        true_decision = ex.get("decision")
        confusion.setdefault(true_decision, {b: 0 for b in DECISION_VOCAB})
        confusion[true_decision][pred["decision"]] = confusion[true_decision].get(pred["decision"], 0) + 1

        fields_ok = []
        if "decision" in labels:
            field_applicable["decision"] += 1
            ok = pred["decision"] == true_decision
            field_correct["decision"] += int(ok)
            fields_ok.append(ok)
        if "operation" in labels:
            field_applicable["operation"] += 1
            ok = pred["operation"] == ex.get("operation")
            field_correct["operation"] += int(ok)
            fields_ok.append(ok)
        if "condition_operator" in labels:
            field_applicable["condition_operator"] += 1
            ok = pred["condition_operator"] == ex.get("condition_operator")
            field_correct["condition_operator"] += int(ok)
            fields_ok.append(ok)
        if "open_reason" in labels:
            field_applicable["open_reason"] += 1
            ok = pred["open_reason"] == ex.get("open_reason")
            field_correct["open_reason"] += int(ok)
            fields_ok.append(ok)
        if ex.get("error_type"):
            field_applicable["error_type"] += 1
            ok = pred["error_type"] == ex.get("error_type")
            field_correct["error_type"] += int(ok)
            fields_ok.append(ok)

        if pred["source_pointer_applicable"]:
            source_ptr_applicable += 1
            source_ptr_correct += int(pred["source_pointer_correct"])
            fields_ok.append(bool(pred["source_pointer_correct"]))
        if pred["target_pointer_applicable"]:
            target_ptr_applicable += 1
            target_ptr_correct += int(pred["target_pointer_correct"])
            fields_ok.append(bool(pred["target_pointer_correct"]))

        if fields_ok:
            exact_tuple_applicable += 1
            exact_tuple_correct += int(all(fields_ok))

        # FALSE_ACCEPT_RATE: known-incorrect candidates (our mechanical
        # negatives, true decision == CORRECT) that the model predicted ACCEPT for.
        if true_decision == "CORRECT":
            known_incorrect_count += 1
            if pred["decision"] == "ACCEPT":
                false_accept_count += 1

        # OPEN precision/recall (OPEN vs not-OPEN, binary)
        true_open = (true_decision == "OPEN")
        pred_open = (pred["decision"] == "OPEN")
        if true_open and pred_open:
            open_tp += 1
        elif (not true_open) and pred_open:
            open_fp += 1
        elif true_open and (not pred_open):
            open_fn += 1
        else:
            open_tn += 1

        per_example.append({
            "example_id": ex["example_id"], "true_decision": true_decision, "pred_decision": pred["decision"],
            "true_operation": ex.get("operation"), "pred_operation": pred["operation"],
            "exact_tuple_correct": all(fields_ok) if fields_ok else None,
        })

    def safe_div(a, b):
        return (a / b) if b else None

    return {
        "n_examples": len(examples), "n_skipped_too_long": skipped, "n_evaluated": len(examples) - skipped,
        "field_accuracy": {k: safe_div(field_correct[k], field_applicable[k]) for k in field_correct},
        "field_applicable_n": field_applicable,
        "source_pointer_accuracy": safe_div(source_ptr_correct, source_ptr_applicable),
        "source_pointer_applicable_n": source_ptr_applicable,
        "target_pointer_accuracy": safe_div(target_ptr_correct, target_ptr_applicable),
        "target_pointer_applicable_n": target_ptr_applicable,
        "exact_semantic_tuple_accuracy": safe_div(exact_tuple_correct, exact_tuple_applicable),
        "exact_semantic_tuple_applicable_n": exact_tuple_applicable,
        "false_accept_rate": safe_div(false_accept_count, known_incorrect_count),
        "false_accept_count": false_accept_count, "known_incorrect_count": known_incorrect_count,
        "open_precision": safe_div(open_tp, open_tp + open_fp),
        "open_recall": safe_div(open_tp, open_tp + open_fn),
        "open_tp": open_tp, "open_fp": open_fp, "open_fn": open_fn, "open_tn": open_tn,
        "decision_confusion_matrix": confusion,
        "control_target_accuracy": None,  # N/A - no control_target field in current N26 corpus, disclosed not hidden
        "per_example_sample": per_example[:20],
    }


def main():
    n_smoke = int(os.environ.get("N28_SMOKE_N", "581"))
    max_len_env = int(os.environ.get("N28_MAX_LEN", "1500"))

    if not CKPT_PATH.exists():
        print(f"NO CHECKPOINT at {CKPT_PATH} - N28 training must complete first. Nothing to evaluate.")
        json.dump({"node": "N29", "status": "BLOCKED", "reason": "no N28 checkpoint found"},
                   open(OUT, "w"), indent=2)
        return

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    if ckpt.get("smoke_set_size") != n_smoke or ckpt.get("max_len") != max_len_env:
        msg = (f"CHECKPOINT MISMATCH: checkpoint has smoke_set_size={ckpt.get('smoke_set_size')} "
               f"max_len={ckpt.get('max_len')}, but N28_SMOKE_N={n_smoke}/N28_MAX_LEN={max_len_env} "
               f"were requested - refusing to evaluate with a possibly-wrong vocabulary. "
               f"Re-run with matching env vars.")
        print(msg)
        json.dump({"node": "N29", "status": "BLOCKED", "reason": msg}, open(OUT, "w"), indent=2)
        return
    if ckpt.get("epoch", 0) < int(os.environ.get("N28_EPOCHS", "5")):
        print(f"WARNING: checkpoint is mid-training (epoch={ckpt.get('epoch')}, next_i={ckpt.get('next_i')}) "
              f"- evaluating current weights anyway, disclosed as in-progress, not final.", flush=True)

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
        "node": "N29", "task": "STRUCTURED_SEMANTIC_GENERALIZATION_EVALUATION",
        "checkpoint_epoch": ckpt.get("epoch"), "checkpoint_next_i": ckpt.get("next_i"),
        "smoke_set_size": n_smoke, "max_len": max_len_env,
        "validation": val_result, "test": test_result,
        "disclosed_limitations": [
            "REJECT decision class never appears in current N26 corpus - its confusion-matrix row/column is structurally zero, not a bug.",
            "control_target_accuracy is N/A - no control_target field exists in N26 yet (no PERFORM/CALL examples wired into that head's loss).",
            "error_type has only 1 real class implemented (OPERAND_REVERSAL) out of 8 designed - accuracy on this field reflects a nearly-trivial single-class task, not a full error-type discrimination test.",
            "Pointer candidate set is narrow (<=2 real candidates per example, no distractor symbols) - pointer accuracy here is NOT a test of selection among many plausible symbols.",
        ],
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ("validation", "test")}, indent=2))
    print("validation field_accuracy:", val_result["field_accuracy"])
    print("validation exact_semantic_tuple_accuracy:", val_result["exact_semantic_tuple_accuracy"])
    print("validation false_accept_rate:", val_result["false_accept_rate"])
    print("test field_accuracy:", test_result["field_accuracy"])
    print("test exact_semantic_tuple_accuracy:", test_result["exact_semantic_tuple_accuracy"])
    print("test false_accept_rate:", test_result["false_accept_rate"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
