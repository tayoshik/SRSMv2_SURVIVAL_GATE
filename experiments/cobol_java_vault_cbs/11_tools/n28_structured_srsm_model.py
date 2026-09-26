#!/usr/bin/env python3
"""N28 - Structured SRSM Heads implementation.

Per N27's design, wraps the EXISTING, UNMODIFIED SRSMModel backbone
(imported from /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/model.py - the
trial repo's own copy, never the original C:\\Project\\SRSMv2) with
classification heads and a simple pointer mechanism over a single
example's hidden states at the <DECIDE> query position.

Scope reduction, disclosed (not silently narrowed): N27's design also
specified a new `segment_type_embedding`. Implementing it would require
bypassing SRSMModel.forward()'s internal tok_emb+pos_emb computation
(it takes only input_ids, with no hook for an extra embedding term) -
a bigger change than justified for this first pass. This version
instead reuses the SAME literal-tag-in-text approach every prior step
of this trial (B0-B3.2) already uses for segment boundaries (<COBOL>,
<LOCAL_FACTS>, etc. as ordinary characters through the existing char
tokenizer) and defers explicit segment embeddings to a follow-up.

Single-example processing (batch size 1), matching every training
script in this trial (bootstrap_step_b2/b3/b3_1/b3_2_train.py's
teacher_forced_step all take one example, never a batch) - this avoids
ragged-batch complexity for the pointer heads' variable candidate counts.
"""
import sys
from pathlib import Path

import torch
import torch.nn as nn

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
sys.path.insert(0, str(SRSM_ROOT))
from model import SRSMModel  # noqa: E402  - reused UNMODIFIED

# Vocabularies verified against real N26 corpus + N08/N16/N19-N24B OPEN
# reason codes (not invented) - see N27_STRUCTURED_HEADS_DESIGN.md section 3.
OPERATION_VOCAB = ["MOVE", "COMPUTE", "ADD", "SUB", "MUL", "DIV",
                   "EVALUATE", "WHEN", "IF_STMT", "PERFORM_VARYING",
                   "PERFORM_TIMES", "PERFORM_UNTIL"]
DECISION_VOCAB = ["ACCEPT", "CORRECT", "REJECT", "OPEN"]
ERROR_TYPE_VOCAB = ["OPERAND_REVERSAL", "WRONG_OPCODE", "WRONG_TARGET", "WRONG_SOURCE",
                     "WRONG_CONDITION", "MISSING_OPERATION", "INVALID_SYMBOL", "WRONG_CONTROL_TARGET"]
CONDITION_OP_VOCAB = ["EQ", "NE", "GT", "GE", "LT", "LE", "AND_COND", "OR_COND", "NOT_COND"]
OPEN_REASON_VOCAB = ["FILE_IO_NOT_MODELED", "GROUP_LEVEL_COMPOSITE_NOT_MODELED",
                      "REDEFINES_ALIASING_NOT_MODELED", "STRING_COARSE_NOT_MODELED",
                      "STRING_ARRAY_NOT_IN_GRAMMAR", "OPEN_REDEFINES_RUNTIME_SEMANTICS",
                      "AMBIGUOUS_BINDING", "STATEMENT_PARSE_FAILED", "UNKNOWN"]
# STATEMENT_PARSE_FAILED added after inspecting N21's real open_reason_counts
# (2 real occurrences in OFACCHK0.cob) - not anticipated when N27's design
# first listed this vocabulary; added because real corpus evidence required
# it, not invented ahead of evidence (same discipline as N24B's ODO handling).


class StructuredSRSM(nn.Module):
    """Classification heads + a simple single-example pointer mechanism
    over an SRSMModel backbone's hidden states at one <DECIDE> position.
    """

    def __init__(self, config, vocab_size):
        super().__init__()
        self.model = SRSMModel(config, vocab_size)  # UNMODIFIED backbone
        d = config.d_model
        self.decision_head = nn.Linear(d, len(DECISION_VOCAB))
        self.operation_head = nn.Linear(d, len(OPERATION_VOCAB))
        self.error_type_head = nn.Linear(d, len(ERROR_TYPE_VOCAB))
        self.condition_operator_head = nn.Linear(d, len(CONDITION_OP_VOCAB))
        self.open_reason_head = nn.Linear(d, len(OPEN_REASON_VOCAB))
        self.source_pointer_query = nn.Linear(d, d)
        self.target_pointer_query = nn.Linear(d, d)
        self.control_target_pointer_query = nn.Linear(d, d)
        # a learned "no valid candidate" key, competing in the same
        # softmax as real candidate positions (D04's OPEN fallback)
        self.no_candidate_key = nn.Parameter(torch.randn(d) * 0.02)

    def forward(self, input_ids, decide_position, return_stats=False):
        """input_ids: [1, T]. decide_position: int, the <DECIDE> token's
        index. Returns a dict of classification logits plus the raw
        hidden_states (for pointer scoring via self.pointer_scores)."""
        hidden_states, stats = self.model(input_ids, return_stats=return_stats)
        decide_hidden = hidden_states[0, decide_position]  # [D]
        outputs = {
            "decision_logits": self.decision_head(decide_hidden),
            "operation_logits": self.operation_head(decide_hidden),
            "error_type_logits": self.error_type_head(decide_hidden),
            "condition_operator_logits": self.condition_operator_head(decide_hidden),
            "open_reason_logits": self.open_reason_head(decide_hidden),
            "hidden_states": hidden_states,
            "decide_hidden": decide_hidden,
        }
        return outputs, stats

    def pointer_scores(self, hidden_states, decide_hidden, candidate_positions, which):
        """candidate_positions: list[int], token positions of real
        candidate symbols in THIS example's input_ids. Returns scores
        of shape [len(candidate_positions) + 1] - the last slot is the
        no-valid-candidate (OPEN) option, per D04."""
        query_layer = {"source": self.source_pointer_query, "target": self.target_pointer_query,
                        "control_target": self.control_target_pointer_query}[which]
        query = query_layer(decide_hidden)  # [D]
        if candidate_positions:
            cand_hidden = hidden_states[0, candidate_positions]  # [n_cand, D]
            real_scores = cand_hidden @ query  # [n_cand]
        else:
            real_scores = torch.empty(0)
        no_cand_score = (self.no_candidate_key * query).sum().unsqueeze(0)  # [1]
        return torch.cat([real_scores, no_cand_score])


if __name__ == "__main__":
    # smoke test: construct the model, run one forward pass, confirm shapes
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).parent))
    from config_presets import SRSMConfigPresets  # noqa: E402

    config = SRSMConfigPresets.tiny()
    vocab_size = 97
    model = StructuredSRSM(config, vocab_size)
    for block in model.model.blocks:
        block.attention.normalization = "softmax"
    model.eval()

    input_ids = torch.randint(0, vocab_size, (1, 40))
    decide_position = 39
    with torch.no_grad():
        outputs, stats = model(input_ids, decide_position)
    print("decision_logits shape:", outputs["decision_logits"].shape)
    print("operation_logits shape:", outputs["operation_logits"].shape)
    scores = model.pointer_scores(outputs["hidden_states"], outputs["decide_hidden"], [3, 7, 15], "source")
    print("pointer_scores shape (3 candidates + 1 OPEN slot):", scores.shape)
    assert outputs["decision_logits"].shape == (len(DECISION_VOCAB),)
    assert outputs["operation_logits"].shape == (len(OPERATION_VOCAB),)
    assert scores.shape == (4,)
    print("SMOKE TEST PASSED")
