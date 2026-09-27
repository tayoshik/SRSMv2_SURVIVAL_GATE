#!/usr/bin/env python3
"""N29-IMB-02 - deterministic hard-negative expansion (Master Instruction
Section 14, D023's decision after N29-IMB-01's weighting-only fix failed).

A NEW, separately-identified experiment. Isolates the DATA effect from
the LOSS-weighting effect (Section 40: one experiment, one question) -
uses the UNCHANGED, UNWEIGHTED training_step from n28_train_structured.py
(reused by import, not reimplemented) so the ONLY variable vs the
historical D017/D019/D020 run is the corpus itself: N26 was expanded
with 5 new deterministic negative-corruption types (WRONG_OPCODE,
WRONG_TARGET, WRONG_SOURCE, WRONG_CONDITION, INVALID_SYMBOL), growing
the CORRECT class in the usable (<=1500 char) train subset from 12 to
117 examples (9.75x). OPEN class unchanged (still 29) - Section 14 is
specifically about negative/CORRECT expansion, not OPEN.

Separate checkpoint/result paths - does not touch the historical N28
checkpoint or any prior experiment's artifacts.
"""
import json
import random
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402
from n28_train_structured import load_corpus, build_vocab, training_step  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_IMB02_training_result.json"
CKPT_PATH = FACT_GRAPH.parent.parent / "12_checkpoints" / "n29_imb02" / "checkpoint.pt"

MAX_LEN = 1500
N_SMOKE = 686  # ALL train examples <=1500 chars in the expanded corpus


def main():
    torch.manual_seed(20260927)
    examples = load_corpus()
    examples = [e for e in examples if e.get("split") == "train"]
    rng = random.Random(20260927)
    rng.shuffle(examples)
    examples = [e for e in examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = examples[:N_SMOKE]
    by_decision = {}
    for e in smoke_set:
        by_decision[e["decision"]] = by_decision.get(e["decision"], 0) + 1
    print(f"N29-IMB-02: train-split, smoke_set_size={len(smoke_set)} max_len={MAX_LEN} "
          f"by_decision={by_decision}", flush=True)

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
        "node": "N29-IMB-02", "experiment_id": "N29-IMB-02",
        "frozen_config": {"train_split_size": len(smoke_set), "max_len": MAX_LEN,
                            "seed": 20260927, "epochs": n_epochs, "lr": 1e-3,
                            "architecture": "SRSMConfigPresets.tiny(), softmax normalization",
                            "loss": "UNWEIGHTED (isolates corpus-expansion effect alone, per Section 40)",
                            "by_decision": by_decision},
        "epoch_mean_losses": losses,
        "loss_decreased": losses[0] is not None and losses[-1] is not None and losses[-1] < losses[0],
        "skipped_per_epoch": skipped // n_epochs,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
