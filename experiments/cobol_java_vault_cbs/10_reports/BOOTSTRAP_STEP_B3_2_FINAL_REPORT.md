# Bootstrap Step B3.2 — Final Report (Phase A03)

Scheduled-sampling (single-step noisy-teacher-forcing, `ss_prob` ramping
0 -> 0.15) evaluation of all three seed1 backbones under an IDENTICAL
protocol: same dataset splits (train/validation/test, 10 free-gen pairs
each), same budget (`BUDGET_1X` = 335,319 supervised target tokens, all
three trained to 892 steps / 335,478 cumulative target tokens), same
CMIR grammar, same evaluation pipeline (parse/canonicalize/validate,
node/opcode/operand/variable-binding/control-structure F1, compile/
execute/behavior-equivalence checks). No retuning between models per
Phase A01/A04.

**Per the Structured Semantic SRSM Redesign instruction's Phase A03
mandate: failure categories are NOT averaged away below.**

## 1. Per-model results

### 1a. SRSM — Softmax attention

- `param_count` = 3,704,584, `training_steps` = 892
- `train_teacher_forced_accuracy_mean` = **84.354%**
- `claude_repair_count` = 0 (no hand-repair of any output)
- Free-gen: **parse=0/10, exact=0/10, behavior=0/10, mean_node_f1=0.0** on ALL THREE splits (train/validation/test)
- Failure categories:
  - train: `TRUNCATED`=7, `UNKNOWN_OPCODE`=3
  - validation: `TRUNCATED`=4, `CMIR_PARSE_FAIL`=4, `UNKNOWN_OPCODE`=2
  - test: `TRUNCATED`=8, `UNKNOWN_OPCODE`=2
- Attention diagnostics: `attention_max_probability_mean`=0.717, `attention_entropy_mean`=0.889 (comparatively peaked/low-entropy attention), `fallback_rate`=0.0, no NaN/Inf, no masked-position probability leak.

### 1b. SRSM — SoftmaxFree (shifted_l1) attention

- `param_count` = 3,704,584 (identical architecture, different normalization), `training_steps` = 892
- `train_teacher_forced_accuracy_mean` = **86.243%** (higher than Softmax)
- `claude_repair_count` = 0
- Free-gen: **parse=0/10, exact=0/10, behavior=0/10, mean_node_f1=0.0** on ALL THREE splits
- Failure categories:
  - train: `TRUNCATED`=9, `CMIR_PARSE_FAIL`=1
  - validation: `TRUNCATED`=8, `UNKNOWN_OPCODE`=1, `CMIR_PARSE_FAIL`=1
  - test: `TRUNCATED`=10/10 (every test pair truncated - the worst single-category concentration of the three models)
- Attention diagnostics: `attention_max_probability_mean`=0.190, `attention_entropy_mean`=2.456 (much flatter/higher-entropy attention than Softmax), `fallback_rate`=0.00081, no NaN/Inf, no masked-position probability leak.

### 1c. Transformer control — Softmax attention

- `param_count` = 3,733,504 (closest comparable size), `training_steps` = 892
- `train_teacher_forced_accuracy_mean` = **90.255%** (highest teacher-forced accuracy of the three)
- `claude_repair_count` = 0
- Free-gen: **parse=0/10, exact=0/10, behavior=0/10, mean_node_f1=0.0** on ALL THREE splits
- Failure categories:
  - train: `UNKNOWN_OPCODE`=4, `CMIR_PARSE_FAIL`=3, `TRUNCATED`=3
  - validation: `TRUNCATED`=5, `CMIR_PARSE_FAIL`=4, `UNKNOWN_OPCODE`=1
  - test: `CMIR_PARSE_FAIL`=8, `TRUNCATED`=2
- `attention_diagnostics` = null (standard `nn.TransformerEncoder` does not expose SRSM's per-row diagnostic instrumentation; not fabricated as a substitute).
- `training_wall_seconds` = 424.6 (only model with wall-clock time recorded, since it trained from scratch in this run rather than resuming from an already-trained checkpoint).

## 2. Cross-model comparison

| Model | Teacher-forced acc | Train parse | Val parse | Test parse | Dominant failure |
|---|---|---|---|---|---|
| SRSM-Softmax | 84.35% | 0/10 | 0/10 | 0/10 | TRUNCATED |
| SRSM-SoftmaxFree | 86.24% | 0/10 | 0/10 | 0/10 | TRUNCATED (10/10 on test) |
| Transformer | 90.25% | 0/10 | 0/10 | 0/10 | mixed (CMIR_PARSE_FAIL/UNKNOWN_OPCODE/TRUNCATED) |

**Key observation:** teacher-forced accuracy ranks Transformer > SoftmaxFree > Softmax,
but this ordering has **no relationship** to free-running generation quality -
all three collapse to parse=0/10 identically. This is the same
teacher-forced/free-running gap already documented in B3.1 and B3 for
SRSM, now confirmed to also affect a standard Transformer of matching
scale under the identical protocol - i.e. **not an SRSM-specific
weakness**. Higher teacher-forced accuracy did not buy any measurable
free-running stability for any of the three models.

## 3. Phase A04 formal decision

Per the Structured Semantic SRSM Redesign instruction's explicit
decision rule: *"if no model reaches the stability gate, record `B3.2
LONG-AUTOREGRESSIVE-CMIR PATH = NOT SUPPORTED`."*

**`B3.2 LONG-AUTOREGRESSIVE-CMIR PATH = NOT SUPPORTED`** — recorded here
formally. All three seed1 backbones (SRSM-Softmax, SRSM-SoftmaxFree,
Transformer-control), under an identical scheduled-sampling protocol,
reach parse=0/10 on every split. Per the instruction's explicit
prohibition (Phase A04), this result does NOT trigger a retry with
different scheduled-sampling probabilities (p=0.05/0.10/0.20/0.25/0.40)
"merely because p=0.15 failed" - no such retry was attempted.

This closes the long-form autoregressive CMIR generation research
direction for this trial. It does not contradict or affect the
deterministic-mapping results (N19-N24B: 88.3%->98.91%/100%/100%) or the
Structured Semantic SRSM redesign (N25-N30, Phase C onward), which was
already the user's redirected primary research direction BEFORE this
final confirmation landed (Phase A was explicitly scoped as "finish
B3.2 cleanly, do not retune" rather than a live decision point that
could redirect the program - the redirection to Structured Semantic
SRSM had already happened).

## 4. Claude Code's role

All training runs, evaluation runs, log inspection, and this report were
executed and written by Claude Code's own deterministic tooling
(`bootstrap_step_b3_2_train.py`, unmodified from its already-authored
form this phase). SRSM's role in this specific phase was purely as the
subject under test (one of three backbones being evaluated), not as an
active participant in producing, analyzing, or repairing these results -
consistent with every prior finding in this trial (N19-N28/D012):
SRSM's structured-decision role has not yet begun training at
production scale; this report is about the OLD long-generation path
being formally closed out, not about SRSM's new role.
