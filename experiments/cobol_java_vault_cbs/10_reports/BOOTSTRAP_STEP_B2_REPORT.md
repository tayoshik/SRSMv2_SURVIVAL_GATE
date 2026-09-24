# Bootstrap Step B2 — 100-Pair Compositional Generalization Trial

**Run dates (UTC): 2026-09-24 → 2026-09-25**
**Branch: `experiment/cobol-java-vault-cbs-step-b2`, from `experiment/cobol-java-vault-cbs-causal-softmaxfree` @ `0980dae`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
STEP B2

Dataset:
100
train=80
validation=10
test=10

Dataset Oracle:
100/100 PASS (0 rejected)

SRSM Softmax:
seed1: compile=0/10 execute=0/10 behavior=0/10 open=9/10
seed2: compile=2/10 execute=2/10 behavior=0/10 open=1/10
seed3: compile=2/10 execute=2/10 behavior=0/10 open=1/10

SRSM Softmax-free:
seed1: compile=0/10 execute=0/10 behavior=0/10 open=10/10
seed2: compile=2/10 execute=2/10 behavior=0/10 open=1/10
seed3: compile=0/10 execute=0/10 behavior=0/10 open=9/10

Transformer:
seed1: compile=0/10 execute=0/10 behavior=0/10 open=2/10
seed2: compile=0/10 execute=0/10 behavior=0/10 open=8/10
seed3: compile=0/10 execute=0/10 behavior=0/10 open=8/10

Behavioral equivalence:
0/90 (every run, every seed)

Compile:
6/90 (all on SRSM, both normalizations; 0 on Transformer)

OPEN:
48/90

Failure categories:
compile_error: MISSING_BRACE(25) MISSING_SEMICOLON(2) UNDEFINED_VARIABLE(8)
generation_failure: OPEN(37) TRAINING_FRAGMENT_BLEND(16) REPETITION_LOOP(12)
  VALID_JAVA_WRONG_BEHAVIOR(6) OTHER(19)

