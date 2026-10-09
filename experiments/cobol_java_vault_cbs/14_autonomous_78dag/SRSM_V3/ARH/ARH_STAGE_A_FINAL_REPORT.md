# ARH — Affective Regularity Hypothesis · Stage A Final Report

**Date:** 2026-10-09.

**Commits:**

| Stage | Commit |
|---|---|
| Preregistration | `f9d4590` |
| Corpus and audit | `5ad4316` |
| SF2 v1 freeze | `dd5e6bd` |

The 24 runs finished at 2026-10-09T08:25Z. Analysis: the frozen `arh_analyze.py` was run once (`ARH_STAGE_A_RESULT.json`).

## 1. Executive Summary

- **Frozen overall classification (before hostile review):** ARH_STAGE_A_MIXED.
  - The only PROMISING verdict is **E06 Q1-SF2**: SF2 > T_local, with SF2 ≈ T_global (Pattern A).
  - There is **no Q2 PROMISING verdict** for either S\* or SF2.
- **After hostile review:**

| Arm | Result |
|---|---|
| **S\* (frozen SRSM)** | **Not supported.** S\* beats no comparator on any task. It failed to learn every valid task and collapsed on E06 (all predictions NO). |
| **SF2 (new SoftmaxFree architecture)** | **One genuine sparse-access signal (E06).** At distances 150 and 400, SF2 reads far evidence content correctly; a word-swap probe shows 100% content-following, identical to T_global. It is an *access* result, not a reasoning advantage, and has no cost advantage in this implementation (SF2 40 ms vs T_global 15 ms per example). |
| **E04** | **Invalid.** Every arm solved it through a sequence-length shortcut (generator flaw). |
| **E01, E05, E09** | **Learnability-limited.** Under the frozen 5-epoch / 686-example budget, the local arms (S\*, SF2, T_local) did not learn E01, and no arm learned E05 (d ≥ 10) or E09. |

- **ARH reasoning claim:** not supported. Stage B candidates: **none for reasoning**. One optional **access-only** candidate (SF2 on E06) is listed in §22.

## 2. Hypothesis

SRSM's regularity, state and renewal inductive bias may help dynamic affective-state inference under long-range history, contradiction, sparse salient events and uncertainty. This is not a claim about feelings, consciousness or human-likeness.

## 3. Historical Separation

The following stand unchanged:
- H-DOM22 R2 (nS 0, nT 2, nE 0, nI 14, nB 6);
- Survival Gate (T07X INCONCLUSIVE, T06X INCONCLUSIVE, T10X BLOCKED);
- SRSM-NICHE Stage A (no valid signal).

ARH does not reinterpret any of them.

## 4. State Model

- **Dimensions:** five ordinal dimensions (TRUST, ANGER, FEAR, SADNESS, GRATITUDE), each 0–3, initial state (2, 0, 0, 0, 0).
- **Transitions:** frozen deterministic event effects. Surface utterances are non-causal.
- **Query:** one dimension against a threshold, answered YES / NO / INSUFFICIENT_EVIDENCE.

See the preregistration §State model.

## 5. Dataset Generator

- **Tasks:** E01, E02, E04, E05, E06, E09, with 686 train / 600 test each (E04: 228 / 200 sets).
- **Split:** by identity pool (train IDs A–M, test N–Z).
- **Train order:** shuffled.
- **Blocked levels:** distances 2500 / 5000 and 100 / 1000 distractors exceed MAX_LEN 1500.

## 6. Leakage Audit

- **Official corpus:** READY. No cross-split duplicates, no format shortcut, no last-60 lexical shortcut on far levels, symbolic oracle 100%, no demographic tokens.
- **Missed by the audit, found by hostile review (§20):** E04's within-set length difference. The history words BETRAYAL (8 characters) and HELP / WALK (4) were not length-matched. The audit's linear length-feature check cannot see a within-set difference combined with absolute position.

## 7. Receptive-Field Controls

| Arm | Horizon |
|---|---|
| T_local | about 60 positions |
| S\* | local about 55, plus content-independent renewal events (N00) |
| T_global | full |
| SF2 | local 16 plus learned top-16 salient far keys |

The label-blind reachability probe recorded strata for S\* and SF2 on E01, E04 and E09.

## 8. E01 Results (long-range cause; accuracy, n = 120 per level)

| Distance | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 20 (42–47) | 0.49 | 0.53 | 0.53 | **1.00** |
| 60 | 0.55 | 0.55 | 0.55 | **1.00** |
| 150 | 0.46 | 0.46 | 0.46 | **1.00** |
| 400 | 0.43 | 0.43 | 0.43 | **1.00** |
| 1000 | 0.47 | 0.48 | 0.48 | **1.00** |

**Labels:**

| Comparison | Label |
|---|---|
| Q1 | NO_DIFFERENCE |
| Q2 | REVERSE (−0.52) |
| Q1-SF2 | NO_DIFFERENCE |
| Q2-SF2 | REVERSE |

