# ARH — Affective Regularity Hypothesis · Stage A v2 Final Report

**Preregistration:** `ARH_STAGE_A_V2_PREREGISTRATION.md` (`3e2e14c`). **Corpus + audit:** `fd4b2c2`. **Raw results:** `0e0663f`. **Frozen analysis:** `037edd5`.

**Final classification after hostile review: ARH_STAGE_A_MIXED — no Stage B candidate.**

v1 (`b231c29`) is preserved unchanged. Stage A labels are exploratory; none of them is a win.

---

## 1. Executive Summary

- **No reasoning advantage.** No task shows a Q2 or Q2-SF2 PROMISING result: neither S\* nor SF2 beats full-attention T_global on any task.
- **SF2 has a genuine learned long-range *access* ability** (pattern A: > T_local, ≈ T_global):
  - **E06** insufficient evidence: SF2 1.00, T_global 1.00, T_local 0.32–0.39 at the far levels; content-following 0.99.
  - **E04** history dependence, now length-matched: SF2 and T_global 1.00 set-level consistency, S\* and T_local 0.00; content-following 1.00.
  - **E05** distractors: PROMISING **only at 0 distractors**. From 10 distractors on, every arm, T_global included, is near chance.
- **SF2 fails to learn three of six tasks under the v2 budget:** E01, E02 and E09 have their best epoch at 0, with test accuracy equal to T_local's. This is a failure to learn under this budget, not a demonstrated incapability (§18).
- **S\* is pattern D on every task.** It answers like T_local or worse; on E06 it always answers YES (false certainty 1.00).
- **Cost:** SF2 runs 2.3–5.4× slower than T_global and S\* 9–22× slower (sequential, 1 thread).
- **Changes from v1:**
  - The E04 length shortcut is removed: every arm's E04 behaviour now follows the history word, not the length.
  - Convergence control replaced the fixed 5-epoch budget.

## 2. Hypothesis

This is unchanged from v1. SRSM's regularity, state and renewal bias might help estimate dynamic affective state when the interpretation depends on long-range history, contradictory evidence, sparse salient events, uncertainty or transitions. Feelings, consciousness and "human-likeness" are **not** tested.

## 3. Historical Separation

v2 starts after, and does not reinterpret:
- H-DOM22 R2 (nS 0 / nT 2 / nE 0 / nI 14 / nB 6);
- T07X / T06X INCONCLUSIVE, T10X BLOCKED;
- NICHE Stage A (no valid signal);
- ARH v1 (MIXED, `b231c29`).

The v1 files in `SRSM_V3/ARH/` are unchanged.

## 4. State Model

Unchanged from v1: 5 dimensions, ordinal 0–3, the frozen transition table, the YES / NO / INSUFFICIENT_EVIDENCE mapping to the existing heads, and no demographic attributes.

## 5. Dataset Generator

`arh_generator_v2.py` is v1 with exactly three changes:
1. the E04 history words are BETRAYAL / SHOPPING / COMMUTED, all 8 characters;
2. seeds are `ARH-STAGEA-V2-*` (fresh data);
3. the manifest is ARH_STAGEA_V2_DATA.

Splits: 686 train and 600 test per task (E04: 228 / 200 sets). Identity-pool split: train A–M, test N–Z.

## 6. Leakage Audit

`ARH_V2_GENERATOR_AUDIT.json`: **OVERALL READY.** Two checks are new in v2:

| Check | Rule | Result |
|---|---|---|
| 7: exact-length lookup classifier | must not beat the majority rate by > 0.10 | at or near majority on every task (E04 0.67 vs majority 0.67) |
| 8: E04 within-set length difference | must be 0 | 0 sets |

Applied to the v1 data, check 8 flags 428 of 428 sets, so it would have blocked v1.

## 7. Receptive-Field Controls

- T_local: window 16.
- T_global: window MAX_LEN + 1, with identical initial weights.
- SF2: local 16 + learned top-16 far keys.
- S\*: self + the last 16 laminar events (no local window).

