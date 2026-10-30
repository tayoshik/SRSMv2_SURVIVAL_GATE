# A3 / A3b — READOUT checkpoint-only analysis: report

**Inputs.**
- Plan `READOUT_ANALYSIS_PLAN.md`: A3 frozen at `5549067`; the A3b addendum frozen at `6b5156b` *after* the A3 outputs were seen and before A3b ran.
- Outputs `A3_READOUT_ANALYSIS.json` and `A3B_READOUT_ANALYSIS.json`.
- READOUT seeds 1–6 frozen checkpoints; the MT-SUBJ TEST set regenerated. No retraining.
- **Sanity gate PASS:** the INTACT re-implementation reproduces `model(ids)` exactly (max diff 0.0 for all seeds).

**Frozen results that are NOT changed:**
- MT-SUBJ run 2b verdict (`82b584d`: H28 PASS, H27 / H38 FALSIFIED);
- the stability-audit outcome (`9b1df2a`: STABILITY_MECHANISM_CANDIDATE, exploratory).

What changes is their **interpretation**.

## 1. Main finding — MT-SUBJ contains a verb-count SHORTCUT, and READOUT uses it

**The generator alone (no model), far TEST items:**

| Rule | far AUC | far acc |
|---|---|---|
| COUNT: score_c = number of rows with verb c, over all 30 rows | **0.682** | **0.488** |
| COUNT_EXCL: the same, without the relevant row (generator check) | 0.522 | 0.352 |
| far majority | — | 0.371 |

**Why the shortcut exists.**
- Distractor verbs are uniform over `sckrpnw`, and the label verb is always one of `s c k`. So the label class has one extra expected occurrence.
- Counting verbs beats **every** trained MT-SUBJ arm on far items:

  | Arm | far acc | far AUC |
  |---|---|---|
  | COUNT rule (no model) | 0.488 | 0.682 |
  | READOUT | 0.418 | 0.609 |
  | TG | 0.379 | — |
  | SF2 | 0.356 | 0.513 |

- The card's statement "distractor verbs uniform (uninformative)" (`mt_subj.py` docstring, `GEN3_HYPOTHESES.md` MT-SUBJ section) was wrong. Each verb is uninformative alone, but the **multiset** is informative.
- The shortcut is independent of distance, so it is not a far-retrieval signal at all.

**READOUT uses it** (A3b frozen reading: COUNT_SHORTCUT_USED **supported**):
- **No query dependence.** Replacing the query by another item's (QSHUF) or by the batch-mean query (QCONST) changes far AUC by only −0.004 / −0.004 (5 / 6 seeds negative, below the −0.02 EFFECT bar). QUERY_DEPENDENT = **false**.
- **Verb-class weighting.** Per distractor verb position, the readout mass on `s / c / k` verbs is **62×** (42–80× by seed) the mass on `r / p / n / w` verbs.
- **Scores track counts.** The Spearman correlation between READOUT class scores and the verb counts on far items is 0.53–0.61 by seed.
- **Consistent with the A3 masks:** masking the relevant row's verb removes the gain (mean Δ far AUC −0.096, 6 / 6), because it deletes the one extra count. Masking a random distractor verb does nothing (+0.003), because removing one of 29 roughly balanced counts barely moves the argmax. Masking the target-ID or the query positions does nothing (≈ 0).

## 2. A3 frozen reading rules (as computed) and how to read them now

| Rule | Outcome | Reading after A3b |
|---|---|---|
| Q1 the readout is used for far items (OFF: −0.116, 6 / 6) | true | true: the read path carries the count signal |
| Q2 "query conditioning needed" (UNIFORM: −0.081, 6 / 6) | true | **mislabelled in the plan.** UNIFORM tests content (verb-class) weighting, not query dependence. QSHUF / QCONST show **no** query dependence. |
| Q3 relevant-row retrieval (MASK_ROW −0.096 vs MASK_DROW +0.004) | true | the relevant row matters because it holds the extra label verb, not because the query selects it |
| Q4 verb position read (MASK_VERB −0.096 vs MASK_DVERB +0.003) | true | same: the verb count |
| Q5 target-ID positions read (MASK_ID +0.000) | false | no ID matching |
| Q6 query self-read (MASK_QUERY +0.000) | false | — |

**Attention mass, far items** (mean over seeds; uniform per position 0.0055, per row 0.0328):
- relevant verb 0.070;
- relevant target ID 0.002;
- relevant actor 0.002;
- query positions 0.005;
- mean distractor row 0.032;
- max distractor row 0.249.

The earlier "3.9× uniform on the relevant row" is almost entirely the verb position.

## 3. What can now be said

**From the code and the generator (certain):**
- MT-SUBJ labels can be predicted above chance from the verb multiset alone, without the subject.
- READOUT's softmax read weights `s / c / k` verb positions.
- Its output does not depend on which item's query is used.

**From the experiments (exploratory, MT-SUBJ only):**
- READOUT's far gain over SF2 (AUC +0.096, 6 / 6 seeds) is explained by the count shortcut.
- There is **no** evidence that READOUT performs query-conditioned remote retrieval.
- Its low seed variance is the stability of a shortcut learner.

**Consequences for hypotheses:**
- READOUT no longer gives exploratory support for W17 ("SF2 lacks query-conditioned remote retrieval"). W17 stays OPEN, supported only by the code-level argument.
- H52 must not be evaluated on any generator with this shortcut: a pooled state read can count verbs just as well.

**Still UNKNOWN:**
- whether full-context softmax would help on a shortcut-free generator;
- the parameter-count confound;
- long-T behaviour.

## 4. H54 (frozen card)

- The near accuracy gap, clean − near-miss, is **0.012** (mean over the 16 query-last arm × seed rows; ≤ 0.05).
- **H54 FALSIFIED.** The near plateau is not explained by near-miss ID binding.
- A plausible competing account, not tested: near items are also limited by the count rule's ceiling.

## 5. Failure classification and required actions

**Classification.** MT-SUBJ generator: **SHORTCUT** (generator-validity defect). It was introduced by me in `ae13763`. It is a design error, not data tampering.

**Effects on the frozen run 2b verdicts** (unchanged, read with a caveat):
- H28 PASS was obtained through a shortcut. Its SHORTCUT classification is recorded here.
- H27 / H38 FALSIFIED and H46 TASK_UNINFORMATIVE stay as recorded. The task could reward counting rather than retrieval, so "TASK_UNINFORMATIVE / SHORTCUT" applies to every arm.

**Required before LD-MT, H45 or H52 run:**
- the MT generator must make the verb multiset uninformative. For example: every item contains each label verb `s / c / k` equally often, counting the relevant row, with the remaining rows drawn from `r p n w`.
- The A3b COUNT rule must be ≈ chance (far AUC < 0.52) in a generator audit.

This is a change to the development generator, and it is reported to the owner before implementation.
