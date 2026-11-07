# H81 fresh-seed confirmation at 24,000 updates: card (FROZEN before any H81 run)

**Trigger.** H66 `24d314c` gave B1 `BUDGET_TRUNCATION_SIGNAL`. D3 was 4 / 5 LEARNABLE at 24,000 (`CELL_MAJORITY_AT_24K`) and D5 3 / 5. Both used the H74 seeds and data, and the cells and budget were chosen after H74. Owner decision 2026-11-07: run the fresh-seed confirmation.

**Objective.** Determine whether the H66 24,000-update result on D3 and D5 holds on initialisations, batch orders and training items that no earlier run used.

**Freeze.** Committed before any H81 code or run. Not edited after results; dated addenda only.

## 1. Design

| Item | Value |
|---|---|
| Runs | 10: D3, D5 × seeds 6, 7, 8, 9, 10 |
| Budget | 24,000 updates, as H66 |
| Trainer | `ld_h68.py` code, unchanged; `ld_h81.py` sets `STEPS`, the results folder and the training-data seed only |
| Recipe | unchanged: MT-SUBJ-v3-DIST, H60 ON (λ = 1.0) × BASE, T_GLOBAL, 131,072 items, batch 16, eval every 500 |
| Thresholds and rules | H68 card §5, unchanged |
| Gate | not rerun; the generator is the gated one, and the code asserts its hash |

**What is fresh.** Per run:
- initialisation: `torch.manual_seed(seed)`, seeds 6–10, never used before;
- batch order: `MTv3d-order-<cell>-<seed>`, never used before;
- **training items:** generated from `MTv3d-train-<cell>-H81-d<seed>` instead of `MTv3d-train-<cell>`. Each run has its own 131,072 items.

**What is kept.** The dev split (`MTv3d-dev-<cell>`), the test split (fingerprinted, not evaluated), the DIAG split (`MTv3d-diag-<cell>`) and the query-shuffle seed (`H68-qshuf`). Evaluation is therefore on the same items as H74 and H66, so results are comparable.

**Data audit (frozen).** For every run, the analysis regenerates the fresh training items and checks:
- their fingerprint equals the one the trainer wrote, so the fresh data was really used;
- exact token-sequence overlap with the original `MTv3d-train-<cell>` items, the dev split, the test split and the DIAG split.

Overlap counts are reported. If any fresh training item equals a dev, test or DIAG item, this is an integrity flag (§3) and is returned to the owner.

**Run failure rule.** As H74 and H66: a repeat only if no result json exists, and disclosed. No run is added, dropped or overwritten after results. No budget extension, whatever the curves show.

## 2. Measurements (per run, at update 24,000)

As H74 card §2, §3 and §5 and H66 card §2, with the same definitions and code (`h74_analysis.analyse`, `summary`):
- target-band AUC and CI, frozen class, near AUC;
- localization class on the DIAG split, s, and query-switch main accuracy;
- per-cell values, mean, SD, median, min, max, seed bootstrap CI (`H74-seedboot`) and `k / 5`;
- onset endpoints, censored at 24,000 (secondary);
- cumulative count of runs past their first LEARNABLE checkpoint, every 1,000 updates (secondary).

## 3. Branch rules (mechanical; frozen before viewing)

Let k(c) be the number of LEARNABLE runs of 5 in cell c at update 24,000. **D3 is the primary cell**, because it carries the H66 candidate flag. D5 is secondary.

| Branch | Rule | Label |
|---|---|---|
| C1 | k(D3) ≥ 4 | `FRESH_SEED_CONFIRMED_D3` |
| C2 | 2 ≤ k(D3) ≤ 3 | `PARTIAL_FRESH_SEED_SUPPORT_D3` |
| C3 | k(D3) ≤ 1 | `NOT_CONFIRMED_D3` |

**Added flags, zero or more:**

| Flag | Rule | Meaning |
|---|---|---|
| `D5_MAJORITY` | k(D5) ≥ 4 | D5 reaches the bar that D3 is held to |
| `D5_NONE` | k(D5) = 0 | the H66 D5 result does not carry over |
| `UNLOCALIZED_LEARNER` | a LEARNABLE run whose localization class is not LOCALIZED, or whose query-switch main accuracy is < 0.80 | possible shortcut; returned to the owner run by run |
| `DATA_OVERLAP` | any fresh training item equals a dev, test or DIAG item | integrity; returned to the owner |

**Power, stated in advance.** If each run learns independently with probability p, P(k ≥ 4 of 5) is 0.33 at p = 0.6, 0.74 at p = 0.8 and 0.92 at p = 0.9. So C2 is a likely outcome even when the H66 rate is real, and C1 is not a precise estimate of the rate.

**Pooled report.** H66 and H81 runs on D3 and D5 are also reported together (10 per cell), as description only. The branch uses H81 runs only.

**Claims not allowed.** H81 cannot show:
- a distance effect (D3 against D5 at n = 5 each);
- that H60 is necessary (H60 ON throughout);
- that updates rather than repetition cause escape (H80);
- any mechanism, or anything on L30C, L04A or SF2 / SRx.

C1 makes D3 at 24,000 updates a **fresh-seed-confirmed regime**. That is one of the H52 entry conditions, not H52 entry: the shortcut audit, non-triviality, H60 dependence and a stable comparator are still open.

## 4. Owner return

Every branch stops for the owner. **Not entered:** H52, SFx comparison, H62, FAM5, 22-level, H75, H60 OFF, H77, H80, any further budget.

## 5. Compute

| Stage | Estimate |
|---|---|
| Training: 10 runs, 2 lanes, ≈ 33 min per run | ≈ 2.8 h wall |
| Analysis: 10 checkpoints plus the data audit | ≈ 20 min wall |

Two lanes, 2 threads each, `ulimit -v 3000000`, as H66.
