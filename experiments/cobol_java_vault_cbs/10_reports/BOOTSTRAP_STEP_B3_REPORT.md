# Bootstrap Step B3 — Canonical Migration IR Generalization Trial (B3-SCREEN)

**Run date (UTC): 2026-09-25**
**Branch: `experiment/cobol-java-vault-cbs-step-b3-ir`, from `experiment/cobol-java-vault-cbs-step-b2` @ `b9ddd31`**
**Original repository (`C:\Project\SRSMv2`) untouched — verified before and after.**

```
STEP B3 — CANONICAL MIGRATION IR

Infrastructure:
CMIR version = 0.1
Reference pairs = 100
Reference parse = 100/100
Emitter compile = 100/100
Emitter execution = 100/100
Emitter behavioral equivalence = 100/100 (vs real GnuCOBOL oracle)

Dataset:
total=100
train=80
validation=10
test=10
split_changed=NO

SRSM Softmax seed1:
IR parse = 0/10
IR exact = 0/10
node F1 = 0.000
behavior equivalent = 0/10

SRSM Softmax-free seed1:
IR parse = 0/10
IR exact = 0/10
node F1 = 0.000
behavior equivalent = 0/10

Transformer seed1:
IR parse = 0/10
IR exact = 0/10
node F1 = 0.000
behavior equivalent = 0/10

By category: not computed separately (all 3 categories at 0% - see per-pair CSV)

Failure classification:
UNKNOWN_OPCODE(13) TRUNCATED(11) CMIR_PARSE_FAIL(6)

Attention diagnostics:
Softmax entropy=0.893 max_prob=0.708
Softmax-free entropy=2.452 max_prob=0.190
(directionally consistent with Step B/B-SF/B2, though this screening run's
softmax entropy is lower than prior 1.04 baselines - the model here is less
converged, see confound section)

Gate:
BLOCKED (screening stage - B3-IR-MINIMAL-PASS not reached; per instructions,
seed2/seed3 expansion is not triggered by a zero screening result)

Comparison with Step B2:
Direct Java behavior = 0/90 (full run) / 0/10 (seed1-only screening equivalent)
CMIR behavior = 0/30 (screening)
CMIR parse success = 0/30 (did not even reach B2's syntactic milestone)

Conclusion:
Case C (instructions section 55) - confounded by an unequalized step
budget relative to CMIR's longer target length; see below.

Recommended next action:
Do not conclude IR is inferior to direct Java yet. Re-screen with a
target-token-equalized budget before drawing that conclusion. Not
implemented in this trial - reported only.
```

---

## 1. Infrastructure gate — cleared, with two real bugs found and fixed

Before any model training, every one of the 100 Step B2 pairs' reference
CMIR had to pass parse → idempotent-canonicalize → deterministic Java
emit → `javac` → `java` → byte-exact match against the **real GnuCOBOL
oracle** (never the old Step B2 Java reference — instructions §19
forbids deriving CMIR from Java text, to avoid leaking information into
the "ground truth").

Reference CMIR was extracted by `11_tools/generate_reference_cmir.py`, a
deterministic restricted-COBOL parser that reads only `Input.cob`
(instructions §19's sanctioned second-choice method, used because the
100-pair dataset's generator did not persist separate semantic metadata
alongside the COBOL/Java text).

**First validation pass: 51/100.** Two genuine bugs were found and fixed,
not guessed around:

1. `cmir_parser.py::parse_expr` had an unreachable dead branch that
   unconditionally raised `CMIRParseError` the moment it saw a `(` token,
   before reaching the actual parenthesized-expression handling code two
   lines below it — removed.
2. The COBOL tokenizer in `generate_reference_cmir.py` could not
   distinguish array-subscript syntax (`WS-NUM(WS-I)`, no internal space,
   must stay one glued reference) from arithmetic grouping
   (`(WS-A + WS-B)`, has internal spaces, must split into separate `(`
   and `)` tokens) — fixed with an order-sensitive tokenizer regex that
   matches the glued subscript form first.

**Second pass: 95/100.** One more bug, found via the actual failing case:

