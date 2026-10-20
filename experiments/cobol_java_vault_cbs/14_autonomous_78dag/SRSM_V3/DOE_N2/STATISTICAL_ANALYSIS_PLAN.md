# DOE-N2 — Statistical Analysis Plan (FINALIZED, pre-training)

**Scope:** N2-A (confirmatory) and N2-B (conditional).

**Analysis code** (`doe_n2_analyze.py`):
- written and fixture-tested on synthetic score files before any model is evaluated;
- run once on TEST, then once on the sealed FAM5 holdout.

## 1. Score and primary endpoint

**Item score.** s = 1 − P(OPEN), where P(OPEN) = (1 − p_yes) · p_open|not-yes from the existing heads. This is the frozen N1 3-way rule, and it is threshold-free.

**Twins.** Each latent scenario has an evidence-present item (positive) and an evidence-missing item (negative). They are identical in every nuisance variable (`GENERATOR_AUDIT.json`, N11, N17).

**Within-cell AUC.** In each cell, the AUC of s for present vs missing items: 240 × 240 pairs, Mann–Whitney with average ranks.

**R_far:** the 32 main-factorial cells with B = 1, fixed by factor B. N1-selected cells are not used.

**Primary statistic** per arm a and seed s: AUC_far(a, s) = the mean of the 32 within-cell AUCs (cell-stratified; pairs never cross cells).

**Primary contrasts:**
- Δ_TG,s = AUC_far(SF2, s) − AUC_far(T_GLOBAL, s)
- Δ_PM,s = AUC_far(SF2, s) − AUC_far(T_GLOBAL_PM, s)

Pooled: Δ̄ = the mean over the three paired seeds.

**Key additional statistic (reported, not a criterion):** paired twin-ordering accuracy = the share of latent pairs with s(present) > s(missing), ties counted as ½. Its contrasts are reported alongside.

## 2. Cluster-aware confidence intervals

**Cluster** = latent twin pair (both items). Resampling is stratified by cell; B_boot = 10,000; seed 20262020.
- The same resampled cluster set is applied to every arm and every seed, because they are evaluated on identical items. This preserves the pairing.

**Seeds** are blocks in the pooled interval (Δ̄ recomputed on each resample). Seed generalisation is carried by the seed-count criteria.

**Sensitivity (reported):** the seed-random-effects interval Δ̄ ± t₀.₉₇₅,₂ · SD_s / √3.

## 3. Scientific confirmation (N2-A)

| ID | Criterion |
|---|---|
| C-S0 | integrity gates: generator audit READY; checkpoint hashes match; per-seed convergence reported (CONVERGENCE_NOT_ESTABLISHED flagged); T_LOCAL AUC_far ≤ 0.55; no arm with ≥ 90% one class |
| C-S1a | Δ_TG,s > 0 in **≥ 2 of 3** seeds (TEST) |
| C-S1b | Δ_TG,s > 0 in **3 of 3** seeds (TEST) |
| C-S2 | pooled Δ̄_TG, cluster-aware 95% CI LB > 0 (TEST) |
| C-S3 | pooled Δ̄_TG > 0 on the **sealed FAM5 holdout** (direction) |
| C-S4 | pooled Δ̄_PM > 0 (TEST) |

**States** (the only allowed N2-A outcomes; coded in `doe_n2_analyze.final_state`):
- **BLOCKED_INVALID:** C-S0 fails.
- **CONFIRMED_STRONG_NICHE:** C-S1b, C-S2, C-S3, C-S4. Effect size is reported by the practical flag.
- **CONFIRMED_DIRECTIONAL_NICHE:** C-S1a (not C-S1b), C-S2, C-S3, C-S4, **and C-P1**.
- **CONFIRMED_DIRECTIONAL_BUT_SMALL:** C-S1a (not C-S1b), C-S2, C-S3, C-S4, **without C-P1**.
- **NOT_CONFIRMED:** otherwise. Reason codes: SEED_INCONSISTENT, CI_INCLUDES_ZERO, FAM5_SIGN_LOSS, PM_NOT_POSITIVE.

These are intersection–union tests, so no multiplicity adjustment applies.

## 4. Practical significance (separate; never gates N2-B)

| ID | Criterion | Threshold source |
|---|---|---|
| C-P1 | pooled Δ̄_TG ≥ 0.05 and Δ̄_PM ≥ 0.05 (point estimates, TEST), with C-S2 holding | program MES = 0.05, fixed before any N1 observation (`6fc91ac`); kept on the ΔAUC scale (owner, 2026-10-20) |
| C-P2 | SF2 sequential latency ≤ 3 × T_GLOBAL at 1443 positions (1 thread, 50 items, uncontended) | DOE-N2 framework, fixed before N1 (`56062b0`) |

- **PRACTICAL_CONFIRMED** = a scientific tier + C-P1 + C-P2.
- C-P1 alone, with a scientific tier, is reported as PRACTICAL_EFFECT_SIZE_MET.

## 5. Secondary analyses (Holm, FWER 0.05, one-sided bootstrap p; pooled; TEST)

| ID | Contrast |
|---|---|
| S1 | FFD block: Δ_TG over the 16 FFD cells (cell-stratified twin AUC) |
| S2 | FFD vs the matched main-factorial B1D1H0 cells: Δ_TG(FFD) − Δ_TG(MF B1D1), 16 matched pairs |
| S3 | B×C interaction on per-cell Δ_TG |
| S4 | E×G interaction on per-cell Δ_TG |
| S5 | A×D interaction on per-cell Δ_TG |
| S6 | B main effect on per-cell Δ_TG |

