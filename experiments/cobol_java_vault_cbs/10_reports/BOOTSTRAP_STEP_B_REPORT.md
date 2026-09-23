# Bootstrap Step B — Compositional Hold-out Generalization Trial

**Run date (UTC): 2026-09-24**
**Branch: `experiment/cobol-java-vault-cbs-causal-fix`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
BOOTSTRAP STEP B

Dataset:
total = 40 (0 rejected — 40/40 passed oracle verification on first construction)
train = 32
validation = 4
holdout = 4

SRSM seed1:
compile = 0/4
execute = 0/4
behavior equivalent = 0/4
silent omission = 0/4
repair = 0

SRSM seed2:
compile = 0/4
execute = 0/4
behavior equivalent = 0/4
silent omission = 0/4
repair = 0

SRSM seed3:
compile = 0/4
execute = 0/4
behavior equivalent = 0/4
silent omission = 0/4
repair = 0

Transformer (seed1):
compile = 0/4
execute = 0/4
behavior equivalent = 0/4
silent omission = 0/4
repair = 0

Failure categories:
MOVE+IF+ADD (b037): 3x COMPILE_FAIL, 1x OPEN
PERFORM_VARYING+COMPUTE (b038): 2x COMPILE_FAIL, 2x OPEN
NESTED_IF+LEVEL88 (b039): 2x COMPILE_FAIL, 2x OPEN
EVALUATE+SUBTRACT+DIVIDE (b040): 3x COMPILE_FAIL, 1x OPEN

Gate:
BLOCKED (B-MINIMAL-PASS not achieved: hold-out compile success = 0)

