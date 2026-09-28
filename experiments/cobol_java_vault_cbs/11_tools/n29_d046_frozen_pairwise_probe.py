#!/usr/bin/env python3
"""D046 - Experiment A (frozen backbone + new pairwise head only, per
the latest Master Instruction's Section 13-A / Interpretation Matrix
Section 14). Companion to D045 (Experiment B, end-to-end fine-tuning),
which showed a family split: SAME_PARENT_WRONG_TARGET memorizes
perfectly, WRONG_CONDITION does not (never stabilizing across 60
epochs). This experiment asks: with the backbone COMPLETELY FROZEN
(zero fine-tuning, decide_hidden computed once, never updated), can a
freshly-initialized linear head alone rank WRONG_CONDITION pairs
correctly? This isolates "does the frozen representation already carry
the signal" from "is full-backbone fine-tuning on n=11 itself
optimization-unstable" (D045's oscillation could be either).

Includes Section 11's mandatory label-permutation control: the SAME
linear-probe setup trained on RANDOMLY PERMUTED pair labels, as a null
baseline - if the permuted-label probe performs similarly to the
real-label probe, this would indicate the tiny sample size alone
permits deceptive apparent separability, and no semantic separability
claim would be supportable.

Also runs a small-MLP variant (Section 10's linear->MLP progression),
per Section 47's branching rule ("if frozen linear fails but MLP
succeeds: test small nonlinear pairwise head").
"""
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
PAIR_CORPUS = FACT_GRAPH / "N29_D043_hard_pair_corpus.jsonl"
OUT = FACT_GRAPH / "N29_D046_frozen_pairwise_probe.json"

N_EPOCHS = 200  # cheap since the backbone is frozen (no backbone forward/backward per step)
PASS_THRESHOLD = 0.90
FAIL_THRESHOLD = 0.70


