#!/usr/bin/env python3
"""D044 - Tiny Pairwise Memorization Gate (Section 14), pre-registered
in DECISION_LOG.md before this script was run. Tests whether a NEW,
freshly-initialized linear pairwise-score head, reading the SAME
decide_hidden as N29-SAFE-01's backbone (backbone initialized from the
SAFE-01 checkpoint, then fine-tuned jointly - not frozen), can be
trained to rank positive-over-negative on D043's 14 within-MAX_LEN
admitted hard pairs (11 WRONG_CONDITION + 3 SAME_PARENT_WRONG_TARGET).

This is a MEMORIZATION test (train==eval set, deliberately, matching
D026 Diagnostic A's precedent) - it answers "can this representation +
a fresh score head + one simple pairwise objective fit even its own
tiny training set at all", NOT "does it generalize". Per Section 14,
failure here means STOP scale-up and audit implementation/representation
before any real Track F run; success supports Case B (representation
carries usable signal, existing safety_head's specific linear readout
just doesn't organize it) over Case C (representation itself lacks the
distinction).

ONE simple objective only (Section 15/16): pairwise logistic loss,
L = log(1 + exp(-(S(pos) - S(neg)))). No contrastive/triplet/focal loss.
"""
import json
import sys
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
PAIR_CORPUS = FACT_GRAPH / "N29_D043_hard_pair_corpus.jsonl"
OUT = FACT_GRAPH / "N29_D044_tiny_pairwise_memorization.json"

N_EPOCHS = 60  # matches D026 Diagnostic A's precedent for a memorization/capacity test
PASS_THRESHOLD = 0.90
FAIL_THRESHOLD = 0.70


class PairwiseGatedSRSM(nn.Module):
    """Composes the EXISTING, UNMODIFIED SafetyGatedSRSM with ONE new
    linear pairwise-score head reading the same decide_hidden. Does not
    touch SafetyGatedSRSM's own class definition."""

    def __init__(self, config, vocab_size):
        super().__init__()
        self.safety_gated = SafetyGatedSRSM(config, vocab_size)
        d = config.d_model
        self.pairwise_score_head = nn.Linear(d, 1)

    def score(self, input_ids, decide_position):
        outputs, _ = self.safety_gated(input_ids, decide_position)
        return self.pairwise_score_head(outputs["decide_hidden"]).squeeze(-1)


def encode(tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    return input_ids, len(ids) - 1


def main():
    torch.manual_seed(20260927)

    pairs_raw = [json.loads(l) for l in open(PAIR_CORPUS)]
    pairs_raw = [p for p in pairs_raw if p["admitted"]]
    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}

    tokenizer = rebuild_tokenizer()

    pairs = []
    for p in pairs_raw:
        pos, neg = by_id[p["positive_id"]], by_id[p["negative_id"]]
        r_pos = encode(tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = encode(tokenizer, neg["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        pairs.append({"positive_id": p["positive_id"], "negative_id": p["negative_id"], "family": p["family"],
                       "pos_input": r_pos, "neg_input": r_neg})

    by_family_n = {}
    for p in pairs:
        by_family_n[p["family"]] = by_family_n.get(p["family"], 0) + 1
    print(f"D044: n_pairs={len(pairs)} by_family={by_family_n}", flush=True)

    config = SRSMConfigPresets.tiny()
    model = PairwiseGatedSRSM(config, tokenizer.vocab_size)
    for block in model.safety_gated.structured.model.blocks:
        block.attention.normalization = "softmax"

    # Initialize the backbone+existing heads from the frozen SAFE-01
    # checkpoint (transfer what is already learned); the NEW
    # pairwise_score_head starts randomly initialized (nn.Linear default).
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    missing, unexpected = model.safety_gated.load_state_dict(ckpt["model_state"], strict=True)
    print(f"loaded SAFE-01 backbone into safety_gated (strict=True, missing={missing}, unexpected={unexpected})", flush=True)

    optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))

    epoch_losses = []
    epoch_accuracies = []
    for epoch in range(N_EPOCHS):
        total_loss = 0.0
        n_correct = 0
        for p in pairs:
            optimizer.zero_grad()
            score_pos = model.score(*p["pos_input"])
            score_neg = model.score(*p["neg_input"])
            delta_s = score_pos - score_neg
            loss = torch.nn.functional.softplus(-delta_s).squeeze()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            if delta_s.item() > 0:
                n_correct += 1
        mean_loss = total_loss / len(pairs)
        accuracy = n_correct / len(pairs)
        epoch_losses.append(mean_loss)
        epoch_accuracies.append(accuracy)
        print(f"  epoch={epoch} mean_loss={mean_loss:.4f} pairwise_accuracy={accuracy:.4f}", flush=True)

    final_accuracy = epoch_accuracies[-1]
    if final_accuracy >= PASS_THRESHOLD:
        verdict = "PASS (supports Case B - representation carries usable signal, existing safety_head just didn't organize it)"
    elif final_accuracy < FAIL_THRESHOLD:
        verdict = "FAIL (supports Case C or an implementation defect - per Section 14, STOP scale-up, audit before proceeding)"
    else:
        verdict = "INCONCLUSIVE (between FAIL and PASS thresholds - disclosed as such, not rounded to either side)"

    # Per-family final-epoch accuracy (diagnostic detail, not the primary gate).
    per_family_correct = {}
    per_family_total = {}
    for p in pairs:
        with torch.no_grad():
            delta_s = (model.score(*p["pos_input"]) - model.score(*p["neg_input"])).item()
        per_family_total[p["family"]] = per_family_total.get(p["family"], 0) + 1
        if delta_s > 0:
            per_family_correct[p["family"]] = per_family_correct.get(p["family"], 0) + 1
    per_family_accuracy = {fam: per_family_correct.get(fam, 0) / n for fam, n in per_family_total.items()}

    result = {
        "node": "N29-D044", "task": "TINY_PAIRWISE_MEMORIZATION_GATE",
        "n_pairs": len(pairs), "by_family_n": by_family_n, "n_epochs": N_EPOCHS,
        "epoch_losses": epoch_losses, "epoch_accuracies": epoch_accuracies,
        "final_accuracy": final_accuracy, "final_per_family_accuracy": per_family_accuracy,
        "pass_threshold": PASS_THRESHOLD, "fail_threshold": FAIL_THRESHOLD,
        "verdict": verdict,
        "note": "This is a MEMORIZATION test (train set == eval set), matching D026 Diagnostic A's precedent - it tests capacity/objective-organization, not generalization.",
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ("epoch_losses", "epoch_accuracies")}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
