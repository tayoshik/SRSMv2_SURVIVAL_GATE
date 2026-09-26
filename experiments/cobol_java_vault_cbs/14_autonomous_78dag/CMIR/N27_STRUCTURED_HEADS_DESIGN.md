# N27 — Structured SRSM Heads and Multi-Task Objective (design)

## 1. Verified against the real model, not designed in the abstract (D02)

Inspected `/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/model.py` (the TRIAL
repo's own copy - NOT the original `C:\Project\SRSMv2`, which remains
untouched; SRSM modification is explicitly authorized by the user only
within the experimental repository):

- `SRSMModel.forward(input_ids, return_stats=False) -> (hidden_states,
  all_stats)` already returns raw hidden states `[B, T, D]` (D=`d_model`,
  256 in the `tiny` preset used throughout this trial) BEFORE any output
  projection - confirmed at `model.py:161`.
- `SRSMForLM` is a THIN wrapper: `hidden_states, stats = self.model(...)`
  then `logits = self.lm_head(hidden_states)` (`model.py:210-211`), with
  `lm_head` weights tied to the token embedding.
- This means the backbone (`SRSMModel`) is already exactly the reusable
  component D02 asks for - a NEW wrapper class can call the SAME
  `SRSMModel` and apply DIFFERENT heads to its `hidden_states`, without
  touching `model.py` itself (mirrors this whole program's established
  "extend via a new file, never touch the frozen original" discipline,
  even though direct modification is technically authorized here).
- The existing Prefix Invariance test (`11_tools/test_srsm_causality.py`,
  the same one Step B0 used, with `09_logs/bootstrap_step_b0/
  causality_test_srsm_causal_reference+{softmax,shifted_l1}.json` as its
  prior 100/100 PASS record) can be re-run unchanged against the new
  wrapper's OWN forward pass - D01's re-verification requirement - since
  the wrapper only adds computation AFTER the existing causal backbone,
  never modifying `SRSMModel`/`SRSMAttention` themselves.

## 2. Query-token design (D03)

A dedicated `<DECIDE>` position is appended after all evidence segments
(`<COBOL>`, `<LOCAL_FACTS>`, etc. - N25's schema). The heads read `hidden_states[:, decide_pos, :]`
only - never the full sequence - so causality is trivially preserved
(the query position is always the LAST token, and SRSM's existing causal
mask already guarantees position `t` only sees positions `<= t`).

## 3. Heads (D02, D04)

All heads are small `nn.Linear`/2-layer MLP modules over the `<DECIDE>`
hidden state (`d_model=256 -> hidden -> n_classes`), added in a NEW file
(not `model.py`):

```
decision_head       : Linear(256, 4)   # ACCEPT/CORRECT/REJECT/OPEN
operation_head       : Linear(256, N_OPERATIONS)  # from N26's by_construct_family vocabulary (12 families observed)
error_type_head       : Linear(256, 8)  # the 8 corruption types in E03 (1 implemented, 7 reserved)
condition_operator_head : Linear(256, 9)  # EQ/NE/GT/GE/LT/LE/AND/OR/NOT
open_reason_head     : Linear(256, N_OPEN_REASONS)  # from the OPEN reason-code vocabulary already
                        established across N08/N16/N19-N24B (FILE_IO_NOT_MODELED, GROUP_LEVEL_COMPOSITE_NOT_MODELED, ...)
source_operand_pointer : dot-product between <DECIDE> state and each
                          candidate-symbol position's hidden state
                          (positions tagged via <LOCAL_FACTS>'s
                          per-symbol sub-segments), masked softmax over
                          ONLY real candidates (D04) - never a free
                          vocabulary classification over all possible names.
target_operand_pointer : same mechanism, separate weights
control_target_pointer  : same mechanism, over paragraph-name/CALL-target candidates (from N10/N15)
```

Per D04: if no valid candidate exists for a pointer head, `OPEN` must
remain a legitimate prediction (implemented as one extra "no valid
candidate" slot in each pointer head's masked softmax, distinct from
picking a wrong real candidate).

## 4. Segment/type embeddings (D05 - disclosed architectural intervention)

A new `segment_type_embedding` (small, e.g. 8 types x d_model) is ADDED
on top of the existing token+position embeddings for: COBOL / LOCAL_FACTS
/ CONTROL / DATAFLOW / CROSSREF / CANDIDATE / DECIDE / PAD. This is a
genuine architectural change to how INPUT is embedded (not to
`SRSMAttention`/`SRSMModel`'s internals) - added, disclosed here per D05,
not claimed to be part of the original SRSM baseline.

## 5. Multi-task loss (F01-F03)

```
L = (1/n_active) * sum(active task losses), each weighted 1.0 initially
```

Active tasks per example depend on which N25 fields are populated (e.g.
a MOVE example activates `decision_head` + `operation_head` +
`source_operand_pointer` + `target_operand_pointer`; an IF example
activates `decision_head` + `condition_operator_head`). Weights are NOT
tuned after seeing results (F02) - if imbalance is severe, that is a
separately-declared follow-up experiment, not a mid-run adjustment.

**No scheduled sampling** (F03) - there is no long autoregressive target
in this task, so B3.2's scheduled-sampling mechanism
(`n21`... no, `bootstrap_step_b3_2_train.py`'s `scheduled_sampling_step`)
is NOT reused here; this cleanly separates B3.3 from B3.2 per the user's
explicit instruction.

## 6. Status

Design only, verified against real `model.py` structure and the real
N26 corpus's operation/reason-code vocabularies (not invented). N28
(actual PyTorch implementation of this wrapper class + training loop for
all 3 backbones) is the next step, not done here.
