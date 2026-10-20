# DOE-N2 — Statistical Analysis Plan (DRAFT)

**Scope:** N2-A (confirmatory) and N2-B (mechanism decomposition, conditional).
- Everything here is frozen in the final preregistration, before any N2 data are generated.
- The analysis code (`doe_n2_analyze.py`) is written and fixture-tested on synthetic scores before training. It is run **once** on TEST, and once on HOLDOUT.

## 1. Score and primary endpoint

**Item score.** s = 1 − P(OPEN), where P(OPEN) = (1 − p_yes) · p_open|not-yes from the existing decision heads. This is the same frozen 3-way rule as N1, and it is threshold-free.

**Within-cell AUC.** In each cell, AUC of s for complete (F = 0, positives) vs redacted (F = 1, negatives) items: 60 × 60 pairs (Mann–Whitney with average ranks).

**Primary region R_far:** the 32 main-factorial cells with B = 1. This is fixed by factor B and is **not** a selection of N1 cells. N1-selected cells are not used.

**Primary statistic, per arm and seed:** AUC_far = the mean of the 32 within-cell AUCs (cell-stratified). Pairs never cross cells, so between-cell score shifts cannot create discrimination. This removes the pooled-AUC cell confound seen in N1 review A §0.2.

**Primary contrasts** (paired within seed s ∈ {1, 2, 3}):
- Δ_TG,s = AUC_far(SF2, s) − AUC_far(T_GLOBAL, s)
- Δ_PM,s = AUC_far(SF2, s) − AUC_far(T_GLOBAL_PM, s)

Pooled: Δ̄ = mean over s.

## 2. Cluster-aware confidence interval

**Item clusters.** Resampling unit = scenario cluster: an item plus its twin if it has one. Resampling is stratified by cell, with B_boot = 10,000 and seed 20262020.
- The **same** resampled cluster set is applied to every arm and every seed, because arms and seeds are evaluated on identical items. This preserves the pairing and the cross-seed item correlation.

**Seeds as blocks.** The pooled CI treats the three training seeds as fixed blocks: Δ̄ is recomputed on each resample. Generalisation across seeds is tested separately by the all-seeds criterion (C-S1).

**Sensitivity (reported, not a criterion).** A seed-random-effects interval, Δ̄ ± t₀.₉₇₅,₂ · SD_s / √3.

## 3. Scientific confirmation (N2-A), all required

| ID | Criterion |
|---|---|
| C-S1 | Δ_TG,s > 0 for **all 3** seeds (TEST) |
| C-S2 | pooled Δ̄_TG, 95% cluster-bootstrap CI lower bound > 0 (TEST) |
| C-S3 | pooled Δ̄_TG > 0 on **HOLDOUT** (sign maintained) |
| C-S4 | pooled Δ̄_PM > 0 on TEST (positive direction against the parameter-matched control) |
| C-S0 | integrity gates: generator audit READY; every arm × seed CONVERGED_BY_RULE or CONVERGENCE_NOT_ESTABLISHED flagged and reported; T_LOCAL far AUC_far ≤ 0.55 (else a leakage stop, §7) |

The criteria form an intersection–union test, so no multiplicity adjustment is needed.

**Verdicts:**
- **N2A_SCIENTIFIC_CONFIRMED:** all of C-S0 to C-S4.
- **N2A_NOT_CONFIRMED:** otherwise. Reason codes: SEED_INCONSISTENT, CI_INCLUDES_ZERO, HOLDOUT_SIGN_LOSS, PM_NOT_POSITIVE, INTEGRITY.

## 4. Practical confirmation (separate; does not gate N2-B)

The thresholds are **not** derived from N1 observations. Both are constants of the DOE program fixed before any N1 result:

| ID | Criterion | Source of the threshold |
|---|---|---|
| C-P1 | pooled Δ̄_TG ≥ 0.05 **and** Δ̄_PM ≥ 0.05 (point estimates, TEST), with C-S2 holding | MES = 0.05, the program-wide minimum effect size fixed in the N1 preregistration (`6fc91ac`, before any N1 model). Applied here on the AUC scale: **owner to confirm the unit transfer** |
| C-P2 | SF2 sequential latency ≤ 3 × T_GLOBAL at 1443 positions (1 thread, 50 items, uncontended machine) | DOE-N2 framework, practical-win threshold frozen before N1 (`56062b0`) |

**Verdict:** N2A_PRACTICAL_CONFIRMED = N2A_SCIENTIFIC_CONFIRMED + C-P1 + C-P2.
- C-P2 is expected to fail with the dense reference implementation: about 10 × in N1 measurements (W04). This is reported as such and never re-scoped after observation.

## 5. Secondary analyses (Holm, FWER 0.05, one-sided bootstrap p)

