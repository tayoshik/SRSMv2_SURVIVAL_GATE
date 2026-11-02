# H74 seed replication: card and onset definitions (FROZEN before any H74 run)

**Trigger.** Owner decision 2026-11-02 on H68 `8d23155`. The H68 result is treated as `CLEAN_FAR_LEARNABILITY_SIGNAL — SINGLE TRAINING SEED`.

**Objective (owner).** *Determine whether the H68 cell-level learnability pattern replicates across independent training seeds.* D2 and D3 replication matter most. H74 is **not** an experiment that proves a distance effect.

**Freeze.** Committed before any H74 run. Not edited after results; dated addenda only.

**Scope note.** The backlog entry for H74 proposed break time as the main measure. The owner narrowed it: seed replication is the primary question and onset is a secondary diagnostic.

## 1. Design

| Item | Value |
|---|---|
| New runs | 20: seeds 2, 3, 4, 5 × D1–D5 |
| Trainer | `ld_h68.py`, unchanged |
| Generator | MT-SUBJ-v3-DIST, unchanged; the trainer asserts the gated hash |
| Recipe | H60 ON (λ = 1.0) × BASE, T_GLOBAL, 131,072 items, 12,000 updates |
| Thresholds and rules | H68 card §5, unchanged |
| Gate | not rerun; the generator is the gated one |

**What a seed changes.** Model initialisation, dropout draws if any, and batch order (`MTv3d-order-<cell>-<seed>`). Train, dev and DIAG data are fixed per cell, as in H68. So H74 measures training-seed variance, not dataset variance. Fresh-data confirmation is a separate later step (owner).

**No budget extension.** All runs stop at 12,000 updates, whatever the curves show. Budget is H66 and is a separate experiment.

**Run failure rule.** A run may be repeated with the same cell and seed only if it left no result json, so that no result was seen. Any such repeat is disclosed. No run is added, dropped or overwritten after results. The trainer refuses overwrite.

**Test splits:** fingerprinted, not evaluated.

## 2. Primary outcomes (per seed × cell)

- target-band macro AUC, final checkpoint, dev-eval, bootstrap CI as in H68;
- frozen class LEARNABLE / MARGINAL / NOT_LEARNABLE;
- localization class LOCALIZED / PARTIAL / UNLOCALIZED by the H68 rule, on the same DIAG split (`MTv3d-diag-<cell>`) and QSHUF seed (`H68-qshuf`);
- query-switch behaviour: s and main accuracy against the variant's oracle.

Near AUC and the other H68 secondary fields are reported.

## 3. Replication summary

For each cell, over 5 seeds (seed 1 from H68 + seeds 2–5), for target-band AUC, near AUC, a, s, m and query-switch main accuracy:
- individual seed values, mean, SD (n − 1), median, min, max;
- bootstrap 95% percentile CI of the mean, resampling seeds: 10,000 resamples, RNG seed `H74-seedboot`, preregistered here. With 5 seeds this CI is coarse and is descriptive only;
- `k / 5 seeds LEARNABLE`.

**Selection note.** Seed 1 was reported because it was positive, so it cannot count as independent evidence for D2 and D3. Both counts are reported, and **branching uses the new seeds only**: `n / 4` over seeds 2–5.

## 4. Branch rules (mechanical; frozen before viewing)

Let n(c) be the number of LEARNABLE runs among seeds 2–5 for cell c. MARGINAL does not count as LEARNABLE.

**Main branch, exactly one:**

| Case | Rule | Label |
|---|---|---|
| R1 | n(D2) ≥ 3 and n(D3) ≥ 3 | `REPLICATED_CLEAN_FAR_LEARNABLE_REGIME` (candidate) |
| R5 | n(D2) = 0 and n(D3) = 0 | `NON_REPLICATED_DISCOVERY_SIGNAL` |
| R2 | anything else | `SEED_SENSITIVE_LEARNABILITY` |