Every v2 task is ≤ 1500 positions, so every arm can see every token in principle except through its own access rule.

## 8. E01 Results (long-range cause; accuracy; n = 120 per level)

| D | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 20 | 0.525 | 0.525 | 0.525 | 0.975 |
| 60 | 0.500 | 0.500 | 0.500 | 0.992 |
| 150 | 0.608 | 0.608 | 0.608 | 1.000 |
| 400 | 0.525 | 0.558 | 0.558 | 0.992 |
| 1000 | 0.475 | 0.533 | 0.533 | 1.000 |

- Labels: Q1 NO_DIFFERENCE_DETECTED, Q2 REVERSE, Q1-SF2 NO_DIFFERENCE_DETECTED, Q2-SF2 REVERSE.
- **SF2 and S\* did not learn E01 under the v2 budget** (best epoch 0 for SF2; §18).
- **T_local fails even at D = 20.** The misleading "say … fine" line next to the query dominates its window.

## 9. E02 Results (surface vs latent; decisive event ≈ 42 positions from the query, visible to all arms)

| k incongruent | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 0 | 0.52 | 0.515 | 0.98 | 0.68 |
| 1 | 0.485 | 0.49 | 0.99 | 0.69 |
| 2 | 0.43 | 0.425 | 1.00 | 0.65 |

- All four comparisons are **REVERSE**.
- Local attention is the best inductive bias here.
- SF2 (best epoch 0) shows the all-mechanisms-on E02 under-optimisation declared in advance in v1 (SF2_DEV_LOG: all-on 0.77).

## 10. E03 Results

Deferred to a later preregistration, as in v1.

## 11. E04 Results (history dependence; set-level counterfactual consistency; 200 sets)

| Evidence-distance bin | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| < 300 | 0.00 | 1.00 | 0.00 | 1.00 |
| 300–450 | 0.00 | 1.00 | 0.00 | 1.00 |
| > 450 | 0.00 | 1.00 | 0.00 | 1.00 |

- Labels: Q1 NO_DIFFERENCE_DETECTED, Q2 REVERSE, **Q1-SF2 SCENARIO_FAMILY_DEPENDENT** (see §20), Q2-SF2 NO_DIFFERENCE_DETECTED.
- **The shortcut is removed.**
  - S\* and T_local answer the majority (NO) for every rendering. Set consistency is 0 because each set has one YES.
  - SF2 and T_global read the history word: content swap 1.00 (§20).

## 12. E05 Results (distractors; accuracy; n = 75 per cell)

| Type \| d | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| RANDOM \| 0 | 0.44 | **0.987** | 0.44 | 0.907 |
| RANDOM \| 10 | 0.453 | 0.48 | 0.44 | 0.68 |
| RANDOM \| 30 | 0.573 | 0.48 | 0.493 | 0.507 |
| RANDOM \| 60 | 0.507 | 0.507 | 0.507 | 0.56 |
| HARD \| 0 | 0.533 | **0.947** | 0.52 | 0.907 |
| HARD \| 10 | 0.547 | 0.507 | 0.60 | 0.453 |
| HARD \| 30 | 0.507 | 0.507 | 0.573 | 0.48 |
| HARD \| 60 | 0.427 | 0.507 | 0.387 | 0.573 |

- Labels: Q1 NO_DIFFERENCE_DETECTED, Q2 REVERSE, **Q1-SF2 PROMISING** (pattern A), Q2-SF2 NEUTRAL.
- **The PROMISING label comes only from the two d = 0 cells.** At d ≥ 10 no arm learned the task (all ≈ 0.5), so E05 says nothing about robustness to distractors at this budget.

## 13. E06 Results (insufficient evidence; 3-way accuracy)

| D | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 20 | 0.335 | 0.995 | 0.98 | 1.00 |
| 150 | 0.335 | **1.00** | 0.39 | 1.00 |
| 400 | 0.335 | **1.00** | 0.32 | 1.00 |

