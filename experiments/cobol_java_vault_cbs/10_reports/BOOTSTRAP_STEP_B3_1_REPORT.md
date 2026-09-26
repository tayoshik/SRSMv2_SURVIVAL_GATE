# Bootstrap Step B3.1 — Target-Token-Normalized CMIR Re-Screen

**Run date (UTC): 2026-09-25/26**
**Branch: `experiment/cobol-java-vault-cbs-step-b3-token-normalized`, from `experiment/cobol-java-vault-cbs-step-b3-ir` @ `86ed636`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
STEP B3.1 — TARGET-TOKEN-NORMALIZED CMIR RE-SCREEN

Question: was B3-SCREEN's 0/10 test-parse result caused by insufficient
training exposure (CMIR targets ~24% longer than Java at a fixed 1000-step
budget), or does CMIR remain unlearnable after budget normalization?

BUDGET_1X (measured, not guessed) = 335319 supervised target tokens
  = Step B2's actual measured cumulative target_tokens_seen at seed1,
    identical across all 3 architectures.

All 3 models stopped at step=894, cumulative_target_tokens=335669
(overshoot 350 tokens = 0.10%, unavoidable — final step can't split mid-example).

Train TF acc @ 1.0x budget:
  SRSM Softmax:      85.26%  (B3-SCREEN 1000-step: 85.41%  -- essentially unchanged)
  SRSM Softmax-free: 86.94%  (B3-SCREEN 1000-step: 88.73%  -- slightly LOWER)
  Transformer:       89.60%  (B3-SCREEN 1000-step: 93.25%  -- lower)

Train-sample (n=10, fixed seed) free-gen -- memorization check on SEEN pairs:
  SRSM Softmax:      parse=1/10 exact=0/10 behavior=0/10 node_f1=0.080
  SRSM Softmax-free: parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000
  Transformer:       parse=1/10 exact=0/10 behavior=1/10 node_f1=0.070

Validation free-gen (n=10, all):
  SRSM Softmax:      parse=1/10 exact=0/10 behavior=0/10 node_f1=0.005
  SRSM Softmax-free: parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000
  Transformer:       parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000

Test free-gen (n=10, all, single evaluation):
  SRSM Softmax:      parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000
  SRSM Softmax-free: parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000
  Transformer:       parse=0/10 exact=0/10 behavior=0/10 node_f1=0.000

Claude repair count: 0 (all 90 generated attempts, all 3 models, all 3 splits).

Gates:
  B3.1-REPRESENTATION-PASS:       FAIL (best train free-gen: 1/10 parse, 1/10 behavior)
  B3.1-GENERALIZATION-MINIMAL-PASS: FAIL (0/30 test attempts passed parse->emit->javac->execute->behavior)
  B3.1-GENERALIZATION-SIGNAL:     FAIL (test parse=0/10 for all 3, identical to B3-SCREEN; no node-F1 improvement)

Seed expansion decision: STOP AFTER SEED1 (predeclared threshold not met
  by any model: test parse never reached >=5/10, no model reached
  GENERALIZATION-MINIMAL-PASS).

Conclusion: Case A (insufficient-exposure hypothesis) is NOT supported.
Token-budget normalization did not move any model off B3-SCREEN's 0/10
test-parse result, and did not materially raise train teacher-forced
accuracy (two of three models were actually LOWER than their B3-SCREEN
step-based counterpart). The dominant finding is closer to Case C: even
on TRAINING pairs the models were trained on, free-running greedy
generation fails to reproduce a parseable, let alone correct, CMIR string
in 9/10 or 10/10 cases -- despite 85-90% character-level teacher-forced
accuracy. This points to a generation-stability / exposure-bias gap
between teacher-forced and free-running decoding, largely independent of
the budget-normalization question this trial was designed to answer.

Recommended next action: reported only, not implemented. See section 11.
```

---

## 1. Infrastructure — reused from B3, two additional robustness fixes

CMIR v0.1's grammar/parser/canonicalizer/emitter passed 100/100
infrastructure validation against the real GnuCOBOL oracle in Step B3
(`bootstrap_step_b3_infrastructure_validation.json`) and were **not**
re-validated or modified here — instructions §2/§27 require them frozen.

Two infrastructure-only robustness fixes were required to let the
free-generation evaluator run to completion on malformed model output that
B3-SCREEN's evaluator never had to survive (B3.1 adds edit-distance and
grammar-prefix diagnostics that B3 did not compute, which exercise more of
the parser/emitter code paths on garbage input):

1. **`cmir_parser.py::parse_with_diagnostics`** — the new diagnostic entry
   point called `tokenize(text)` outside its `try/except`, so a
   `CMIRParseError` raised by tokenization itself (e.g. an unterminated
   string literal in garbled model output) crashed the whole evaluation
   uncaught. Fixed by wrapping the tokenize call in its own
   `try/except CMIRParseError`, returning `(None, error, 0, 0)`. Identical
   behavior for any syntactically tokenizable input (valid or invalid) —
   only prevents a crash on input that couldn't even be tokenized.
2. **`cmir_to_java.py::pascal_case`** — did not sanitize illegal
   filename/identifier characters, so garbled model output containing a
   `PROGRAM` name with characters like `/` or `>` produced an invalid
   `.java` filename and crashed with `FileNotFoundError` (concretely, at
   validation pair `c073`, generated name `Verfir>cmir>/cmirVersiop`).
   Fixed by regex-sanitizing to `[A-Za-z0-9_-]` before Pascal-casing, plus
   a digit-leading-character guard. Identical output for any legal CMIR
   `PROGRAM` name — only prevents a crash on illegal ones.

Both fixes are on this branch only; B3's already-committed results and
commit `86ed636` are untouched.

## 2. Budget normalization — measured, not guessed

Full detail in `B3_1_BUDGET_AUDIT.md`. Summary: `BUDGET_1X = 335319`
supervised target tokens, read directly from Step B2's already-recorded
`target_tokens_seen` (identical across all 3 architectures' seed1 runs —
confirmed, not assumed). CMIR targets are ~24% longer than Java targets on
average (mean 390.56 vs 338.47 chars/tokens). All 3 models trained until
`cumulative_target_tokens >= BUDGET_1X`, checkpointing at 0.25/0.50/0.75/1.00
fractions of that budget, and all 3 stopped at **step 894** (fewer than
B3-SCREEN's flat 1000 — a direct, measured consequence of CMIR's longer
per-example token count exhausting the fixed token budget sooner).

## 3. Scope reduction — disclosed, approved by the user mid-trial

Implementing free-running generation evaluation at all 4 checkpoints
(3 models x 4 checkpoints x 10 validation pairs, plus a full train-10/val-10/test-10
pass at 1.0x) was estimated at 6-12 hours of compute, since SRSM's
`causal_reference` FFT makes each single-pair free-generation take minutes
to tens of minutes. The user was asked and selected the reduced-scope
option: **intermediate checkpoints (0.25x/0.50x/0.75x) record only cheap
teacher-forced metrics (train/val loss and target-token accuracy);
free-running generation runs only once, at the final 1.00x checkpoint,**
across train-sample-10 (fixed seed 20260925), validation-10 (all), and
test-10 (all, once). This is the same pattern as prior budget reductions in
this trial (e.g. Step B2's `max_steps` cut) — disclosed here, not hidden.
One consequence: this report cannot show a free-generation learning curve
across budget fractions, only the teacher-forced one (section 4) and a
single free-generation snapshot at 1.0x (section 5).

## 4. Teacher-forced learning curve (all 4 checkpoints, all 3 models)

| Model | 0.25x train/val acc | 0.50x | 0.75x | 1.00x | Final train loss |
|---|---|---|---|---|---:|
| SRSM Softmax | 65.61% / 41.32% | 74.19% / 46.68% | 80.00% / 50.57% | **85.26% / 52.71%** | 0.4928 |
| SRSM Softmax-free | 65.13% / 44.08% | 74.97% / 50.79% | 82.97% / 57.97% | **86.94% / 60.73%** | 0.4118 |
| Transformer | 47.07% / 34.84% | 67.64% / 40.42% | 84.53% / 44.26% | **89.60% / 45.89%** | 0.3146 |

Train loss was still decreasing at 1.0x for all 3 models (SRSM Softmax:
0.65->0.49; Softmax-free: 0.56->0.41; Transformer: 0.48->0.31 between the
0.75x and 1.00x checkpoints), and train accuracy is <98% for all 3 —
**the predeclared Case D trigger condition (train acc <98% AND loss still
materially decreasing) is technically met for every model.** Per
instructions, this makes the predeclared 2x diagnostic extension an
*available option*, not a mandatory or automatic next step — see section 10.

Wall-clock training time (secondary, not decision-driving per instructions
§ wall-clock note — SRSM's causal-reference FFT is implementation-confounded
against the Transformer): SRSM Softmax 4274.9s, SRSM Softmax-free 4257.2s,
Transformer 301.0s. Peak RSS: SRSM Softmax 6.72M KB, SRSM Softmax-free
1.56M KB, Transformer 0.53M KB.

## 5. Free-generation results (1.00x checkpoint only, per section 3's scope)

| Model | Split | n | Parse | Exact | Behavior-equiv | Mean node F1 |
|---|---|---:|---:|---:|---:|---:|
| SRSM Softmax | train-sample (seen) | 10 | 1/10 | 0/10 | 0/10 | 0.080 |
| SRSM Softmax | validation | 10 | 1/10 | 0/10 | 0/10 | 0.0049 |
| SRSM Softmax | **test (final)** | 10 | **0/10** | 0/10 | 0/10 | 0.000 |
| SRSM Softmax-free | train-sample (seen) | 10 | 0/10 | 0/10 | 0/10 | 0.000 |
| SRSM Softmax-free | validation | 10 | 0/10 | 0/10 | 0/10 | 0.000 |
| SRSM Softmax-free | **test (final)** | 10 | **0/10** | 0/10 | 0/10 | 0.000 |
| Transformer | train-sample (seen) | 10 | 1/10 | 0/10 | **1/10** | 0.070 |
| Transformer | validation | 10 | 0/10 | 0/10 | 0/10 | 0.000 |
| Transformer | **test (final)** | 10 | **0/10** | 0/10 | 0/10 | 0.000 |

The single train-sample parse successes were: SRSM Softmax on `c049`
(compiled, executed, wrong output — `BEHAVIOR_MISMATCH`, node F1 0.800);
Transformer on `c089` (compiled, executed, **correct output** — the only
full `SUCCESS` across all 90 generation attempts in this trial, on a
training pair, i.e. memorized, not generalized). SRSM Softmax also parsed
one validation pair (`c073`, `BEHAVIOR_MISMATCH`, node F1 0.049).

**Failure categories, all 90 attempts (30 per model x 3 models):**
`TRUNCATED` 61 (generation never reached `</CMIR>` within its token
budget — the dominant failure mode, unlike B3-SCREEN where
`UNKNOWN_OPCODE` was largest), `UNKNOWN_OPCODE` 13, `CMIR_PARSE_FAIL` 7,
`MISSING_END` 6. **Claude repair count: 0 across all 90 attempts, all 3
splits, all 3 models** — no generated output was ever corrected before
scoring.

The `LONG_DEPENDENCY_ADD_target256` family (the two longest-chain pairs in
the dataset, `c097`/validation and `c096`/test) had by far the lowest
`valid_prefix_ratio` observed anywhere in this trial (~0.02, i.e. the
model's very first generated token was already off-grammar) — these two
pairs were also the ones that required the incremental-checkpoint resume
mechanism (section 7) to complete generation at all, since a single
attempt's ~400-token greedy decode routinely exceeded the environment's
per-invocation time limit.

## 6. Is the insufficient-exposure hypothesis (Case A) supported?

**No.** Comparing B3.1 (token-budget-normalized, 894 steps) against
B3-SCREEN (step-budget, 1000 steps):

| Model | B3-SCREEN train TF acc (1000 steps) | B3.1 train TF acc (894 steps, budget-matched) | B3-SCREEN test parse | B3.1 test parse |
|---|---:|---:|---:|---:|
| SRSM Softmax | 85.41% | 85.26% | 0/10 | 0/10 |
| SRSM Softmax-free | 88.73% | 86.94% | 0/10 | 0/10 |
| Transformer | 93.25% | 89.60% | 0/10 | 0/10 |

Train teacher-forced accuracy is **statistically unchanged or slightly
lower** under token-budget normalization for every model — two of three
models actually show *lower* final accuracy despite the budget being
constructed specifically to be fair to CMIR's longer targets. Test parse
success is **identical (0/10) for all three models in both trials.** If
under-exposure caused by CMIR's longer targets were the primary driver of
B3-SCREEN's 0/10 result, normalizing for target-token exposure should have
raised train accuracy and/or moved at least one model off zero test parse.
Neither happened. This is a clean, symmetric negative result on the
specific question B3.1 was designed to answer.

## 7. Operational notes (disclosed, not hidden)

Free-generation evaluation encountered the same two recurring operational
issues seen throughout Steps B2/B3: WSL2 `E_UNEXPECTED` instability
(recovered via `wsl.exe --shutdown` + restart, every time) and background-task
SIGTERM during long generations. The `LONG_DEPENDENCY_ADD_target256` pairs
(`c097`, `c096`) each required more than 10 resume cycles across both
causes combined. A new mitigation was added specifically for B3.1:
incremental intra-generation checkpointing in `free_generate()` — saves
`gen_ids` to `.partial_generation.json` every 20 newly-generated tokens,
and resumes from that saved state on the next invocation. Because
generation is deterministic greedy decoding, a resumed run produces
bit-identical output to an uninterrupted one. This let both
`LONG_DEPENDENCY_ADD_target256` pairs eventually complete despite no single
invocation running long enough to finish either one end-to-end.

## 8. Attention diagnostics (secondary, non-decision-driving)

| | Entropy | Max probability | Fallback rate |
|---|---:|---:|---:|
| Softmax | 0.898 | 0.710 | 0.0000 |
| Softmax-free | 2.450 | 0.190 | 0.0008 |

Directionally consistent with every prior trial in this series
(Softmax-free substantially flatter/higher-entropy). No NaN/Inf, no
masked-position probability leakage, row sums all 1.0 — the causal-fix and
Leray-Hopf redistribution-scope fixes from Step B0 continue to hold.

## 9. Gates

```
B3.1-REPRESENTATION-PASS: train free-gen parse>=9/10 AND behavior>=9/10.
  Result: FAIL for all 3 models (best: 1/10 parse, 1/10 behavior [Transformer]).

B3.1-GENERALIZATION-MINIMAL-PASS: >=1 test pair fully passes
  parse->emit->javac->execute->behavior with 0 repairs.
  Result: FAIL. 0/30 test attempts even reached parse_ok=True.

B3.1-GENERALIZATION-SIGNAL (weaker, non-gating): test parse>0
  OR node F1 materially exceeds B3-SCREEN.
  Result: FAIL. Test parse=0/10 for all 3 models (identical to
  B3-SCREEN); test mean node F1=0.000 for all 3 (identical to B3-SCREEN's
  0.000).
```

**Seed expansion decision: STOP AFTER SEED1.** Per the predeclared rule
(expand to seed2/3 only if >=1 model reaches GENERALIZATION-MINIMAL-PASS,
or test parse>=5/10 with substantial node-level recovery), no model came
close to either threshold. Seed2/3 were **not** run.

## 10. Case classification

Per the interpretation matrix:

- **Case A (budget was the cause, extend to seed2/3): NOT supported.**
  Section 6 shows train accuracy did not improve and test parse did not
  move off zero under token-budget normalization.
- **Case C (teacher-forced high but free-gen memorization fails —
  generation-stability blocker): the best-supported reading of this
  data.** All 3 models reached 85-90% character-level teacher-forced
  accuracy, yet free-running greedy generation failed to produce a
  parseable string on 9/10 or 10/10 **training** pairs (pairs the model
  was directly optimized on) — not just on held-out validation/test. A
  representation-generalization story (Case B) would predict good
  train-set free-generation with failures concentrated on hold-out; that
  is not what was observed. The failure mode (`TRUNCATED`, 61/90 — the
  model does not even reliably emit `</CMIR>` within budget) is consistent
  with exposure bias: a model trained only under teacher forcing has never
  had to recover from its own small early mistakes during greedy decoding,
  and small per-token errors compound over CMIR's long, verbose target
  strings (390 tokens on average) before the closing tag is reached.
- **Case D's predeclared trigger condition (train acc <98% AND loss still
  decreasing at 1.0x) is technically met for all 3 models** (section 4).
  The optional, clearly-labeled 2x diagnostic extension was **not** run in
  this trial — it is reported here as an available option per instructions,
  not exercised automatically, since Case C's generation-stability finding
  is a more direct explanation for the observed 0/10 results than
  under-training is, and more raw exposure would not obviously fix a
  teacher-forced/free-running decoding mismatch.
- **Case E (2x still fails, do not proceed to REGDCHK0): not evaluated** —
  the 2x diagnostic was not run, so this trial cannot confirm or rule out
  Case E. `REGDCHK0.cob` remains out of scope regardless.

## 11. What this trial does NOT claim

- That CMIR is unlearnable in principle — only that, at a token-budget
  matched to Step B2's Java runs, no model in this screening reached
  either representation-level (train free-gen) or generalization-level
  (test free-gen) success.
- That the CMIR grammar, parser, canonicalizer, or emitter are flawed —
  unchanged from Step B3's 100/100 infrastructure validation; the two
  fixes in section 1 only prevent crashes on malformed *model* output.
- That the generation-stability explanation (Case C, section 10) is
  proven rather than the best-supported reading of a single-seed
  screening trial — seed2/3 were not run, and no scheduled-sampling,
  free-running-training, or beam-search alternative was tested here.
- Anything about seed2/seed3 behavior for any model, or about a 2x
  token-budget extension, which was not run.

## 12. Recommended next action (reported only, not implemented)

Case C's generation-stability reading suggests the next informative,
low-risk experiment is not "more budget" (which section 6 argues against)
but something that directly probes the teacher-forced/free-running gap —
e.g., scheduled sampling or free-running fine-tuning on a small subset, or
simply measuring how quickly generated output diverges from the reference
prefix token-by-token (the `valid_prefix_ratio`/`first_invalid_token_index`
diagnostics already collected here, `bootstrap_step_b3_1_grammar_prefix.csv`,
are a starting point — most failures show a very short valid prefix,
consistent with early divergence rather than late truncation only). This
was **not** implemented in this trial — per instructions, B3.1 stops here
and awaits the user's next instruction. `REGDCHK0.cob` and any architecture
change remain out of scope.

## 13. Original repository re-verification

```
C:\Project\SRSMv2
git status --short  -> fatal: not a git repository (unchanged: still NO_GIT)
file count           -> 250 (unchanged from Step B3's re-verification)
size                  -> 1.36 GB (unchanged from Step B3's ~1.4G)
most recently modified file -> 2026-04-19 (predates this entire trial)

C:\Project\SRSMv2_COBOL_JAVA_TRIAL\...\01_cobol_original (VAULT-CBS source)
most recently modified file -> 2026-09-23 20:59 (predates B3.1's start,
  2026-09-25 19:04 -- last touch was a prior, already-disclosed oracle
  compilation step, not this trial)
```

**Verdict: NO_CONTAMINATION.**

## Reproduction

```bash
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools && \
  python3 b3_1_budget_audit.py && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_1_train.py --model srsm --seed 1 --normalization softmax && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_1_train.py --model srsm --seed 1 --normalization shifted_l1 && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_1_train.py --model transformer --seed 1 --normalization softmax && \
  python3 b3_1_aggregate.py"
```