3. The `DIVIDE <dividend> BY <divisor> GIVING <quotient>` extraction
   swapped dividend and divisor — it captured the token *before* `BY` as
   an operand and the token *after* `BY` as the CMIR "target" (dividend)
   slot, backwards from COBOL's actual semantics. Caught concretely:
   pair `c014` is `DIVIDE WS-A(17) BY WS-B(5) GIVING WS-C`, real COBOL
   answer `3`; the buggy extractor computed `5/17=0`. Fixed and verified
   against the real oracle value.

**Final pass: 100/100.** `10_reports/bootstrap_step_b3_infrastructure_validation.json`
records parse, idempotence, emit, `javac`, execute, and behavioral
equivalence — all 100/100 — before any model training began.

## 2. CMIR v0.1

Full spec: `13_cmir/CMIR_V0_1_SPEC.md`; grammar: `13_cmir/cmir_grammar.txt`.
Deterministic, line-oriented, every operand explicitly type-tagged
(`VAR`/`INT`/`DECIMAL`/`STRING`/`ARR`), every block explicitly closed
(`END_IF`/`END_EVALUATE`/`END_PERFORM`), no synonyms. `cmir_parser.py`,
`cmir_canonicalizer.py`, `cmir_validator.py`, `cmir_to_java.py` are all
ordinary deterministic Python — none of them call a model. `DISPLAY`
formatting rules (signed numeric fields print a leading `+`/`-` plus
zero-padded digits; unsigned print zero-padded digits with no sign;
strings print left-justified space-padded) were derived from **real
GnuCOBOL output** (`dataset_b2/train/c009/oracle_stdout.bin` = `"-0015\n"`
for a `PIC S9(4)` value of `-15`), not assumed.

## 3. Dataset and training configuration — unchanged from Step B2

Split is the exact `bootstrap_step_b2_split.json` (80/10/10), re-read,
never regenerated (`split_changed=NO`, confirmed by copying it verbatim
to `10_reports/bootstrap_step_b3_split.json`). Architecture, causality
fix, both attention normalization formulas, `renewal_k=16`, tokenizer
family, and greedy generation are all untouched. Training hyperparameters
were **read from `bootstrap_step_b2_train.py`'s own executed values**
(`max_steps=1000`, `lr=0.001`, `weight_decay=0.0`, `betas=(0.9,0.95)`,
`grad_clip=1.0`) rather than guessed from the script's raw `MAX_STEPS`
constant — instructions §31 required exact reuse, not the default.

`max_train_sequence_length=1660`, longer than Step B2's `1410` — CMIR's
deliberately verbose, unambiguous grammar produces longer target text
than the equivalent Java for the same program. This is a genuine
confound, disclosed in §6.

## 4. Screening scope

Per instructions §32/§41, only **seed 1** was run for each of the 3
models (SRSM Softmax, SRSM Softmax-free, Transformer control) —
`B3-SCREEN` — with seed2/seed3 expansion conditioned on a **nonzero**
screening result. Operational incidents (WSL2 instability, background
SIGTERM/OOM during evaluation) were the same two classes seen in Step B2
and mitigated the same way (checkpoint-before-eval, resumable per-pair
evaluation — both already built into the shared infrastructure and
reused unchanged here).

## 5. Results — every screened run

| Run | Train TF acc | Parse success | Exact match | Node F1 | Compile | Behavior-equiv |
|---|---:|---:|---:|---:|---:|---:|
| SRSM Softmax seed 1 | 85.41% | 0/10 | 0/10 | 0.000 | 0/10 | **0/10** |
| SRSM Softmax-free seed 1 | 88.73% | 0/10 | 0/10 | 0.000 | 0/10 | **0/10** |
| Transformer control seed 1 | 93.25% | 0/10 | 0/10 | 0.000 | 0/10 | **0/10** |

**Aggregate across all 30 screening attempts: Parse success 0/30, Exact
match 0/30, Compile 0/30, Behavioral equivalence 0/30, Claude repair
count 0.**