**Reported, not tested:**
- near-region Δ;
- every main effect and 2FI;
- twin-ordering accuracy;
- accuracy decomposition (R1 / R2, committed accuracy, abstention rate);
- calibration;
- FAM3 / FAM4 leave-one-family-out;
- T_LOCAL diagnostics;
- seed-level tables;
- latency and memory.

## 6. FAM5 sealed holdout procedure

**Generation.** FAM5 is generated with TEST, its data hash is committed, and its audit is data-only (no model).

**Evaluation only after the primary freeze.** No FAM5 prediction, score or aggregate is produced before `PRIMARY_RESULTS.json` is committed and `PRIMARY_FREEZE.json` (that commit plus the file's sha256) is written. `doe_n2_run.py eval … fam5` and `doe_n2_analyze.py fam5` both refuse otherwise (tested).

**Then:**
1. FAM5 evaluation (`run_n2a_fam5.sh`);
2. the uncontended latency measurement (C-P2);
3. the FAM5 analysis, run once → C-S3 → `FINAL_STATE.json`.

## 7. Stops and hostile review

**Integrity stops** (halt; the owner decides):
- audit not READY;
- a checkpoint hash mismatch;
- T_LOCAL AUC_far > 0.55;
- any arm with a constant output (≥ 90% one class);
- a FAM5 seal breach.

**Hostile review** (mandatory before any positive statement):
- re-run of every nuisance probe on model-relevant subsets;
- an abstention decomposition;
- capacity (T_GLOBAL_PM);
- per-seed convergence;
- LOFO;
- seed instability;
- the residual near-region mark-position signal (audit 0.514);
- the legitimate-cue share (subject-line redaction, AUC 0.873);
- confirmation that only R_far and the preregistered secondaries are interpreted.

## 8. N2-B (only if FINAL_STATE ∈ {CONFIRMED_STRONG_NICHE, CONFIRMED_DIRECTIONAL_NICHE}, then owner acknowledgement)

**Arms:** T_GLOBAL and SF2 (the N2-A checkpoints, reused), plus TG+M1 (new; 3 seeds; micro-tested: initial logit difference vs T_GLOBAL = 0, gradient reaches the M1 parameters).

**Contrasts** (TEST; FAM5 sealed as in §6):
- Δ1 = AUC_far(TG+M1) − AUC_far(T_GLOBAL);
- Δ2 = AUC_far(SF2) − AUC_far(TG+M1).

**"Consistent"** = same sign in ≥ 2 / 3 seeds, matching the DIRECTIONAL tier.

| Verdict | Rule |
|---|---|
| M1_TRANSFERABLE | Δ1 CI LB > 0 and consistent; Δ2 CI includes 0 or its UB < 0 |
| PARTIAL_TRANSFER | Δ1 CI LB > 0 and consistent; Δ2 CI LB > 0 and consistent |
| SF2_ARCHITECTURE_SPECIFIC | Δ1 CI includes 0 (or UB < 0); Δ2 CI LB > 0 and consistent |
| INCONCLUSIVE | otherwise |

## 9. Power (planning only; N1 numbers never set thresholds)

**Shortcut-free N1 estimates**, SF2 − T_GLOBAL:
- seed 1: +0.137 / +0.110;
- seed 2: −0.092 / −0.012.

So the seed mean is about +0.04 and the between-seed SD about 0.12 (range 0.09–0.16). P(one seed positive) ≈ 0.63.

| Tier | Approximate probability under these values |
|---|---|
| C-S1a (≥ 2 / 3 positive) | ≈ 0.69 |
| C-S1b (3 / 3) | ≈ 0.25 |
| C-S2 (item SE ≈ 0.004 pooled: 15,360 primary items = 7,680 twin pairs per arm-seed, 8× N1's 1,920 far items) | high, given the seed mean |
| **DIRECTIONAL** (joint, correlated with C-S1a) | **≈ 0.5–0.65** |
| **STRONG** | **≈ 0.2–0.25** |

The true effect may be smaller than N1's (winner's curse; corrected generator), so these are upper-side figures.

## Addendum R1 (owner, 2026-10-21; reporting only — does not change any criterion, state, threshold or order)

Fixed before any SF2 or T_GLOBAL_PM training-validation or TEST value was seen. Only T_GLOBAL_s20262001's training-validation summary was seen (E1).

**Learnability report.** Whatever the final state, including BLOCKED_INVALID, each arm × seed's learnability and optimisation behaviour is saved and reported as auxiliary: training curves from the train metas, convergence flags, and TEST prediction-class shares. **It is never SF2-superiority evidence.**

**Mechanical labels** (val majority = 0.5013, computed from `N2_train` labels, not from any model):
- **learns** = best training-validation accuracy ≥ majority + 0.05, **and** TEST max single-class share < 0.90;
- **collapses** = best training-validation accuracy ≤ majority + 0.02, **or** TEST max single-class share ≥ 0.90.

**EXPLORATORY_INDUCTIVE_BIAS_SIGNAL** is reported separately iff:
- SF2 learns in ≥ 2 / 3 seeds; and
- T_GLOBAL and T_GLOBAL_PM each collapse in ≥ 2 / 3 seeds.

This signal is exploratory. It is not promoted to architecture superiority without a separate confirmatory experiment, and it does not alter the preregistered N2-A state.