**Diagnosis:**
- The local arms failed even at the near level, where the evidence is visible. Their training loss barely moved (≈ 0.97 → 0.90), while T_global's fell to 0.01.
- An identity-pool probe on fresh items drawn from the *train* ID pool gave the same failure (local arms 0.49; T_global 1.00). Pool shift is therefore **not** the cause.
- **This is a learnability failure under the budget.**
- **SF2 caveat:** SF2 v0 reached 0.85–1.00 on E01 during development. v1 (initialization fix) was not rechecked on E01 before freezing.

## 9. E02 Results (surface vs latent; distance ≈ 42, visible to all arms)

| Incongruent utterances | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 0 | 0.57 | 0.51 | **1.00** | 0.59 |
| 1 | 0.44 | 0.49 | **1.00** | 0.58 |
| 2 | 0.49 | 0.48 | **1.00** | 0.68 |

**Labels:** Q1 REVERSE, Q2 REVERSE, Q1-SF2 REVERSE, Q2-SF2 NEUTRAL.

T_local learned the task; S\* and SF2 did not. This matches the declared SF2 E02 development limitation (all-on 0.77 on the development slice).

## 10. E03 Results

Not run (deferred to a later wave).

## 11. E04 Results (history dependence)

All arms scored 1.00 set-level consistency. **INVALID: sequence-length shortcut.**
- T_local scores 1.00 although the final 60 characters of each set are byte-identical and the history event lies 176 or more positions back. That is impossible by content.
- **Probe:** replacing BETRAYAL with the 8-character neutral SHOPPING yields YES in 20/20 for every arm; replacing HELP with the 4-character BETR yields NO.
- **Conclusion:** the arms answer from length (absolute position), not from history. Affective Consistency is therefore **not measured** in Stage A.

## 12. E05 Results (distractors)

- At d = 0, T_local and T_global score about 1.0; SF2 0.65–0.81; S\* about 0.5.
- At d ≥ 10, **all arms score 0.35–0.59** (not learned) for both RANDOM and HARD distractors.
- **Labels:** REVERSE for all four comparisons, driven by the d = 0 level.

## 13. E06 Results (insufficient evidence; 3-way accuracy)

| Distance | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 20 | 0.34 | **1.00** | 1.00 | 1.00 |
| 150 | 0.34 | **1.00** | 0.33 | 1.00 |
| 400 | 0.34 | **1.00** | 0.33 | 1.00 |

**Labels:**

| Comparison | Label |
|---|---|
| Q1 | NEUTRAL |
| Q2 | REVERSE |
| **Q1-SF2** | **PROMISING (+0.447 [0.408, 0.487])** |
| Q2-SF2 | NO_DIFFERENCE |

**Pattern:** A for SF2, D for S\*.

**Abstention:**

| Arm | False certainty | Abstention recall | Abstention precision | Note |
|---|---|---|---|---|
| SF2 | 0.00 | 1.00 | 1.00 | |
| T_global | 0.00 | 1.00 | 1.00 | |
| T_local | 0.00 | 1.00 | 0.42 | over-abstains on far items it cannot see |
| S\* | **1.00** | 0.00 | — | constant NO |

**Content probe (hostile review):** on far items, swapping the decisive word for another condition's length-matched word makes SF2 follow the new content in **100%** of cases, as does T_global. S\* and T_local follow it in 33% (chance).

## 14. E07–E10 Results

Not run (E07, E08, E10 deferred; E09 below).

**E09 (sparse salient):**
- All arms are at about 0.44–0.57 at every length → **UNINFORMATIVE** (not learned).
- SF2 predicted YES for every item.

## 15. Distance Scaling

- **E01:** T_global is flat at 1.00, and the others are flat at chance, because the local arms did not learn the task.
- **E06:** SF2 and T_global are flat at 1.00. T_local drops from 1.00 to 0.33 beyond its horizon, and S\* is flat at chance.
- **Plots:** `PLOTS/E01_accuracy_vs_distance.svg`, `PLOTS/E06_accuracy_vs_distance.svg`.

## 16. Distractor Scaling

**E05:** every arm drops from the d = 0 level to chance by d = 10, so no differential scaling is observable. Plots: `PLOTS/E05_*`.

## 17. Renewal-Event Dependence

In the S\* strata, S\* is at chance in both the reachable stratum (E01 0.47, E09 0.54) and the unreachable stratum. No renewal-mediated advantage exists. Plots: `PLOTS/E01_renewal_on_off.svg`, `PLOTS/E09_renewal_on_off.svg`.

## 18. Mechanism Ablations

Not run in Stage A (Track M is queued as W2-H71/72).

SF2 development diagnostics (train data only) showed that, alone:
- F, the peak cap and G each learn E02;
- C and E needed initialization fixes.

## 19. Cost (median latency per example, ms; CPU fp32, 1 thread)

| Task | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| E06 | 133.9 | 40.3 | 14.6 | 14.8 |
| E01 | 151.1 | 35.2 | 16.4 | 15.1 |
| E09 | 2716.0 | 678.4 | 113.6 | 116.1 |

- **SF2 is 3.5–7× cheaper than S\*** (the streaming regularity replaces the prefix FFT), but **2–6× slower than T_global**.
- In this implementation T_global costs the same as T_local, because both compute dense masked T×T scores. The capability / cost frontier is therefore dominated by T_global on every task.