Next recommended action:
Do not claim generalization at this scale. Increase training budget and/or
dataset size before re-attempting Step B (see "What was not controlled
for" below); do not proceed to Bootstrap Step C (REGDCHK0.cob) until a
B-MINIMAL-PASS run exists.
```

---

## 1. Why this report is honest about a negative result

Per instructions §33/§40, this trial's job was to test generalization, not
to manufacture a success. The result — **0/16 hold-out attempts reached
behavioral equivalence**, across 3 SRSM seeds and 1 architecture-matched
Transformer control — is reported in full, with the same rigor as Step A's
and B0's positive results. No pair was repaired, no seed was cherry-picked,
and every failure is categorized rather than hidden.

## 2. Prerequisites confirmed before starting

All three Step B entry conditions (instructions §16) were met before this
trial began:

| Gate | Result |
|---|---|
| B0 Causality Audit | PASS (2 independent defects found and fixed, see `BOOTSTRAP_STEP_B0_REPORT.md`) |
| Causal Prefix Invariance | PASS (100/100 cases, exact `0.0` difference) |
| Step A re-run on fixed model | A-CAUSAL-ROBUST-PASS (3/3 seeds) |

## 3. Dataset — 40 pairs, 0 rejected

40 COBOL→Java pairs were authored (`11_tools/step_b_dataset_pairs.py`,
`REFERENCE_TARGET_AUTHOR = CLAUDE_CODE` for every Java side) covering
`MOVE, ADD, SUBTRACT, MULTIPLY, DIVIDE, COMPUTE, IF/ELSE, nested IF,
EVALUATE, PERFORM TIMES, PERFORM VARYING, PIC 9/X/S9, 88-level, simple
OCCURS`. Every pair was run through the full oracle pipeline
(`11_tools/build_step_b_dataset.py`): GnuCOBOL 3.1.2 compile+execute, then
OpenJDK 21 `javac`/`java` compile+execute, then byte-exact stdout + exit
code comparison. **40/40 passed on first construction; 0 were rejected**
(`10_reports/bootstrap_step_b_dataset_quality_gate.csv`,
`10_reports/bootstrap_step_b_rejected_dataset_pairs.csv` is empty).

**Compositional hold-out split** (fixed, never altered after creation —
`10_reports/bootstrap_step_b_split.json`):

- **Train (32)**: one primary construct at a time, 1-3 variants per family.
- **Validation (4)**: two-construct combinations not present in train
  (`MOVE+ADD`, `IF+COMPUTE`, `PERFORM_TIMES+ADD`, `EVALUATE+MULTIPLY`).
- **Test/hold-out (4)**: genuinely novel 2-3-construct compositions never
  seen in train *or* validation — `MOVE+IF+ADD`, `PERFORM_VARYING+COMPUTE`,
  `NESTED_IF+LEVEL88`, `EVALUATE+SUBTRACT+DIVIDE`. Split is by
  template-family combination, not by superficially re-parameterizing a
  seen example (instructions §20/§21/§26).

**Tokenizer**: `SimpleTokenizer` (unmodified), vocabulary built only from
TRAIN COBOL + TRAIN Java + the four tag strings + a predefined
ASCII-letters/digits/punctuation/whitespace safety net. Validation and test
Java target text was never read while building the vocabulary
(instructions §24). `vocab_size=97`.

## 4. Training configuration and a budget correction made from evidence

Loss scheme is identical to Step A: masked cross-entropy on Java target
tokens only (`labels[:target_start] = -100`), `AdamW lr=0.001
weight_decay=0.0 betas=(0.9,0.95) grad_clip=1.0`. `renewal_k=16` was held
fixed at the tiny preset's official value for every run (instructions §35);
no renewal_k diagnostic sweep was run in this trial.

**Two practical problems were hit and fixed with evidence, not guesses:**

1. An initial attempt used an 8000-step budget (matching Step A's order of
   magnitude). It was manually terminated after ~20 minutes at step 600
   because validation teacher-forced accuracy had already plateaued at
   ~70-71% across three consecutive 200-step checkpoints while train
   accuracy kept climbing — the classic signature of overfitting onset on
   a 32-example set — combined with the causal-reference FFT's O(T)
   per-forward-pass cost making 8000 steps impractical (~2+ hours
   projected at the observed rate). All 4 official runs below instead use
   a **2000-step budget**, chosen from this direct evidence.
2. The first 2000-step attempt was **OOM-killed** (`exit 137`) during the
   free-generation evaluation phase. Root cause: autoregressive generation
   with the causal-reference FFT recomputes `O(T)` individual FFT calls
   per forward pass, once per newly generated token, and PyTorch's default
   multi-threaded FFT buffer allocation across that call volume exhausted
   WSL2's 7.6GB RAM + 2GB swap. Fix: `torch.set_num_threads(1)` in
   `bootstrap_step_b_train.py` (also makes results bit-reproducible), plus
   restructuring the script to save the checkpoint **immediately after
   training, before** the expensive/failure-prone evaluation phase, and
   adding an `--eval_only` mode to decouple retries. No further OOM
   occurred after this fix, across 4 subsequent full runs.

## 5. Results — every run, no cherry-picking

| Run | Steps | Train TF acc (final) | Val TF acc (last ckpt) | Test exact | Test compile | Test execute | Test behavior-equiv | Test OPEN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SRSM seed 1 | 2000 | 99.591% | 72.99% | 0/4 | 0/4 | 0/4 | **0/4** | 1/4 |
| SRSM seed 2 | 2000 | 99.551% | 73.47% | 0/4 | 0/4 | 0/4 | **0/4** | 0/4 |
| SRSM seed 3 | 2000 | 99.589% | 73.39% | 0/4 | 0/4 | 0/4 | **0/4** | 1/4 |
| Transformer control seed 1 | 2000 | 98.929% | 54.29% | 0/4 | 0/4 | 0/4 | **0/4** | 4/4 |

**Aggregate across all 16 hold-out attempts (4 runs x 4 pairs):
Exact Source Match 0/16, Compile Success 0/16, Execution Success 0/16,
Behavioral Equivalence 0/16, Silent Omission 0/16 (every attempt has an
explicit logged status), Claude Repair Count 0.**

A measured asymmetry, recorded rather than omitted: the Transformer
control's validation teacher-forced accuracy (54-58% across checkpoints)
was consistently *lower* than every SRSM seed (70-74%) at the identical
step budget, dataset, tokenizer, and optimizer, yet **all 4** Transformer
hold-out generations were `OPEN` (never emitted a well-formed `</JAVA>`
closing tag within the token budget), versus 0-1/4 `OPEN` for SRSM (the
rest of SRSM's failures reached `COMPILE_FAIL`, i.e. structurally closer to
a complete program even though still wrong). **This trial does not declare
a winner** — both failed the primary hold-out metric identically (0/4) —
it only records what was measured.

## 6. Failure category breakdown

| Hold-out family | COMPILE_FAIL | OPEN |
|---|---:|---:|
| MOVE+IF+ADD (b037) | 3 | 1 |
| PERFORM_VARYING+COMPUTE (b038) | 2 | 2 |
| NESTED_IF+LEVEL88 (b039) | 2 | 2 |
| EVALUATE+SUBTRACT+DIVIDE (b040) | 3 | 1 |

**Qualitative inspection** (SRSM seed 1's generations for b037 and b039):
both were garbled pastiches of fragments from *different* training
examples spliced together — e.g. a generated class named `Provel8` mixing
brace/method syntax from at least two distinct train templates, and a
generated class named `Occurstestif1` whose name alone concatenates the
`OCCURS`-family and `IF`-family train class-name roots. This is direct
evidence the model is **interpolating/blending memorized surface patterns**
from train rather than executing a coherent novel composition — consistent
with 2000 steps over 32 examples being enough to memorize train (>99%
teacher-forced accuracy) but not enough, at this scale, to compose unseen
construct combinations. Generated samples for every attempt are preserved
at `05_srsm_output/bootstrap_step_b/{model}_seed{N}/test/{id}/*.java`
regardless of pass/fail (instructions §18's "save even near-misses"
principle).

## 7. Regularity-stats correlation — not completed, recorded as OPEN

Instructions §34 suggested checking whether failed hold-out samples show a
teacher-forced-laminar / free-generation-turbulent divergence. This
diagnostic was **not performed** in this run — `laminar_fraction` was only
logged during the teacher-forced training loop (where, as in Step A, it
stayed at essentially `1.0`), not per-token during free-generation. Time
budget was consumed by the OOM recovery and three full retrains. Recorded
explicitly as an incomplete item, not silently dropped.

## 8. Gate

```
B-MINIMAL-PASS requirement: hold-out compile success > 0 AND
  hold-out execution success > 0 AND hold-out behavioral equivalence > 0
  AND Claude repair count = 0 for successful examples.

Result: FAIL. Hold-out compile success = 0 across all 16 attempts, so the
first conjunct alone already fails.

B-GENERALIZATION-PASS (>=75% hold-out behavioral equivalence per seed):
also FAIL, trivially, since B-MINIMAL-PASS itself was not reached.

Verdict: BLOCKED.
```

## 9. What this trial honestly supports — and what it does not

**Supported claim**: at a 2000-step / 32-train-example / tiny (3.7M
parameter) scale, with the causality-fixed SRSM, free-running compositional
hold-out generation produced zero compiling Java programs across 3 seeds x
4 hold-out pairs, and an architecture-matched Transformer control under
identical conditions also produced zero. This is a genuine negative result
at this scale and budget.

**Not supported — and not claimed**: that generalization is impossible for
SRSM at larger scale, more training steps, or a larger/richer dataset.
Three specific things were *not* controlled for and remain open for a
follow-up run (instructions §33's "SRSM_can_migrate_VAULT-CBS" caution
applies here with even more force):

1. **Training budget** was capped at 2000 steps for practical/compute
   reasons (see §4). Validation teacher-forced accuracy was still slowly
   rising at step 2000, not clearly plateaued the way it visibly was by
   step 600 in the killed 8000-step attempt — more steps may have helped
   and were not tried under the fixed (non-diagnostic) run.
2. **Dataset size** (32 train examples across 14 families) sits at the low
   end of the instructed 20-100 pair range; a larger, richer dataset was
   not attempted.
3. **No hyperparameter search** (learning rate, `renewal_k` per
   instructions §35's diagnostic-only allowance) was run after the
   B-MINIMAL-PASS failure — instructions require any such diagnostic to be
   a separate, clearly-labeled, non-official run, and none was performed
   in this trial due to time budget.

## 10. Next recommended action

Do not proceed to Bootstrap Step C (`REGDCHK0.cob`, real VAULT-CBS module)
— that step is explicitly gated on Step B results, and this Step B run did
not reach B-MINIMAL-PASS. The recommended next action is a **second Step B
attempt** with an increased (but still bounded and measured) training
budget and/or a larger dataset, run as a clearly-separate, newly-versioned
trial — not a silent retry folded into this one's numbers.

## Reproduction

```bash
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools && \
  python3 build_step_b_dataset.py && \
  ./venv_bootstrap/bin/python bootstrap_step_b_train.py --model srsm --seed 1 --max_steps 2000 && \
  ./venv_bootstrap/bin/python bootstrap_step_b_train.py --model srsm --seed 2 --max_steps 2000 && \
  ./venv_bootstrap/bin/python bootstrap_step_b_train.py --model srsm --seed 3 --max_steps 2000 && \
  ./venv_bootstrap/bin/python bootstrap_step_b_train.py --model transformer --seed 1 --max_steps 2000"
```
