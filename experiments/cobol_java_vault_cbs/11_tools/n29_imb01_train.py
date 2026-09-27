#!/usr/bin/env python3
"""N29-IMB-01 - moderate class-weighted decision loss (Master Instruction
Section 13).

A NEW, separately-identified experiment - does NOT modify
n28_train_structured.py or any historical N28/N29 artifact. Reuses its
shared, UNCHANGED helper functions (load_corpus, build_vocab,
example_labels, find_pointer_candidates, GRAD_CLIP) by import, and
reimplements ONLY training_step()/main() with ONE change: the decision
cross-entropy loss is class-weighted.

Frozen identical to the historical N28 run (D017/D019/D020's checkpoint)
per Section 13's explicit requirement - same train split, same
validation/test split, same seed (20260927), same model architecture
(SRSMConfigPresets.tiny(), softmax normalization), same optimizer
(AdamW lr=1e-3), same epochs (5), same max_len (1500), same
N28_SMOKE_N (581). The ONLY changed variable is DECISION_CLASS_WEIGHTS.

Candidate baseline weighting per Section 13 (moderate, not extreme
inverse-frequency): ACCEPT=1.0, OPEN=5.0, CORRECT=8.0. REJECT never
appears in the corpus (weight irrelevant, set to 1.0 for completeness).
"""
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM, DECISION_VOCAB  # noqa: E402
from n28_train_structured import (  # noqa: E402
    load_corpus, build_vocab, example_labels, find_pointer_candidates, GRAD_CLIP,
)

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_IMB01_training_result.json"
CKPT_PATH = FACT_GRAPH.parent.parent / "12_checkpoints" / "n29_imb01" / "checkpoint.pt"

DECISION_IDX = {v: i for i, v in enumerate(DECISION_VOCAB)}
# Moderate baseline per Section 13 - NOT tuned against results, chosen
# before running, documented here and in DECISION_LOG D022.
DECISION_CLASS_WEIGHTS = {"ACCEPT": 1.0, "CORRECT": 8.0, "REJECT": 1.0, "OPEN": 5.0}
DECISION_WEIGHT_TENSOR = torch.tensor([DECISION_CLASS_WEIGHTS[v] for v in DECISION_VOCAB], dtype=torch.float32)


def training_step(model, optimizer, tokenizer, ex, max_len=2000):
    text = ex["rendered_input"]
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1

    labels = example_labels(ex)
    if not labels:
        return None

    optimizer.zero_grad()
    outputs, _ = model(input_ids, decide_position)
    losses = []
    if "decision" in labels:
        # THE ONLY CHANGE vs n28_train_structured.py's training_step():
        # weighted cross-entropy for the decision head.
        losses.append(F.cross_entropy(outputs["decision_logits"].unsqueeze(0),
                                        torch.tensor([labels["decision"]]),
                                        weight=DECISION_WEIGHT_TENSOR))
    if "operation" in labels:
        losses.append(F.cross_entropy(outputs["operation_logits"].unsqueeze(0),
                                        torch.tensor([labels["operation"]])))
    positions, source_idx, target_idx = find_pointer_candidates(text, ex)
    positions = [min(p, len(ids) - 1) for p in positions]
    if positions:
        if source_idx is not None:
            scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "source")
            losses.append(F.cross_entropy(scores.unsqueeze(0), torch.tensor([source_idx])))
        if target_idx is not None:
            scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], positions, "target")
            losses.append(F.cross_entropy(scores.unsqueeze(0), torch.tensor([target_idx])))
    if "condition_operator" in labels:
        losses.append(F.cross_entropy(outputs["condition_operator_logits"].unsqueeze(0),
                                        torch.tensor([labels["condition_operator"]])))
    if "open_reason" in labels:
        losses.append(F.cross_entropy(outputs["open_reason_logits"].unsqueeze(0),
                                        torch.tensor([labels["open_reason"]])))
    loss = sum(losses) / len(losses)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP)
    optimizer.step()
    return loss.item()


def main():
    torch.manual_seed(20260927)
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    max_len_env = 1500
    examples = [e for e in examples if len(e["rendered_input"]) <= max_len_env]
    n_smoke = 581
    smoke_set = examples[:n_smoke]
    print(f"N29-IMB-01: train-split, smoke_set_size={len(smoke_set)} max_len={max_len_env} "
          f"decision_class_weights={DECISION_CLASS_WEIGHTS}", flush=True)

    tokenizer = build_vocab([ex["rendered_input"] for ex in smoke_set])
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, tokenizer.vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    n_epochs = 5
    losses = []
    epoch_losses = []
    skipped = 0
    start_epoch, start_i = 0, 0

    if CKPT_PATH.exists():
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        if ckpt.get("smoke_set_size") == len(smoke_set) and ckpt.get("max_len") == max_len_env:
            model.load_state_dict(ckpt["model_state"])
            optimizer.load_state_dict(ckpt["optimizer_state"])
            losses = ckpt["completed_epoch_losses"]
            start_epoch = ckpt["epoch"]
            start_i = ckpt["next_i"]
            epoch_losses = ckpt.get("in_progress_epoch_losses", [])
            print(f"RESUMED: epoch={start_epoch} next_i={start_i} completed_epochs={len(losses)}", flush=True)

    CKPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CKPT_SAVE_EVERY = 50

    for epoch in range(start_epoch, n_epochs):
        for i, ex in enumerate(smoke_set):
            if epoch == start_epoch and i < start_i:
                continue
            loss = training_step(model, optimizer, tokenizer, ex, max_len=max_len_env)
            if loss is None:
                skipped += 1
                continue
            epoch_losses.append(loss)
            print(f"  epoch={epoch} ex={i} loss={loss:.4f}", flush=True)
            if (i + 1) % CKPT_SAVE_EVERY == 0:
                torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                            "epoch": epoch, "next_i": i + 1, "completed_epoch_losses": losses,
                            "in_progress_epoch_losses": epoch_losses,
                            "smoke_set_size": len(smoke_set), "max_len": max_len_env}, CKPT_PATH)
        losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
        print(f"epoch={epoch} mean_loss={losses[-1]}", flush=True)
        epoch_losses = []
        start_i = 0
        torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                    "epoch": epoch + 1, "next_i": 0, "completed_epoch_losses": losses,
                    "smoke_set_size": len(smoke_set), "max_len": max_len_env}, CKPT_PATH)

    result = {
        "node": "N29-IMB-01", "experiment_id": "N29-IMB-01",
        "decision_class_weights": DECISION_CLASS_WEIGHTS,
        "frozen_config": {"train_split_size": len(smoke_set), "max_len": max_len_env,
                            "seed": 20260927, "epochs": n_epochs, "lr": 1e-3,
                            "architecture": "SRSMConfigPresets.tiny(), softmax normalization",
                            "same_as": "D017/D019/D020's historical N28 run - ONLY decision_class_weights changed"},
        "epoch_mean_losses": losses,
        "loss_decreased": losses[0] is not None and losses[-1] is not None and losses[-1] < losses[0],
        "skipped_per_epoch": skipped // n_epochs,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