- Labels: Q1 NEUTRAL, Q2 REVERSE, **Q1-SF2 PROMISING** (pattern A), Q2-SF2 NO_DIFFERENCE_DETECTED.

**Abstention:**

| Arm | False certainty | Abstention recall | Abstention precision |
|---|---|---|---|
| SF2 | 0.00 | 1.00 | 1.00 |
| T_global | 0.00 | 1.00 | 1.00 |
| T_local | 0.67 | 0.33 | 0.94 |
| S\* | 1.00 | 0.00 | — (always YES) |

## 14. E07–E10 Results

- **E07, E08, E10:** deferred, as in v1.
- **E09 (sparse salient; accuracy; n = 150 per level):**

| Total length | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| 200 | 0.587 | 0.587 | 0.587 | 0.72 |
| 500 | 0.427 | 0.427 | 0.427 | 0.427 |
| 1000 | 0.533 | 0.533 | 0.533 | 0.52 |
| 1400 | 0.46 | 0.46 | 0.46 | 0.533 |

- Labels: Q1 / Q1-SF2 NO_DIFFERENCE_DETECTED; Q2 / Q2-SF2 NEUTRAL.
- **E09 is uninformative at this budget.** T_global is near chance from length 500 on. S\*, SF2 and T_local give identical predictions, which is a sign that they all learned the same label prior.

## 15. Distance Scaling

- **T_global** is flat at ≈ 1.0 across E01 distances 20–1000 and E06 distances 20–400.
- **SF2** is flat at 1.0 on E06 at every distance.
- **T_local** falls from 0.98 (D = 20) to 0.32–0.39 (D ≥ 150) on E06.
- The OLS slopes are in `ARH_STAGE_A_V2_RESULT.json` and the plots in `PLOTS/`.

## 16. Distractor Scaling

On E05 every arm drops from ≥ 0.9 (SF2, T_global) at d = 0 to ≈ chance at d ≥ 10. No arm is robust to distractors under this budget, so there is no differential scaling to report.

## 17. Renewal-Event Dependence

The S\* label-blind reachability probe is recorded for E01 and E09. Since S\* has no Q1 PROMISING result, the PROMISING_SPARSE_ACCESS tag is never triggered. The strata are in `ARH_STAGE_A_V2_RESULT.json` and `PLOTS/E01_renewal_on_off.svg` / `PLOTS/E09_renewal_on_off.svg`.

## 18. Convergence and Mechanism Ablations

Convergence control (identical rule for every arm): validation = sha256(unit) % 10 == 0; the best epoch is kept; patience 3; cap 12. Each cell shows best epoch / epochs run, then best validation accuracy.

| Task | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| E01 | 3/7 · 0.57 | **0/4 · 0.56** | 0/4 · 0.56 | 3/7 · 1.00 |
| E02 | 1/5 · 0.61 | **0/4 · 0.58** | 5/9 · 1.00 | 6/10 · 0.70 |
| E04 | 0/4 · 0.67 | 0/4 · 1.00 | 0/4 · 0.67 | 0/4 · 1.00 |
| E05 | 4/8 · 0.48 | 9/12 (cap) · 0.61 | 1/5 · 0.46 | 4/8 · 0.70 |
| E06 | 0/4 · 0.30 | 1/5 · 1.00 | 2/6 · 0.61 | 0/4 · 1.00 |
| E09 | 0/4 · 0.62 | **0/4 · 0.62** | 0/4 · 0.62 | 3/7 · 0.74 |

- "Best epoch 0" means *after the first training epoch*, not the initial weights.
- **No arm meets CONVERGENCE_NOT_ESTABLISHED:** E05 SF2 reached the cap, but its best epoch (9) was not the last.
- **SF2's start-up collapse** (E01, E02, E09) is cross-referenced as weakness W15 in `EVOLUTION/`. There, the same collapse is seen on a formal task in SF2, S\* and T_local, which rejects the "softmax-free normalisation" explanation (G2-D1, `c9770cc`).
- Mechanism ablations of SF2 were not run in Stage A (v2 introduced no ablation arm).

