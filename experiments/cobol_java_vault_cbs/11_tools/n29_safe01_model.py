#!/usr/bin/env python3
"""N29-SAFE-01 - Two-stage safety-head decomposition (Master Instruction
Sections 13-15; independently recommended by the user's relayed review
after D026's diagnostics).

Motivation (D026): the 3-way ACCEPT/CORRECT/OPEN decision head collapses
under severe imbalance (93.1%/2.1%/5.0%) despite the architecture having
sufficient capacity (Diagnostic A PASS) and decide_hidden carrying real
candidate-validity signal (Diagnostic B, S_cand=0.72-0.90). D026
concluded the bottleneck is head/objective conditioning, not capacity
or representation - motivating a reformulation rather than more data or
loss reweighting (both already tried and found insufficient, D023/D025).

Reformulation:
  Stage 1: SAFE_TO_ACCEPT vs NOT_SAFE_TO_ACCEPT (NOT_SAFE_TO_ACCEPT =
           CORRECT union OPEN) - reduces the effective imbalance from
           93/2/5 (three-way) to 93/7 (binary), directly targeting
           Section 14's objective: minimize False Accept subject to
           useful coverage.
  Stage 2: if NOT_SAFE_TO_ACCEPT, classify CORRECT vs OPEN (a SEPARATE,
           much less imbalanced 2/5 -> 29% CORRECT within-NOT_ACCEPT
           split, given NOT_ACCEPT's own composition).

Wraps the EXISTING, UNMODIFIED StructuredSRSM (which itself wraps the
unmodified SRSMModel backbone) by composition - does not modify N28's
model file. Retains operation/condition_operator/open_reason/pointer
heads as auxiliary multi-task signals (same decide_hidden, same
established multi-task pattern), only ADDING safety_head and
substage_head on top.
"""
import sys
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).parent))
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402

SAFETY_VOCAB = ["SAFE_TO_ACCEPT", "NOT_SAFE_TO_ACCEPT"]
SUBSTAGE_VOCAB = ["CORRECT", "OPEN"]


class SafetyGatedSRSM(nn.Module):
    """Composes the existing StructuredSRSM (unmodified) with two new
    heads reading the SAME decide_hidden - Stage 1 (safety gate) and
    Stage 2 (CORRECT vs OPEN, only meaningful/trained when Stage 1's
    true label is NOT_SAFE_TO_ACCEPT)."""

    def __init__(self, config, vocab_size):
        super().__init__()
        self.structured = StructuredSRSM(config, vocab_size)  # unmodified, reused
        d = config.d_model
        self.safety_head = nn.Linear(d, len(SAFETY_VOCAB))
        self.substage_head = nn.Linear(d, len(SUBSTAGE_VOCAB))

    def forward(self, input_ids, decide_position, return_stats=False):
        outputs, stats = self.structured(input_ids, decide_position, return_stats=return_stats)
        decide_hidden = outputs["decide_hidden"]
        outputs["safety_logits"] = self.safety_head(decide_hidden)
        outputs["substage_logits"] = self.substage_head(decide_hidden)
        return outputs, stats

    def pointer_scores(self, hidden_states, decide_hidden, candidate_positions, which):
        return self.structured.pointer_scores(hidden_states, decide_hidden, candidate_positions, which)


def decision_to_safety_labels(decision):
    """Maps the existing 4-way decision label to Stage 1/Stage 2 labels.
    decision in {ACCEPT, CORRECT, REJECT, OPEN} (REJECT never observed
    in this corpus, per prior disclosed findings)."""
    if decision == "ACCEPT":
        return "SAFE_TO_ACCEPT", None
    if decision in ("CORRECT", "OPEN"):
        return "NOT_SAFE_TO_ACCEPT", decision
    if decision == "REJECT":
        return "NOT_SAFE_TO_ACCEPT", None  # no substage label defined for REJECT - disclosed, not fabricated
    return None, None


if __name__ == "__main__":
    # smoke test
    sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
    from config_presets import SRSMConfigPresets  # noqa: E402

    config = SRSMConfigPresets.tiny()
    vocab_size = 97
    model = SafetyGatedSRSM(config, vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.eval()

    input_ids = torch.randint(0, vocab_size, (1, 40))
    decide_position = 39
    with torch.no_grad():
        outputs, stats = model(input_ids, decide_position)
    print("safety_logits shape:", outputs["safety_logits"].shape)
    print("substage_logits shape:", outputs["substage_logits"].shape)
    assert outputs["safety_logits"].shape == (2,)
    assert outputs["substage_logits"].shape == (2,)
    print("decision_to_safety_labels tests:")
    for d in ["ACCEPT", "CORRECT", "OPEN", "REJECT"]:
        print(f"  {d} -> {decision_to_safety_labels(d)}")
    print("SMOKE TEST PASSED")