def encode(tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    return input_ids, len(ids) - 1


def train_probe(head, pos_h, neg_h, n_epochs, seed):
    torch.manual_seed(seed)
    for p in head.parameters():
        nn.init.zeros_(p) if p.dim() == 1 else nn.init.xavier_uniform_(p)
    optimizer = torch.optim.Adam(head.parameters(), lr=1e-2)
    accuracies = []
    for epoch in range(n_epochs):
        optimizer.zero_grad()
        score_pos = head(pos_h).squeeze(-1)
        score_neg = head(neg_h).squeeze(-1)
        delta_s = score_pos - score_neg
        loss = torch.nn.functional.softplus(-delta_s).mean()
        loss.backward()
        optimizer.step()
        with torch.no_grad():
            acc = (delta_s > 0).float().mean().item()
        accuracies.append(acc)
    return accuracies


def main():
    pairs_raw = [json.loads(l) for l in open(PAIR_CORPUS)]
    pairs_raw = [p for p in pairs_raw if p["admitted"] and p["family"] == "WRONG_CONDITION"]
    all_examples = load_corpus()
    by_id = {e["example_id"]: e for e in all_examples}

    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    model.load_state_dict(ckpt["model_state"], strict=True)
    model.eval()
    for p in model.parameters():
        p.requires_grad = False

    pos_hiddens, neg_hiddens, pair_ids = [], [], []
    for p in pairs_raw:
        pos, neg = by_id[p["positive_id"]], by_id[p["negative_id"]]
        r_pos = encode(tokenizer, pos["rendered_input"], MAX_LEN)
        r_neg = encode(tokenizer, neg["rendered_input"], MAX_LEN)
        if r_pos is None or r_neg is None:
            continue
        with torch.no_grad():
            outputs_pos, _ = model(*r_pos)
            outputs_neg, _ = model(*r_neg)
        pos_hiddens.append(outputs_pos["decide_hidden"].detach())
        neg_hiddens.append(outputs_neg["decide_hidden"].detach())
        pair_ids.append((p["positive_id"], p["negative_id"]))

    print(f"D046: n_pairs={len(pair_ids)} (WRONG_CONDITION only, frozen backbone)", flush=True)
    pos_h = torch.stack(pos_hiddens)
    neg_h = torch.stack(neg_hiddens)
    d = pos_h.shape[-1]

    results = {}

    # A1: linear probe, real labels
    linear_head = nn.Linear(d, 1)
    acc_linear_real = train_probe(linear_head, pos_h, neg_h, N_EPOCHS, seed=20260927)
    results["linear_real_labels"] = {"final_accuracy": acc_linear_real[-1], "trajectory_tail": acc_linear_real[-10:]}

    # A2: linear probe, PERMUTED labels (Section 11 mandatory control) -
    # randomly swap pos/neg for a random subset of pairs, breaking the
    # true positive/negative correspondence while keeping everything else identical.
    rng = random.Random(20260927)
    perm_mask = [rng.random() < 0.5 for _ in pair_ids]
    perm_pos_h = torch.stack([neg_h[i] if perm_mask[i] else pos_h[i] for i in range(len(pair_ids))])
    perm_neg_h = torch.stack([pos_h[i] if perm_mask[i] else neg_h[i] for i in range(len(pair_ids))])
    linear_head_perm = nn.Linear(d, 1)
    acc_linear_perm = train_probe(linear_head_perm, perm_pos_h, perm_neg_h, N_EPOCHS, seed=20260927)
    results["linear_permuted_labels_control"] = {
        "n_flipped": sum(perm_mask), "n_total": len(pair_ids),
        "final_accuracy": acc_linear_perm[-1], "trajectory_tail": acc_linear_perm[-10:],
        "note": "should NOT reach high accuracy if the real-label result reflects genuine separability, not sample-size artifact",
    }

    # A3: small MLP probe, real labels (Section 10/47 branching)
    mlp_head = nn.Sequential(nn.Linear(d, 32), nn.ReLU(), nn.Linear(32, 1))
    acc_mlp_real = train_probe(mlp_head, pos_h, neg_h, N_EPOCHS, seed=20260927)
    results["mlp_real_labels"] = {"final_accuracy": acc_mlp_real[-1], "trajectory_tail": acc_mlp_real[-10:]}

    # A4: small MLP probe, PERMUTED labels (Section 11 control for the MLP
    # too, not just the linear probe - an overparameterized MLP (d*32+32+33
    # params against only 11 training pairs) can plausibly fit near-arbitrary
    # small-n targets by capacity alone, so the MLP's real-label result is
    # only meaningful relative to ITS OWN permuted-label control, not the
    # linear probe's control).
    mlp_head_perm = nn.Sequential(nn.Linear(d, 32), nn.ReLU(), nn.Linear(32, 1))
    acc_mlp_perm = train_probe(mlp_head_perm, perm_pos_h, perm_neg_h, N_EPOCHS, seed=20260927)
    results["mlp_permuted_labels_control"] = {
        "n_flipped": sum(perm_mask), "n_total": len(pair_ids),
        "final_accuracy": acc_mlp_perm[-1], "trajectory_tail": acc_mlp_perm[-10:],
        "note": "the MLP's real-label result is only informative relative to THIS control, given the MLP is overparameterized relative to n=11",
    }

    linear_final = acc_linear_real[-1]
    linear_perm_final = acc_linear_perm[-1]
    mlp_final = acc_mlp_real[-1]
    mlp_perm_final = acc_mlp_perm[-1]
    if linear_final >= PASS_THRESHOLD and linear_final > linear_perm_final:
        verdict = "A PASS (linear) - frozen representation already carries usable WRONG_CONDITION signal beyond the permuted-label baseline; existing safety_head/objective is the primary suspect (H-WC-HEAD supported)"
    elif linear_final <= linear_perm_final:
        verdict = ("A FAIL (linear) AND the real-label probe does NOT exceed its own permuted-label control "
                    f"({linear_final:.4f} vs {linear_perm_final:.4f}) - no support for linear separability at this sample size. "
                    f"MLP real={mlp_final:.4f} vs MLP permuted-control={mlp_perm_final:.4f}: "
                    + ("MLP ALSO fails to exceed its control - no support for nonlinear separability either at this n."
                       if mlp_final <= mlp_perm_final else
                       "MLP DOES exceed its own permuted control - worth a closer, larger-n look before ruling out a nonlinear signal."))
    else:
        verdict = "A INCONCLUSIVE (linear)"

    result = {
        "node": "N29-D046", "task": "FROZEN_PAIRWISE_PROBE_EXPERIMENT_A",
        "family": "WRONG_CONDITION", "n_pairs": len(pair_ids), "n_epochs": N_EPOCHS,
        "pass_threshold": PASS_THRESHOLD, "fail_threshold": FAIL_THRESHOLD,
        "results": results, "verdict": verdict,
        "companion_experiment": "D045 (Experiment B, end-to-end fine-tuning): final_accuracy=0.6364 for this same family, never stabilizing across 60 epochs",
        "interpretation_matrix_note": (
            "A PASS + B unstable -> suspect end-to-end fine-tuning on n=11 is itself optimization-unstable, not that the "
            "representation lacks the distinction. A FAIL (both linear and MLP) -> strengthens the case that WRONG_CONDITION's "
            "representation genuinely lacks sufficiently organized signal, motivating a Section 16 input/representation audit "
            "before further pairwise-training investment."
        ),
    }
    json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