## 19. Cost (sequential median latency per example, ms; CPU fp32, 1 thread, 50 items after 5 warm-up)

| Task | S\* | SF2 | T_local | T_global | SF2 / T_global |
|---|---|---|---|---|---|
| E01 | 149 | 41 | 17 | 17 | 2.5× |
| E02 | 424 | 101 | 32 | 32 | 3.2× |
| E04 | 573 | 130 | 38 | 39 | 3.4× |
| E05 | 427 | 90 | 31 | 32 | 2.8× |
| E06 | 160 | 37 | 16 | 16 | 2.3× |
| E09 | 2027 | 490 | 92 | 91 | 5.4× |

- SF2 computes its sparse access with dense T×T tensors (W04). The streaming implementation CAND-SF2-001 has the same function and becomes cheaper than T_global only from ≈ 4096 positions (attention module; `EVOLUTION/COST_CROSSOVER.json`), beyond every ARH task.
- The concurrent-run latencies in the eval metadata are not used.

## 20. Hostile Review (`hostile_v2.py` → `HOSTILE_PROBES_V2.json`)

**Content swap** (150 items each): the decisive word is replaced by a same-length word that changes the independent symbolic solver's answer. Each cell shows original accuracy → content-following.

| Probe | S\* | SF2 | T_local | T_global |
|---|---|---|---|---|
| E04 (also the length control: all history words are 8 characters) | 0.67 → 0.33 | **1.00 → 1.00** | 0.67 → 0.33 | 1.00 → 1.00 |
| E06 far levels (150 / 400) | 0.33 → 0.52 | **1.00 → 0.99** | 0.37 → 0.51 | 1.00 → 1.00 |
| E05 hard levels (d = 30 / 60) | 0.51 → 0.50 | 0.49 → 0.51 | 0.48 → 0.51 | 0.53 → 0.53 |

**Identity pool** (150 fresh items from the train pool A–M vs the test pool N–Z): every train − test gap is ≤ 0 (E05: −0.04 to −0.09; E06: −0.11 to 0.00). There is **no identity-shift confound.**

**Confound checklist:**

| Confound | Verdict |
|---|---|
| Receptive field | explains T_local's and S\*'s failures (E01 / E04 / E06), not SF2's E04 / E06 success |
| Sequence length | removed for E04 (content swap with constant length) |
| Template / label / position leakage | audit READY |
| Local-window shortcut | T_local fails at the far levels |
| Parameter count | SF2 > T_global is never claimed, so T_global_PM is not required |
| Training budget | explains SF2's E01 / E02 / E09 and every arm's E05 (d ≥ 10) and E09 |
| Class imbalance | E04 / E09 majority answering identified |
| Single scenario family | E04's SCENARIO_FAMILY_DEPENDENT label is a mechanical consequence of E04 having a single query dimension (ANGER), so leave-one-family-out removes the only family. The frozen label stands; the content swap shows SF2's E04 behaviour is genuine history use |
| Renewal coincidence | not applicable (no S\* Q1 PROMISING) |
| Surface-sentiment shortcut | E02 REVERSE for SF2 |

**Verdicts:**

| Result | Verdict |
|---|---|
| E06 Q1-SF2 PROMISING | **survives**: genuine far-content access, equal to T_global |
| E05 Q1-SF2 PROMISING | **survives only as access at d = 0**; no distractor-robustness claim |
| E04 | SF2 = T_global history use; the label stays SCENARIO_FAMILY_DEPENDENT |

## 21. Stage-A Classification

- **Q2 / Q2-SF2 PROMISING:** none.
- **Q1-SF2 PROMISING:** E05 (d = 0 only) and E06.
- **Overall: ARH_STAGE_A_MIXED** (frozen rule: only Q1-type verdicts are PROMISING).
- Patterns: SF2 is A on E05 and E06, D elsewhere; S\* is D on all six tasks.

## 22. Candidates for Stage B

