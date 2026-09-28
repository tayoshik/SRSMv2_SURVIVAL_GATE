#!/usr/bin/env python3
"""D035 - SAFE-01-FIXED-CORPUS: isolated retrain on D031b's
figurative-constant-corrected corpus, holding everything else fixed
vs the original N29-SAFE-01 (D027/D028).

Per the user's relayed review: measure ONLY the parser-fix effect
(delta FAR, delta NOT_ACCEPT recall, delta margin separation, delta
coverage) by changing NOTHING except the corpus correction. Reuses
n29_safe01_train.py's training_step/example_labels UNCHANGED by
import. Separate checkpoint/result paths - does not touch or
overwrite the original N29-SAFE-01 checkpoint (D027/D028's historical
evidence is preserved).
"""
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_train_structured import load_corpus, build_vocab  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import training_step  # noqa: E402, reused UNCHANGED

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D035_training_result.json"
CKPT_PATH = FACT_GRAPH.parent.parent / "12_checkpoints" / "n29_d035_safe01_fixed_corpus" / "checkpoint.pt"
# Durable progress manifest on the Windows-backed mount (survives a WSL VM
# restart, unlike /tmp) - written at every checkpoint save so a resume/audit
# after an external interruption does not depend on any log file that may
# have been lost with /tmp. Added after two mid-training WSL VM restarts
# (see DECISION_LOG.md D041_INCIDENT and its follow-up).
MANIFEST_PATH = CKPT_PATH.parent / "progress_manifest.json"

MAX_LEN = 1500
N_SMOKE = 676  # ALL available train examples <=1500 chars in the POST-D031b-fix corpus


def sha256_of(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def write_manifest(epoch, next_i, smoke_set_size):
    manifest = {
        "epoch": epoch, "next_i": next_i, "smoke_set_size": smoke_set_size, "max_len": MAX_LEN,
        "checkpoint_sha256": sha256_of(CKPT_PATH) if CKPT_PATH.exists() else None,
        "train_script_sha256": sha256_of(__file__),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    json.dump(manifest, open(MANIFEST_PATH, "w", encoding="utf-8"), indent=2)


def main():
    torch.manual_seed(20260927)  # IDENTICAL seed to N29-SAFE-01 (D027/D028) - only the corpus differs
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
    print(f"D035 (SAFE-01-FIXED-CORPUS): smoke_set_size={len(smoke_set)} max_len={MAX_LEN} "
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
                write_manifest(epoch, i + 1, len(smoke_set))
        losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
        print(f"epoch={epoch} mean_loss={losses[-1]}", flush=True)
        epoch_losses = []
        start_i = 0
        torch.save({"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                    "epoch": epoch + 1, "next_i": 0, "completed_epoch_losses": losses,
                    "smoke_set_size": len(smoke_set), "max_len": MAX_LEN}, CKPT_PATH)
        write_manifest(epoch + 1, 0, len(smoke_set))

    result = {
        "node": "N29-D035", "experiment_id": "SAFE-01-FIXED-CORPUS",
        "frozen_config": {"train_split_size": len(smoke_set), "max_len": MAX_LEN,
                            "seed": 20260927, "epochs": n_epochs, "lr": 1e-3,
                            "architecture": "SafetyGatedSRSM (IDENTICAL to N29-SAFE-01/D027-D028)",
                            "by_safety": by_safety,
                            "only_change_vs_original_SAFE01": "corpus corrected per D031b (figurative constants no longer misclassified as VAR)"},
        "epoch_mean_losses": losses,
        "loss_decreased": losses[0] is not None and losses[-1] is not None and losses[-1] < losses[0],
        "skipped_per_epoch": skipped // n_epochs,
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
