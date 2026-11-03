# H66 budget test on D cells: card (FROZEN before any H66 run)

**Trigger.** H74 `e017a5b` gave R5 + R3; under R3 H66 or optimization stochasticity comes first. Owner decision 2026-11-03: run H66 at the proposed scale.

**Objective.** Determine whether the share of LEARNABLE runs rises when the update budget doubles, with everything else unchanged.

**Freeze.** Committed before any H66 run. Not edited after results; dated addenda only.

**Scope note.** The backlog entry for H66 proposed ×4–×8 on L04A. This card tests ×2 on D1, D3 and D5, where H74 left the question open. It says nothing about L04A or L30C.

## 1. Design

| Item | Value |
|---|---|
| Runs | 15: D1, D3, D5 × seeds 1, 2, 3, 4, 5 |
| Budget | **24,000 updates** (H68 / H74: 12,000) |
| Trainer | `ld_h68.py` code, unchanged; `ld_h66.py` sets only `STEPS` and the results folder |
| Generator, data, recipe | unchanged: MT-SUBJ-v3-DIST, H60 ON (λ = 1.0) × BASE, T_GLOBAL, 131,072 items, batch 16, same data and order seeds |
| Thresholds and rules | H68 card §5, unchanged |
| Gate | not rerun; the generator is the gated one |

**Same seeds on purpose.** With the same seed, cell and order, a run should repeat its H74 path for the first 12,000 updates and then continue. That makes each run a paired continuation. Exposure rises from about 1.5 to about 2.9 passes over the items.

**Pairing check.** The analysis compares the first 24 checkpoints with the stored run and reports the largest AUC difference. If a run does not repeat, pairing is lost for that run and this is disclosed. The main branch in §3 does not depend on pairing.

**Run failure rule.** As H74: a repeat only if no result json exists, and disclosed. No run is added, dropped or overwritten after results. There is no further extension, whatever the curves show.

**Test splits:** fingerprinted, not evaluated.

## 2. Measurements (per run, at update 24,000)

As H74 card §2, §3 and §5, with the same definitions and code:
- target-band AUC and CI, frozen class, near AUC;
- localization class on the same DIAG split, s, and query-switch main accuracy;
- per-cell summary with values, mean, SD, median, min, max, seed bootstrap CI and `k / 5`;
- onset endpoints, censored at 24,000.

**12,000-update comparison.** The class at 12,000 is the stored H68 / H74 class. In these cells it is 4 of 15 LEARNABLE: D1 s3, D1 s4, D3 s1, D5 s3.

**Reported as well:** the cumulative count of runs past their first LEARNABLE checkpoint, every 1,000 updates; and the state of D3 s3, the only one of the three "LOCALIZED, not read" H74 runs in this design.

## 3. Branch rules (mechanical; frozen before viewing)

Let k24 be the number of LEARNABLE runs of 15 at update 24,000.

| Branch | Rule | Label |
|---|---|---|
| B1 | k24 ≥ 10 | `BUDGET_TRUNCATION_SIGNAL` |
| B2 | 6 ≤ k24 ≤ 9 | `PARTIAL_BUDGET_EFFECT` |
| B3 | k24 ≤ 5 | `NO_BUDGET_EFFECT_SIGNAL` |

The bars are descriptive, not significance tests. B3 allows one new run, because a single late escape says little.

**Added flags, zero or more:**

| Flag | Rule | Meaning |
|---|---|---|
| `CELL_MAJORITY_AT_24K` | k24 of a cell ≥ 4 of 5 | candidate reliable regime at this budget, for that cell |
| `LEARNED_RUN_LOST` | a run LEARNABLE at 12,000 is not LEARNABLE at 24,000 | instability; reported run by run |

**Claims not allowed:** H66 cannot show a distance effect (3 cells, 5 seeds), that H60 is necessary, any mechanism, or anything on L30C, L04A or SF2 / SRx. A flagged cell is a **candidate** only: same data, same seeds, and a budget chosen after seeing H74.

## 4. Owner return

Every branch stops for the owner. **Not entered:** H52, SFx comparison, H62, FAM5, 22-level, H75, H60 OFF, H77, any further budget.

## 5. Compute

| Stage | Estimate |
|---|---|
| Training: 15 runs, 2 lanes, ≈ 34 min per run | ≈ 4.5 h wall |
| Analysis: 15 checkpoints | ≈ 25 min wall |

Two lanes, 2 threads each, `ulimit -v 3000000`, as H74.