**None.** The frozen promotion rule requires a Q2 (reasoning, vs T_global) PROMISING verdict with pooled Δ ≥ 0.10 that survives hostile review. No task has one. SF2's access results (E04, E06) reproduce v1's E06 finding. They show SF2 ≈ T_global in capability, at 2.3–3.4× its cost on those tasks.

## 23. What Has Not Been Proved

- Any SRSM-family reasoning advantage over full attention.
- Any robustness to distractors (E05 d ≥ 10 is uninformative).
- That SF2 *cannot* learn E01 / E02 / E09: its failures are failures to learn under the v2 budget.
- Anything about emotions, consciousness or human-likeness.
- Generality beyond these synthetic templates, one training seed, and contexts ≤ 1500 positions.

## 24. Reproduction Instructions

All Python runs use the WSL venv `…/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap/bin/python`, launched per command; `GIT_DIR` / `GIT_WORK_TREE` are never set (D096). Run from `SRSM_V3/ARH/V2/`:

```
python arh_generator_v2.py DATA
python arh_audit_v2.py DATA ARH_V2_GENERATOR_AUDIT.json
python arh_run_v2.py train TASK ARM DATA RESULTS   # 24 (task, arm) pairs
python arh_run_v2.py eval  TASK ARM DATA RESULTS
python arh_latency_v2.py DATA RESULTS              # sequential, quiet machine
python ../arh_analyze.py RESULTS ARH_STAGE_A_V2_RESULT.json   # run from ARH/ as: arh_analyze.py V2/RESULTS V2/ARH_STAGE_A_V2_RESULT.json
python hostile_v2.py DATA RESULTS HOSTILE_PROBES_V2.json
python arh_plots_v2.py
```

The lanes, thread counts (8 per lane after the WSL restart) and interrupted-run handling are in `INFRA_LOG.md`.

## 25. Artifact Hashes (sha256)

| File | sha256 |
|---|---|
| ARH_STAGE_A_V2_PREREGISTRATION.md | 9420af57886400876d33fac8aca3e1a1326791f78d5b84e3335893a80ad7c669 |
| arh_generator_v2.py | 3a58a0af5e0f74a20866803fa7b107faf173dddfc78e2427630b18f3391ea26d |
| arh_audit_v2.py | 7bbc81d45d79218e19969e2e4e827c6368d702a4cfa0f7947c82e2ced9afe5c0 |
| arh_run_v2.py | a81a875b6e2e8061662563edc56520bcaef5eded7cb81b923fe9e7cdce0c9c5a |
| arh_latency_v2.py | 30de4cd0867189b677fa2d94da3f392129818a289c2565ee3d486d445ae9edfe |
| hostile_v2.py | 85c2f21bda72a51355233a0659838522d56916574ed940a7f4ff9db959a9df82 |
| ../arh_analyze.py (unchanged v1) | db39bf6fbf71f766f64b7039c9a3b943c219066f60ccbd79bc39df44e5027240 |
| ../../SF2/srsm_sf2_attention.py (SF2 v1, frozen) | d4a44e12ee76fc8940f6d811c013acbfc5b63cbceb7154cf985fffccc76fe76a |
| ARH_STAGE_A_V2_RESULT.json | 1435d4b575e59900b092762664590b6e3d30985375a623bbf2d88f4de47783ab |
| HOSTILE_PROBES_V2.json | a09ee85c53e259bc515380d0f2447d1123fd47301e7820b1a0b5004697df3628 |
| ARH_V2_GENERATOR_AUDIT.json | b5b96985da8b89930cfb081c2ac2367b2736ceffb16e6b958ab37109b5ea0836 |
| RESULTS/ARH_V2_SEQUENTIAL_LATENCY.json | 3fed4f3042a6442c763af913dc78b079eced0cbbac0e6f6879e35f6a694a814c |

Checkpoint sha256 values are in each `RESULTS/*_train_meta.json` / `*_eval_meta.json`; the checkpoints themselves are untracked.