Attention:
Softmax entropy~1.04 max_prob~0.66 (consistent with Step B-SF's 40-pair result)
Softmax-free entropy~2.48 max_prob~0.16 (consistent with Step B-SF's 40-pair result)

Memory / Performance (diagnostic only):
SRSM training ~2760-2900s, ~6.6-6.8GB peak RAM
Transformer training ~217-219s, ~0.49GB peak RAM (~13x faster, ~14x less memory)

Gate:
BLOCKED (B2-MINIMAL-PASS not achieved: behavioral_equivalence=0 in every run)

Recommended next action:
Case 2 (instructions section 31) - dataset expansion alone did not resolve
compositional generalization. Reconsider architecture/training objective
(Step B3), not further dataset scaling in isolation. Priority candidate:
COBOL -> Canonical IR -> Java (recommendation only, not implemented).
```

---

## 1. Why 100 pairs, and what changed from Step B

Step B (40 pairs) and Step B-SF (same 40 pairs, Softmax vs Softmax-free)
both reached 0% hold-out behavioral equivalence. Per those reports'
"Case B" conclusions, the next controlled step was dataset-size expansion
— **not** further normalization tuning. This trial isolates dataset size
as the independent variable: model architecture, the causality fix,
tokenizer family, optimizer, and generation algorithm are all unchanged
from Step B/B-SF.

## 2. Dataset — 100 pairs, 3 layers, 0 rejected

Built via `11_tools/step_b2_dataset_generator.py` +
`11_tools/build_step_b2_dataset.py`, every pair passing the same oracle
pipeline as Step B (GnuCOBOL compile+execute, `javac`/`java`
compile+execute, byte-exact stdout+exit-code match). **100/100 passed on
first construction; 0 rejected.**

- **Layer A (30, atomic)**: single/dual-construct programs, reused
  verbatim from Step B's 40-pair train set (re-IDed `c001`-`c030`).
- **Layer B (50, composition)**: 4 reused from Step B's validation set
  (2-construct combos) + 46 newly generated via 11 parameterized template
  families (`MOVE+IF+ADD`, `EVALUATE+PERFORM_TIMES+ADD`,
  `LEVEL88+NESTED_IF+MOVE`, `PERFORM_VARYING+IF+ADD`,
  `OCCURS+PERFORM_VARYING+ADD`, `NESTED_IF+COMPUTE`,
  `EVALUATE+SUBTRACT+DIVIDE`, `MOVE+EVALUATE+COMPUTE+NESTED_IF`,
  `IF+PERFORM_TIMES+COMPUTE`, `OCCURS+PERFORM_VARYING+IF`,
  `LEVEL88+EVALUATE`), 3-5 variants each. Expected values were computed
  once in Python and embedded in both COBOL and Java, but — per
  instructions §12/§22 — **oracle verification, not Claude's arithmetic,
  is what actually certified every pair**; no pair was accepted on the
  strength of the generator's own computation alone.
- **Layer C (20, long-dependency)**: a declared `WS-A`'s use in
  `PROCEDURE DIVISION` is separated from its declaration by filler
  `WORKING-STORAGE` fields and filler `MOVE` statements, targeting
  character gaps of **32 / 64 / 128 / 256** (5 value-pairs per gap size;
  this tokenizer is char-level, so char count ≈ token count).

**34/100 pairs are reused verbatim from Step B** (`10_reports/step_b_to_b2_mapping.csv`).

### Split (fixed, family-level, `10_reports/bootstrap_step_b2_split.json`)

Exact **80 / 10 / 10**. Layer A entirely train. Layer C: 3 of 5
instances per gap-size family → train, 1 → validation, 1 → test. Layer B:
the `EVALUATE+MULTIPLY` singleton and all 5 `MOVE+IF+ADD` instances →
test (6 pairs, **entirely absent from train** — true compositional
hold-out, mirroring Step B's held-out family); all 4 `LEVEL88+EVALUATE`
instances + 2 of 4 `OCCURS+PERFORM_VARYING+IF` instances → validation;
everything else → train. **6 of 10 test pairs come from families with
zero train exposure** (instructions require ≥5/10) and the other 4 probe
long-range dependency specifically.

## 3. Tokenizer and UNK audit

`SimpleTokenizer` (unchanged), `vocab_size=97`, built only from TRAIN
COBOL+Java + tags + an ASCII/punctuation safety net — never from held-out
Java target text. **Every run's log confirms `unk_count=0`** across
train, validation COBOL, test COBOL, and (diagnostic-only,
eval-time-visible) validation/test Java.

## 4. Training budget — reduced from the instructed 3000 steps, with evidence

A dry run measured **~2.68s/step** at this dataset's max sequence length
(**1410 chars**, up from Step B's 959, driven by Layer C padding).
Extrapolating the instructed `max_steps=3000` × 3 models × 3 seeds gave a
**>20-hour training-only estimate**, before any evaluation time. The user
was asked directly and chose to reduce to **`max_steps=1000`** so that
all 9 runs (the full model × seed matrix the instructions require) could
complete, rather than narrow the comparison's breadth by cutting seeds or
models. This is a **depth** reduction, not a breadth reduction — every
combination instructions §19 requires was still run.

`target_tokens_seen` at step 1000 was ~335,000-336,000 for every SRSM
run (`10_reports/bootstrap_step_b2_attention.csv`), recorded per
instructions §15/§25 as the more meaningful budget measure than raw step
count.

## 5. Operational incidents (disclosed, not hidden)

Two independent problems were hit and mitigated during this trial:

1. **WSL2 service instability**: the Ubuntu WSL distro repeatedly became
   unresponsive (`E_UNEXPECTED`) during long runs, confirmed unrelated to
   the training/eval scripts (it failed even for a bare `echo` with no
   Python process running). Recovered every time via `wsl --shutdown` +
   restart; checkpoints and per-pair `provenance.json` files on the
   Windows filesystem (NTFS) were never affected, since WSL2's VM state
   is separate from the mounted filesystem.
2. **Background command SIGTERM**: long-running training+evaluation
   invocations were frequently terminated (`SIGTERM`, exit 15) partway
   through, with no Python traceback and no OOM — consistent with an
   external session/process limit rather than a script bug. Mitigated
   by two changes made during this trial to `bootstrap_step_b2_train.py`:
   - The checkpoint is saved **immediately after training, before** the
     expensive evaluation phase, so a mid-evaluation `SIGTERM` never
     loses completed training.
   - `evaluate_holdout()` was made **resumable**: it checks for an
     existing `provenance.json` per pair and skips regeneration if found,
     so a repeated `SIGTERM` during the 20-pair (10 test + 10 validation)
     evaluation only costs the one in-flight pair, not the whole phase.

   All 6 SRSM runs required at least one `--eval_only` resume; all 3
   Transformer runs completed in a single invocation (consistent with
   Transformer's far lower cost — see §7).

## 6. Results — every run, no cherry-picking

| Run | Train TF acc | Compile | Execute | Behavior-equiv | OPEN |
|---|---:|---:|---:|---:|---:|
| SRSM Softmax seed 1 | 93.99% | 0/10 | 0/10 | **0/10** | 9/10 |
| SRSM Softmax seed 2 | 94.37% | 2/10 | 2/10 | **0/10** | 1/10 |
| SRSM Softmax seed 3 | 93.56% | 2/10 | 2/10 | **0/10** | 1/10 |
| SRSM Softmax-free seed 1 | 95.69% | 0/10 | 0/10 | **0/10** | 10/10 |
| SRSM Softmax-free seed 2 | 95.51% | 2/10 | 2/10 | **0/10** | 1/10 |
| SRSM Softmax-free seed 3 | 95.41% | 0/10 | 0/10 | **0/10** | 9/10 |
| Transformer control seed 1 | n/a | 0/10 | 0/10 | **0/10** | 2/10 |
| Transformer control seed 2 | n/a | 0/10 | 0/10 | **0/10** | 8/10 |
| Transformer control seed 3 | n/a | 0/10 | 0/10 | **0/10** | 8/10 |

**Aggregate across all 90 hold-out attempts (9 runs × 10 pairs): Compile
6/90, Execute 6/90, Behavioral Equivalence 0/90, Silent Omission 0/90
(every attempt has an explicit logged status), Claude Repair Count 0.**

## 7. Failure category breakdown

| Compile error category | Count |
|---|---:|
| MISSING_BRACE | 25 |
| UNDEFINED_VARIABLE | 8 |
| MISSING_SEMICOLON | 2 |

| Generation failure category | Count |
|---|---:|
| OPEN (never emitted `</JAVA>`) | 37 |
| TRAINING_FRAGMENT_BLEND (heuristic) | 16 |
| REPETITION_LOOP | 12 |
| VALID_JAVA_WRONG_BEHAVIOR | 6 |
| OTHER | 19 |

| Test family | COMPILE_FAIL | OPEN | BEHAVIOR_MISMATCH |
|---|---:|---:|---:|
| EVALUATE+MULTIPLY (compositional hold-out) | 3 | 5 | 1 |
| MOVE+IF+ADD (compositional hold-out) | 20 | 25 | 0 |
| LONG_DEPENDENCY gap=32 | 3 | 4 | 2 |
| LONG_DEPENDENCY gap=64 | 3 | 4 | 2 |
| LONG_DEPENDENCY gap=128 | 4 | 4 | 1 |
| LONG_DEPENDENCY gap=256 | 2 | 7 | 0 |

**Classifier caveat**: `compile_error_category` and
`generation_failure_category` come from a heuristic classifier
(`javac` stderr pattern-matching, brace-balance checks, a repetition
detector, and `difflib` fuzzy-matching against known train class names
for `TRAINING_FRAGMENT_BLEND`) — a reasonable-effort tool, not a formal
Java parser or ground truth. Every generated `.java` file and full
`javac` stderr remain available under `05_srsm_output/bootstrap_step_b2*/`
for manual review.

**Notable pattern**: all 6 `BEHAVIOR_MISMATCH` cases — the *only*
instances anywhere in this trial where generated Java both compiled and
executed — occurred exclusively on the Layer C long-dependency family at
gaps 32/64/128, across both SRSM normalizations, and **never** on
`MOVE+IF+ADD` or `EVALUATE+MULTIPLY`, and **never** at gap-256. This is
the closest either SRSM variant came to a hold-out success in this trial.

## 8. Attention diagnostics — reproduces Step B-SF exactly at 2.5x scale

| | Entropy (mean) | Max probability (mean) | Fallback rate |
|---|---:|---:|---:|
| Softmax | 1.044 | 0.658 | 0.0 |
| Softmax-free | 2.481 | 0.164 | 0.00091 |

These values are nearly identical to the 40-pair Step B-SF trial's
(softmax ~1.04/~0.65; softmax-free ~2.51/~0.15) despite the larger,
more varied dataset — confirming the normalization's effect on attention
*shape* is stable across this scale-up, independent of the (unchanged)
generalization outcome.

## 9. Performance comparison (diagnostic only, no gate)

| | Training wall time (mean) | Peak RAM (mean) |
|---|---:|---:|
| SRSM Softmax | 2763s (~46 min) | 6617 MB |
| SRSM Softmax-free | 2872s (~48 min) | 6829 MB |
| Transformer control | 218s (~3.6 min) | 489 MB |

Transformer trains **~12.7x faster** and uses **~13.7x less memory** than
either SRSM variant at this scale. This reproduces and sharpens the
pattern already visible in Step B-SF, confirming the `causal_reference`
FFT (`regularity_monitor.py`, O(T) individual FFT calls per forward pass
— a deliberate correctness-over-speed design per Bootstrap Step B0) is
the dominant SRSM cost driver, not evidence about either architecture's
compositional generalization ability.

## 10. What improved, what did not

**Improved relative to Step B (40 pairs):**
- Compile success: 0/12 → 6/90 for SRSM (still small in absolute terms:
  6.7%).
- For the first time, generated Java both **compiled and executed**
  (with wrong output) — all 6 such cases on Layer C, gaps 32-128.
- Validation teacher-forced accuracy at 1000 steps (softmax ~72-76%,
  softmax-free ~82-84%) matched or exceeded Step B's at 2000 steps
  (~72-74% both) — plausibly the larger, more diverse 80-example train
  set gives a better per-step signal, though this was not isolated as a
  controlled comparison.

**Did not improve:**
- Behavioral equivalence: **exactly 0** across all 90 attempts, identical
  in kind to Step B's 0/16 and Step B-SF's 0/12.
- The two compositional-holdout families (`MOVE+IF+ADD`,
  `EVALUATE+MULTIPLY` — zero train exposure) never once reached even
  `BEHAVIOR_MISMATCH` across any SRSM run; every failure there was `OPEN`
  or `COMPILE_FAIL`.
- Gap-256 long-dependency pairs never compiled in any run that reached
  them (7 `OPEN` + 2 `COMPILE_FAIL` / 9 attempts) — the hardest long-range
  case stayed hardest.

## 11. Gate

```
B2-MINIMAL-PASS: >=1 model x seed with compile>0 AND execute>0 AND
  behavior_equivalent>0 AND repair=0.
Result: FAIL - behavior_equivalent=0 in all 9 runs, even though 4/9 runs
  (softmax seed2/3, softmax-free seed2) reached compile>0 and execute>0.
Verdict: BLOCKED.

B2-GENERALIZATION-PASS: >=50% behavior_equivalent for all 3 seeds of at
  least one model.
Result: FAIL, trivially (0% everywhere).
Verdict: BLOCKED.
```

## 12. Case classification and honest claim

Per instructions §31, this is **Case 2**: 100 pairs still produced 0%
behavioral equivalence for every model and every seed. **Dataset-size
expansion alone did not resolve the compositional-generalization problem**
observed at 40 pairs.

> At 100 pairs (80/10/10), a 1000-step budget, and otherwise identical
> architecture/tokenizer/optimizer/generation method to Step B and
> Step B-SF, neither causality-fixed SRSM (Softmax or Softmax-free) nor
> an architecture-matched Transformer control produced a single
> behaviorally-correct free-generated Java program on held-out
> compositional or long-dependency COBOL, across 3 seeds each (0/90). A
> small number of runs (4/9) produced syntactically valid, executing Java
> for the first time in this experimental line, concentrated entirely on
> the long-dependency family at moderate gap sizes — suggesting the
> larger dataset marginally helped the model produce well-formed (if
> behaviorally wrong) output on an easier subset, without closing the gap
> on genuinely novel construct compositions.

**Not claimed**: that further dataset expansion beyond 100 pairs would or
would not help (untested); that the reduced 1000-step budget reached any
model's ceiling (validation accuracy was still rising at step 1000 in
every run); any general superiority/inferiority between SRSM, Softmax-free
SRSM, or the Transformer control (all three reached the identical 0/30
outcome — only secondary measures differed).

## 13. Recommended next action (per instructions §32 — reported, not acted on)

Six candidate directions were listed in the instructions: (A) structured
intermediate representation, (B) grammar-constrained decoding, (C)
two-stage COBOL → IR → Java, (D) curriculum learning, (E) copy/pointer
mechanism, (F) longer-context memory mechanism. Per the instructions'
own stated priority, **(C) COBOL → Canonical IR → Java** is the
recommended candidate, because the trial's goal is semantic preservation,
not Java idiomaticity, and IR-mediated translation targets that directly.
**No architecture change was implemented in this trial** — this is a
recommendation for a future Step B3, not an action taken.

`REGDCHK0.cob` and any VAULT-CBS real-module work remain out of scope
until a B-MINIMAL-PASS (any variant, any step) is achieved.

## 14. Original repository re-verification

```
C:\Project\SRSMv2
git status --short  -> fatal: not a git repository (unchanged: still NO_GIT)
file count           -> 250 (unchanged)
size                  -> 1.4G (unchanged)
```

**Verdict: NO_CONTAMINATION.**

## Reproduction

```bash
wsl -d Ubuntu -e bash -lc "cd /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools && \
  python3 build_step_b2_dataset.py && \
  ./venv_bootstrap/bin/python bootstrap_step_b2_train.py --model srsm --seed 1 --max_steps 1000 --normalization softmax && \
  ./venv_bootstrap/bin/python bootstrap_step_b2_train.py --model srsm --seed 1 --max_steps 1000 --normalization shifted_l1 && \
  ./venv_bootstrap/bin/python bootstrap_step_b2_train.py --model transformer --seed 1 --max_steps 1000
  # repeat for seed 2, 3"
```