| ID | Contrast (pooled over seeds, TEST) |
|---|---|
| S1 | FFD block: Δ_TG over the 16 FFD cells (cell-stratified AUC) |
| S2 | FFD vs matched main-factorial B1D1H0 cells: Δ_TG(FFD) − Δ_TG(MF B1D1), 16 matched pairs. Tests whether far-only hard distractors enlarge SF2's advantage |
| S3 | B×C interaction on per-cell Δ_TG (main factorial) |
| S4 | E×G interaction on per-cell Δ_TG |
| S5 | A×D interaction on per-cell Δ_TG |
| S6 | B main effect on per-cell Δ_TG |

**Reported, not tested:**
- near-region (B = 0) Δ;
- every main effect and 2FI;
- accuracy decomposition: primary R1 / R2, committed accuracy, abstention rate per arm (the N1 abstention confound);
- calibration (ECE);
- twin content-following;
- leave-one-family-out (FAM3 / FAM4) Δ;
- T_LOCAL diagnostics;
- seed-level tables of everything;
- latency and memory.

## 6. HOLDOUT procedure

HOLDOUT is generated together with TEST, and its data hash is committed in the preregistration. HOLDOUT scores are produced in the same evaluation jobs, but sealed:
- the score files are hashed on creation;
- no script reads them before the TEST analysis output is committed.

Then the HOLDOUT analysis runs once. Only C-S3 and the HOLDOUT columns of the reports use it.

## 7. Stops and hostile review

**Integrity stops** (the run halts, and the owner decides):
- audit not READY;
- a checkpoint hash mismatch;
- T_LOCAL far AUC_far > 0.55 (far information leaking into T_LOCAL's receptive field);
- any arm with a constant output (≥ 90% one class).

**Hostile review** (mandatory before any positive statement):
- shortcut probes: redaction count and form, zone histogram, lexical suffix;
- abstention decomposition;
- capacity (T_GLOBAL_PM);
- convergence per seed;
- LOFO;
- seed-level instability;
- no cell selection: only R_far and the preregistered secondaries.

## 8. N2-B (only after N2A_SCIENTIFIC_CONFIRMED and owner acknowledgement)

**Arms:** T_GLOBAL, TG+M1 (MechAttention with M1 only: semantic-salience key prior, zero-initialised = T_GLOBAL; added to `n2_arms` because the frozen 2^(4−1) list has no M1-only arm; micro-tested before N2-B), SF2.
- Same three seeds, data and protocol.
- The T_GLOBAL and SF2 checkpoints of N2-A are reused; only TG+M1 is new.

**Contrasts** (same endpoint, TEST):
- Δ1 = AUC_far(TG+M1) − AUC_far(T_GLOBAL);
- Δ2 = AUC_far(SF2) − AUC_far(TG+M1).

**Pooled cluster-bootstrap CIs as §2; "consistent" = same sign in all 3 seeds.**

| Verdict | Rule |
|---|---|
| M1_TRANSFERABLE | Δ1 CI LB > 0 and consistent; Δ2 CI includes 0 or its UB < 0 |
| PARTIAL_TRANSFER | Δ1 CI LB > 0 and consistent; Δ2 CI LB > 0 and consistent |
| SF2_ARCHITECTURE_SPECIFIC | Δ1 CI includes 0 (or UB < 0); Δ2 CI LB > 0 and consistent |
| INCONCLUSIVE | otherwise |

M1 adds about 1k parameters, so no extra parameter-matched arm is required. TG+M1 is reported against T_GLOBAL_PM as well.

## 9. Power (planning only; uses N1 numbers, never thresholds)

**Shortcut-free N1 estimates** (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`), ΔAUC SF2 − T_GLOBAL:
- seed 1: +0.137 / +0.110 (original / fresh);
- seed 2: −0.092 / −0.012.

So the seed mean is about +0.04, and the between-seed SD is about 0.09–0.16.

**Under these values:**
- P(a seed is positive) ≈ Φ(0.04 / 0.12) ≈ 0.63;
- **P(C-S1: 3 / 3 positive) ≈ 0.25** (range 0.15–0.45);
- C-S2 to C-S4 have high power if the mean effect is ≥ 0.02. Item SE is about 0.005 pooled: 3,840 primary items per corpus, twice N1's far items.

**Overall power for N2A_SCIENTIFIC_CONFIRMED ≈ 0.2–0.4.** Item count cannot raise it, because seed variance dominates. More seeds make "all positive" stricter. Changing C-S1 (for example "≥ 2 / 3" or a random-effects criterion) is an owner decision that must be made **before** data.

**Expected effect:** smaller than in N1, because N2 removes the redaction-count shortcut and N1's candidate was the survivor of a selection (winner's curse).