Failure categories across all 30 attempts: `UNKNOWN_OPCODE` (13, the
model emitted a token sequence that isn't a recognized CMIR keyword at
that position), `TRUNCATED` (11, generation never reached
`</CMIR>` within budget), `CMIR_PARSE_FAIL` (6, other parse errors —
missing operands, malformed conditions, etc.). Every generated CMIR
string and, where applicable, its emitted Java and `javac`/`java` output
are preserved under `05_srsm_output/bootstrap_step_b3*/` regardless of
outcome.

## 6. The confound — disclosed, not hidden

At the identical 1000-step budget reused from Step B2, **train
teacher-forced accuracy was lower here than in Step B2's equivalent
seed-1 direct-Java runs** (SRSM Softmax: 85.4% here vs. ~94% for B2's
seed1 direct-Java at the same step count). CMIR's longer, more verbose
target text (max 1660 vs. 1410 characters) means the same step budget
delivers less training signal per unit of target complexity. The
screening runs did not even reach B2's syntactic milestone — B2's direct
Java models produced *some* compiling output by seed 2/3 (6/90 total, 0
at seed 1 specifically); every CMIR screening run here produced **zero**
parseable output on hold-out. This is a real, reported result, but it is
**not** a fair like-for-like comparison of "Java vs CMIR as
representations" — it compares them at an unequalized step budget that
happens to favor the shorter target (Java).

## 7. Attention diagnostics

| | Entropy | Max probability |
|---|---:|---:|
| Softmax | 0.893 | 0.708 |
| Softmax-free | 2.452 | 0.190 |

Directionally consistent with every prior trial (Softmax-free
substantially flatter), though the Softmax value here (0.893) is lower
than the ~1.04 seen consistently in Step B/B-SF/B2 — plausibly reflecting
this run's lower overall convergence (§6) rather than a new effect of the
CMIR target representation itself; not enough data to separate the two
explanations at this screening scale.

## 8. Gate

```
B3-IR-MINIMAL-PASS: >=1 of 3 screened models with test holdout
  behavioral_equivalence >= 1 AND Claude repair = 0.
Result: FAIL - 0/10 for all 3 models.
Verdict: BLOCKED (screening stage).
```

Per instructions §41, seed2/seed3 expansion is conditioned on a nonzero
screening result. None was observed, so expansion was **not** performed.

## 9. Case classification

Per instructions §55, this is **Case C**: "IRでもほぼ学習しない — 単なる
出力形式の問題ではない" (not simply an output-format problem). At this
step budget, no screened model produced a single parseable CMIR program
on a held-out composition, let alone a behaviorally-correct one. However,
per §6's confound, this screening result is entangled with an
unequalized training budget and should not by itself be read as
disproving the IR hypothesis (instructions §45's framing: "if IR exact
match improved substantially... supports the hypothesis" — the inverse,
a screening failure under a confounded budget, does not symmetrically
*disprove* it).

## 10. What this trial does NOT claim

- That CMIR is inferior to direct Java generation in general — the
  screening budget was not adjusted for CMIR's longer target length.
- That the CMIR grammar, parser, canonicalizer, or emitter are flawed —
  all four passed 100/100 infrastructure validation against the real
  GnuCOBOL oracle before any model training.
- Anything about seed2/seed3 behavior for any model.

## 11. Recommended next action (reported only, not implemented)

Per instructions §55 Case C, the indicated move is to reconsider training
objective, model capacity, tokenization, or structural architecture —
**not** to assume the representation itself is the problem. A specific,
low-risk first follow-up: re-run `B3-SCREEN` with a step budget
equalized to CMIR's actual target-token volume (matching total target
tokens seen, already tracked via `target_tokens_seen` in every run's
result JSON, rather than raw step count) before drawing any conclusion
about IR vs. direct-Java as representations. This was **not** implemented
in this trial — per instructions §58, Step B3 stops here and awaits the
user's next instruction. `REGDCHK0.cob` and any architecture change
remain out of scope.

## 12. Original repository re-verification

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
  python3 build_step_b3_ir_dataset.py && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_train.py --model srsm --seed 1 --max_steps 1000 --normalization softmax && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_train.py --model srsm --seed 1 --max_steps 1000 --normalization shifted_l1 && \
  ./venv_bootstrap/bin/python bootstrap_step_b3_train.py --model transformer --seed 1 --max_steps 1000"
```
