#!/usr/bin/env python3
"""N29-SAFE-01 - training loop for the two-stage safety-head
decomposition (see n29_safe01_model.py's module docstring for the
motivation and design).

Reuses n28_train_structured.py's UNCHANGED helper functions (load_corpus,
build_vocab, find_pointer_candidates, GRAD_CLIP) by import. Same train
split, seed, corpus (post-D024 expansion), max_len, epochs as
N29-IMB-02 (D024/D025) for direct comparability - the ONLY change is
the decision task's formulation (two-stage safety gate instead of
direct 3-way classification).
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
from n28_structured_srsm_model import OPERATION_VOCAB, CONDITION_OP_VOCAB, OPEN_REASON_VOCAB  # noqa: E402
from n28_train_structured import load_corpus, build_vocab, find_pointer_candidates, GRAD_CLIP  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, SAFETY_VOCAB, SUBSTAGE_VOCAB, decision_to_safety_labels  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_SAFE01_training_result.json"
CKPT_PATH = FACT_GRAPH.parent.parent / "12_checkpoints" / "n29_safe01" / "checkpoint.pt"

MAX_LEN = 1500
N_SMOKE = 686  # SAME corpus/config as N29-IMB-02 for direct comparability

SAFETY_IDX = {v: i for i, v in enumerate(SAFETY_VOCAB)}
SUBSTAGE_IDX = {v: i for i, v in enumerate(SUBSTAGE_VOCAB)}
OPERATION_IDX = {v: i for i, v in enumerate(OPERATION_VOCAB)}
CONDOP_IDX = {v: i for i, v in enumerate(CONDITION_OP_VOCAB)}
OPEN_REASON_IDX = {v: i for i, v in enumerate(OPEN_REASON_VOCAB)}


def example_labels(ex):
    """Mirrors n28_train_structured.py's example_labels() but adds the
    two-stage safety/substage labels derived from the existing decision
    field - no new corpus field required."""
    labels = {}
    safety_label, substage_label = decision_to_safety_labels(ex.get("decision"))
    if safety_label is not None:
        labels["safety"] = SAFETY_IDX[safety_label]
    if substage_label is not None:
        labels["substage"] = SUBSTAGE_IDX[substage_label]
    if ex.get("operation") in OPERATION_IDX:
        labels["operation"] = OPERATION_IDX[ex["operation"]]
    if ex.get("condition_operator") in CONDOP_IDX:
        labels["condition_operator"] = CONDOP_IDX[ex["condition_operator"]]
    if ex.get("open_reason") in OPEN_REASON_IDX:
        labels["open_reason"] = OPEN_REASON_IDX[ex["open_reason"]]
    return labels


def training_step(model, optimizer, tokenizer, ex, max_len=1500):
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
    if "safety" in labels:
        losses.append(F.cross_entropy(outputs["safety_logits"].unsqueeze(0), torch.tensor([labels["safety"]])))
    if "substage" in labels:
        losses.append(F.cross_entropy(outputs["substage_logits"].unsqueeze(0), torch.tensor([labels["substage"]])))
    if "operation" in labels:
        losses.append(F.cross_entropy(outputs["operation_logits"].unsqueeze(0), torch.tensor([labels["operation"]])))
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
    examples = [e for e in examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = examples[:N_SMOKE]
    by_safety = {}
    for e in smoke_set:
        s, _ = decision_to_safety_labels(e.get("decision"))
        by_safety[s] = by_safety.get(s, 0) + 1
    print(f"N29-SAFE-01: train-split, smoke_set_size={len(smoke_set)} max_len={MAX_LEN} "
          f"by_safety={by_safety}", flush=True)

    tokenizer = build_vocab([ex["rendered_input"] for ex in smoke_set])
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    n_epochs = 5
    losses = []
    epoch_losses = []
    skipped = 0
    start_epoch, start_i = 0, 0

    if CKPT_PATH.exists():
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        if ckpt.get("smoke_set_size") == len(smoke_set) and ckpt.get("max_len") == MAX_LEN:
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
            loss = training_step(model, optimizer, tokenizer, ex, max_len=MAX_LEN)
            if loss is None:
                skipped += 1
                continue
            epoch_losses.append(loss)
            print(f"  epoch={epoch} ex={i} loss={loss:.4f}", flush=True)
            if (i + 1) % CKPT_SAVE_EVERY == 0:
                torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                            "epoch": epoch, "next_i": i + 1, "completed_epoch_losses": losses,
                            "in_progress_epoch_losses": epoch_losses,
                            "smoke_set_size": len(smoke_set), "max_len": MAX_LEN}, CKPT_PATH)
        losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
        print(f"epoch={epoch} mean_loss={losses[-1]}", flush=True)
        epoch_losses = []
        start_i = 0
        torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                    "epoch": epoch + 1, "next_i": 0, "completed_epoch_losses": losses,
                    "smoke_set_size": len(smoke_set), "max_len": MAX_LEN}, CKPT_PATH)

    result = {
        "node": "N29-SAFE-01", "experiment_id": "N29-SAFE-01",
        "frozen_config": {"train_split_size": len(smoke_set), "max_len": MAX_LEN,
                            "seed": 20260927, "epochs": n_epochs, "lr": 1e-3,
                            "architecture": "SafetyGatedSRSM (StructuredSRSM + safety_head + substage_head)",
                            "by_safety": by_safety,
                            "same_corpus_as": "N29-IMB-02 (D024/D025) - only task formulation differs"},
        "epoch_mean_losses": losses,
        "loss_decreased": losses[0] is not None and losses[-1] is not None and losses[-1] < losses[0],
        "skipped_per_epoch": skipped // n_epochs,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
