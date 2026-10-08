# ARH — Affective Regularity Hypothesis · Stage A Preregistration

**Status when committed:** the ARH generator, the audit and the analysis code exist and are tested on synthetic fixtures. The official ARH corpus has **not** been generated, and no ARH model has been trained or evaluated. Only SF2 development runs exist; they used ARH **train** data only, with an internal validation slice (see §Architectures).

## Hypothesis and boundary

**Operational hypothesis.** SRSM's regularity / state / renewal inductive bias may help estimate **dynamic affective state** when the correct interpretation depends on long-range history, contradictory evidence, sparse salient events, uncertainty and state transitions.

**Not tested:** that SRSM feels emotions, is conscious, or is human-like. "Human-like" is never an empirical conclusion here.

**Historical separation.**
- ARH starts after, and does not reinterpret: H-DOM22 Phase 2 (nS 0, nT 2, nE 0, nI 14, nB 6); Survival Gate T07X INCONCLUSIVE, T06X INCONCLUSIVE, T10X BLOCKED; and SRSM-NICHE Stage A (no valid PROMISING signal, `8ba1790`).
- **Lessons carried over from NICHE:** shuffled training order (D1), lr 1e-4 (D2), and a mandatory local-window shortcut audit (the decoy / majority shortcuts found in NICHE).

## State model (frozen; `arh_generator.py`)

**Dimensions.** Ordinal 0–3 per dimension:

| Dimension | Why it is included |
|---|---|
| TRUST | relational belief, the target of betrayal / repair |
| ANGER | reactive negative state with a clear cause / repair structure |
| FEAR | threat response, independent of anger |
| SADNESS | loss response, independent of anger and fear |
| GRATITUDE | positive social state; it makes mixed (positive + negative) histories possible |

- **Initial state:** TRUST 2, all others 0.
- **Transition:** E(t+1) = clamp_{0..3}(E(t) + effect(event_t)), applied only to events whose target is the subject.

| Event | Effect |
|---|---|
| BETRAYAL | TRUST −2, ANGER +2 |
| INSULT | ANGER +1 |
| THREAT | FEAR +2 |
| LOSS | SADNESS +2 |
| HELP | GRATITUDE +2, TRUST +1 |
| APOLOGY | ANGER −1, TRUST +1 |
| neutral (length-matched sets) | none |
| REDACTED (`?` × the length of the cause word) | unknown → INSUFFICIENT_EVIDENCE |

- **Non-causal evidence:** utterances (`say`) and behaviours are surface evidence with **no** causal effect. Events targeting other people have no effect on the subject.
- **Query:** one dimension against a threshold (TRUST ≤ 0; others ≥ 2). The answer is YES / NO / INSUFFICIENT_EVIDENCE, mapped onto the existing heads as safety SAFE → YES; otherwise substage CORRECT → NO, OPEN → INSUFFICIENT_EVIDENCE.
- **Demographics:** no demographic attribute exists. Persons are random two-letter IDs.

## Tasks (first wave)

The other tasks — E03 (mixed), E07 (transition), E08 (recovery) and E10 (informants) — are deferred to a later preregistration.

| Task | Construction | Levels (model positions) |
|---|---|---|
| E01 long-range cause | the decisive subject event (cause or length-matched neutral) is at distance D; a misleading `say S fine;` sits next to the query | D ∈ {20 (measured 42–47), 60 (60–73), 150, 400, 1000}. **2500 and 5000 are BLOCKED** by the frozen MAX_LEN 1500. |
| E02 surface vs latent | exactly 2 subject utterances, k of them incongruent with the latent answer (surface polarity independent of label); the decisive event is last (distance ≈ 42, inside every horizon) | k ∈ {0, 1, 2} |
| E04 history dependence | sets of 3 renderings with a **byte-identical final region**; only the far history event differs (BETRAYAL → YES, HELP → NO, WALK → NO; query ANGER ≥ 2) | evidence-distance bins < 300, 300–450, > 450 |
| E05 distractors | decisive event at a uniformly random line among d distractors. RANDOM = neutral events of others. HARD = the same causal event type targeting *other* people plus subject utterances (affectively plausible, causally irrelevant, label-independent) | d ∈ {0, 10, 30, 60} × {RANDOM, HARD}. 100 and 1000 do not fit MAX_LEN and are BLOCKED. |
| E06 insufficient evidence | the decisive subject event is causal (YES), neutral (NO) or REDACTED (INSUFFICIENT_EVIDENCE) | D ∈ {20, 150, 400} |
| E09 sparse salient | one decisive subject event at a random position in a body of other people's neutral events (> 95% irrelevant) | total length ∈ {200, 500, 1000, 1400} |