## 20. Hostile Review

| Candidate | Confound test | Outcome |
|---|---|---|
| E06 Q1-SF2 PROMISING | receptive field (vs T_global) | SF2 = T_global → **access only**, Pattern A |
| | renewal coincidence / event-placement luck | content-swap probe: 100% content-following → **genuine learned far access** (mechanism C) |
| | length / position shortcut | E06 words are length-matched across conditions; the probe changes content, not length → excluded |
| | cost | SF2 slower than T_global here → **no practical access niche** |
| E04 (all 1.00) | length shortcut | **confirmed** → invalid |
| E01 local failures | identity-pool shift | rejected by a train-pool probe → learnability under budget |
| S\* anything | — | no advantage anywhere; collapsed on E06 |

**Training-budget asymmetry is the dominant confound** in Stage A. The frozen protocol is identical for every arm, but some arms (T_global, T_local) learn some tasks within 5 epochs while others do not. Many differences therefore measure *learning speed within a fixed budget*, not capability at convergence.

## 21. Stage-A Classification

**Per task:**
- E01: CONTRADICTED for S\* and SF2 (REVERSE vs T_global; learnability-limited).
- E02: CONTRADICTED (REVERSE).
- E04: BLOCKED (invalid; length shortcut).
- E05: CONTRADICTED (REVERSE; learnability-limited).
- E06: S\* CONTRADICTED; **SF2 PROMISING (access only, Pattern A)**.
- E09: BLOCKED (UNINFORMATIVE).

**Overall:** **ARH_STAGE_A_MIXED**. Only an access-type (Q1) signal exists, for SF2 rather than S\*. ARH as a *reasoning* hypothesis is **not supported**.

## 22. Candidates for Stage B

- **Reasoning (Q2):** none.
- **Optional, access-only, low priority:** SF2 E06 sparse far access. It would need fresh data, 3 seeds and a **parameter-matched T_global** control. Even if confirmed, it is not a reasoning or cost advantage in the current implementation.

**Recommended before any Stage B:**
1. A learnability-calibrated protocol, frozen before results: per-arm training to convergence with early stopping on a validation split, with an identical budget cap.
2. A fixed E04 with length-matched history words, plus an audit check for within-set length differences.

## 23. What Has Not Been Proved

- No SRSM (S\*) advantage on any affective task.
- No SF2 reasoning advantage over full attention.
- No cost advantage.
- No human-likeness, emotional understanding or consciousness.
- No result at distances ≥ 2500 or with ≥ 100 distractors.
- Affective Consistency (E04) was not measured because E04 is invalid.
- One seed only: nothing here is confirmatory.

## 24. Reproduction Instructions

From `SRSM_V3/ARH` (WSL venv for training and evaluation; never export `GIT_DIR` or `GIT_WORK_TREE`):

```text
python arh_generator.py DATA                       # corpus (deterministic)
python arh_audit.py DATA ARH_GENERATOR_AUDIT.json  # must be READY
python arh_run.py train|eval <TASK> <ARM> DATA RESULTS     # TASK in E01 E02 E04 E05 E06 E09; ARM in S_STAR SF2 T_LOCAL T_GLOBAL
python arh_analyze.py RESULTS ARH_STAGE_A_RESULT.json
python arh_plots.py
```

Hostile-review probes (post-result diagnostics): `e04_length_probe.py`, `e06_content_probe.py`, `e01_idpool_probe.py`.

## 25. Artifact Hashes (sha256)

| Artifact | sha256 |
|---|---|
| ARH_STAGE_A_PREREGISTRATION.md (as at analysis) | `5ec40f0a55082c7e9e8353fa1abf806dde63f3f82352b88e6070d1ae246f1af7` |
| arh_generator.py | `2d6dd7ad6605630c9eae95882727e37b01348a8b6e7138f55e224523e7a60d88` |
| arh_audit.py | `8f289f8458b7129b360190342fc0b0979fe6f5bbe8d23f70b5828bcfdbe3e5db` |
| arh_analyze.py | `db39bf6fbf71f766f64b7039c9a3b943c219066f60ccbd79bc39df44e5027240` |
| arh_run.py | `f85667d2890a87d9ecb372eebae22bbac1450f440f6f5516dd814207458fd50d` |
| SF2/srsm_sf2_attention.py (v1) | `d4a44e12ee76fc8940f6d811c013acbfc5b63cbceb7154cf985fffccc76fe76a` |
| NICHE/niche_run.py (training protocol, lr 1e-4) | `59e4eedda941c6019e0041c61411b5e479384a0207e70a6a0a133204ea1d5720` |
| DATA/ARH_DATA_MANIFEST.json | `d4e4e9c40a11bef2498a9a506b6d440dd64beed7e0a0064c94e04bb3f69a715e` |
| ARH_GENERATOR_AUDIT.json | `4ec7460fb76533db254c8e7f4917434a518e38ed6ba7ffbe1bad2bf5861aa2c2` |
| ARH_STAGE_A_RESULT.json | `86ab02996264e3dff4ade40a123facd199404ed185a8f72be65ebfd47f4cd834` |