**Added flags, zero or more:**

| Case | Rule | Label |
|---|---|---|
| R3 | n(D1) ≥ 1 or n(D4) ≥ 1 | `DISTANCE_PATTERN_NOT_REPLICATED` |
| R4 | n(D5) ≥ 2 | distance-limitation hypothesis weakened; re-evaluate training dynamics / exposure before H75 and H76 |

The bar of 3 of 4 is a descriptive rule, not a significance test. A run that learns half the time reaches it with probability 0.31, so R1 stays a **candidate**. H74 defines no separate "confirmed" status.

**Next steps by case (owner):**
- R1: stop and report. Then consider H60 OFF control, H75, H76, fresh-seed confirmation.
- R2: diagnose onset distribution, optimization variance, seed-specific aux learning. No H52.
- R3: record that the H68 NON_MONOTONE pattern did not replicate. This is not a failure. H66 or optimization stochasticity comes first.
- R4: re-evaluate training dynamics / exposure before H75 and H76.
- R5: H68 seed 1 stays as a recorded positive signal and is not deleted. No H52 or SFx.

## 5. Onset definitions: `SECONDARY TRAINING-DYNAMICS ENDPOINT`

Extracted mechanically from the stored curve (one dev-eval checkpoint every 500 updates). **Onset plays no part in any case in §4.** All values are also computed for seed 1.

| Endpoint | Definition |
|---|---|
| Departure from chance | first step with far AUC ≥ 0.55 at that checkpoint and the next |
| First MARGINAL checkpoint | first step with far AUC ≥ 0.60 and share < 0.90 |
| First LEARNABLE checkpoint | first step with far AUC ≥ 0.65 and share < 0.90 |
| Aux-loss decline onset | first step where the median of the train aux loss over the last 5 checkpoints is ≤ 1.0 |
| Main-loss decline onset | first step with dev loss ≤ 1.05 at that checkpoint and the next |
| Lag | main-loss onset − aux-loss onset, where both exist |

**Censoring.** No event by step 12,000 is recorded as `null` (> 12,000) and is never treated as a failure of the run. Summaries give the event count out of 5 and the median over all 5 runs, treating censored runs as latest; the median is reported as > 12,000 if it falls in the censored group.

**Limits:**
- The MARGINAL and LEARNABLE checkpoints use point values only: no per-checkpoint CI exists in the curve, so these are not classes.
- The train aux loss is single-batch. The median window reduces that noise but does not remove it.
- The cut-offs 0.55, 1.0 and 1.05 were set after seeing the seed 1 curves, but before any seed 2–5 data. Failed seed 1 cells peaked at 0.532–0.542, so 0.55 sits just above them.

## 6. Integrity

- `h74_analysis.py` recomputes the 5 seed 1 cells with the same definitions and asserts agreement with `RESULTS_H68/H68_ANALYSIS.json`.
- Checkpoint sha256 for all 20 new runs go to `RESULTS_H74/PT_SHA256.json`.

## 7. Claims not allowed from H74

Even at R1: no claim that performance falls with distance, that distance caused the pattern, that H60 is necessary, that T_GLOBAL generally solves far retrieval, that the mechanism is induction-head-like, or that SF2 / SRx is superior or inferior.

**H52 stays closed.** It needs at least: multi-seed clean regime, shortcut audit PASS, non-triviality established, H60 dependence characterized, comparator training stable (owner).

**Not entered:** H52, SFx comparison, H62, FAM5, 22-level, budget extension, H75, H60 OFF.

## 8. Compute

| Stage | Estimate |
|---|---|
| Training: 20 runs, 2 lanes, ≈ 15.5 min per run | ≈ 2.6 h wall |
| Analysis: 25 checkpoints, one process, ≈ 1.5 min each | ≈ 40 min wall |

Two lanes, 2 threads each, `ulimit -v 3000000`, as in H68. Lane memory in H68 was at most about 750 MB.