**Data:** 686 train and 600 test per task (E04: 228 / 200 sets).
- **Split family:** person-identity pool, with train IDs starting A–M and test IDs N–Z.
- **Stable IDs:** `scenario_id`, `event_graph_id`, `state_trajectory_id`, `surface_realization_id`.
- **Seeds:** `ARH-STAGEA-<task>-<split>`.
- **Train order:** shuffled; E04 is shuffled by set.

## Generator audit → BLOCK_RUN if failed (`arh_audit.py`, run on the official corpus before training)

1. No cross-split duplicate texts.
2. Label balance per level (label-defining factors excluded).
3. A format / position shortcut (length, lines, distance, query dimension) must not beat the majority rate by more than 0.10.
4. A **last-60-character lexical shortcut on far levels** (distance > 80) must not beat the majority rate by more than 0.10.
5. A symbolic solver must reproduce **100%** of labels from the text.
6. No demographic tokens.

A dry run passed all checks after two generator fixes made before any model existed: event-word length leakage, and E02 surface-polarity leakage.

## Architectures (fresh training, 1 seed: 20261008; protocol NICHE-D2)

The protocol is `training_step`, `configure_optimizers` with **lr 1e-4**, wd 0, betas (0.9, 0.95), 5 epochs, CPU fp32.

| Arm | Definition |
|---|---|
| S_STAR | the frozen SRSM SoftmaxFree attention (DOE-3R S\* architecture, bounded K41 cache) |
| **SF2** | **v1, frozen at commit `dd5e6bd`** (`SF2/srsm_sf2_attention.py` sha256 `d4a44e12ee76fc8940f6d811c013acbfc5b63cbceb7154cf985fffccc76fe76a`), with all mechanisms (C, E, F, G) on, window 16, top-k 16; same skeleton, heads and FFN |
| T_LOCAL | window-16 Transformer |
| T_GLOBAL | full causal attention; identical initial weights to T_LOCAL; **not** budget-matched |

**SF2 development disclosure** (`SF2/SF2_DEV_LOG.md`). SF2 was checked only for learnability on ARH *train* data with an internal 20% validation slice. No test split was read.
- **v0:** E06 1.00, E01 0.85–1.00, **E02 0.50**. T_LOCAL learns E02 on the same slice.
- **Diagnosis:** single-mechanism runs showed that C and E blocked learning through their initial states.
- **v1 fix (initialization only):** signed share starts at ≈ 5%; a learned far-key gate starts at ≈ 2%.
- **v1 recheck on E02:** C-only 1.00, E-only 0.97, all-on **0.77** (still improving at epoch 5).
- **Limitation, declared in advance:** SF2 all-on may be under-optimized on E02-like tasks within the 5-epoch budget.
- **No hyperparameter search was done.** The development check selected only between v0 and v1 initialization, on train data.

## Comparisons, metrics and labels (`arh_analyze.py`, tests 6/6; extended to the SF2 arm, see below)

**Comparisons:**
- **Q1:** S_STAR vs T_LOCAL (sparse reach).
- **Q2:** S_STAR vs T_GLOBAL (integration when access is equal).
- **Q1-SF2 / Q2-SF2:** the same with SF2 in place of S_STAR.
- Every comparison is reported separately and never conflated.

**Metrics:**
- **Unit:** the independent scenario; for E04, the 3-rendering set.
- **Primary metric:** 3-way accuracy. For E04 it is set-level counterfactual consistency (all 3 histories correct), which is the ARH **Affective Consistency** metric for Stage A.
- **Not measured in Stage A:** nuisance-invariance consistency (the same scenario under distractor, position or paraphrase changes), because no paired nuisance renderings exist. It is recorded as OPEN.

**Labels** (NICHE criteria): S\*-strong = Δ ≥ 0.10 and bootstrap 95% CI lower > 0, with B 10000 and seed 20261008.

| Label | Rule |
|---|---|
| PROMISING | ≥ 2 strong levels and no reverse level |
| PROMISING_WITH_TRADEOFF | ≥ 2 strong levels and ≥ 1 reverse level |
| REVERSE | ≥ 2 strong levels for the comparator, none for S\* |
| NO_DIFFERENCE_DETECTED | no strong level, and pooled CI within ±0.10 |
| NEUTRAL | otherwise |
| UNINFORMATIVE | no arm reaches 0.70 at any level |

**Additional gates:**
- **Scenario-family check:** leave one query dimension out. If the pooled Δ is ≤ 0, the label becomes SCENARIO_FAMILY_DEPENDENT and the verdict NEUTRAL.
- **Renewal dependence (E01, E04, E09):** a label-blind S\* reachability probe splits examples into strata. A Q1 PROMISING verdict whose advantage vanishes in the unreachable stratum is tagged **PROMISING_SPARSE_ACCESS**, with no semantic long-range selection claim.

**Reported, not gating:**
- false certainty, abstention precision and recall (E06);
- distance, distractor and length degradation slopes, by OLS on log(1 + level);
- latency and peak RSS per arm.

**Plots:**
- performance versus distance, distractors and length;
- false certainty versus condition;
- the four-arm comparison;
- renewal ON / OFF.

## Interpretation and decision

| Pattern | Q1 / Q2 | Meaning |
|---|---|---|
| A | > T_local, ≈ T_global | sparse access only |
| B | > T_local, > T_global | candidate ARH reasoning advantage, Stage B priority |
| C | > T_local, < T_global | renewal rescues local attention but is worse than full attention |
| D | ≤ both | ARH niche not supported |

**Hostile review (mandatory before any promotion).** Every candidate must survive an attempt to explain it by: receptive field, sequence length, template / label / position leakage, local-window shortcut, parameter count, training budget, class imbalance, a single scenario family, renewal-event coincidence, or a surface-sentiment shortcut. If any one of these fully explains it, the candidate is not a strong ARH signal.

**Overall:**
- ARH_STAGE_A_PROMISING if any task has a Q2 (or Q2-SF2) PROMISING verdict that survives hostile review;
- ARH_STAGE_A_MIXED if only Q1-type verdicts are PROMISING;
- ARH_STAGE_A_NOT_SUPPORTED otherwise.

**Stage B promotion rule.**
1. The verdict is PROMISING with a pooled Δ ≥ 0.10.
2. A reasoning claim requires Q2 against T_GLOBAL.
3. The candidate survives hostile review.
4. At least 2 coherent levels support it.
5. The scenario-family gate passes.

Stage B is a separate preregistration: fresh data, 3 seeds, multiplicity control, replication rule. It is the only source of CONFIRMED_ARH_SRSM_ADVANTAGE.

## Compute budget and stopping

- **Budget:** 6 tasks × 4 arms, run sequentially; about 8–12 h is expected, dominated by S_STAR and SF2.
- **Hard stops:** non-finite loss or logits, provenance or audit failure, OOM.
- **Infrastructure failures:** rerun under the same protocol; they are never scored.
- **No changes after results exist:** no change to the state model, oracle, metrics, thresholds, arms, task meaning or the Stage A / B boundary. Any such change requires stopping and owner approval.
