# H80 updates vs repetition on the H81 regime: card (FROZEN before any H80 run)

**Trigger.** H66 and H81 learned far evidence at 24,000 updates, but each training item was seen about 2.9 times. H74 at 12,000 updates saw each about 1.46 times. The budget effect therefore mixes more updates with more repetition (backlog H80). H83 `38aa24a` closed the H60 OFF question at this budget. Owner standing permission (2026-11-07): Claude chooses the recommended step, which is H80.

**Objective.** Determine whether the 24,000-update result holds when the repetition per item is halved to the H74 level, with the number of updates unchanged.

**Freeze.** Committed before any H80 code or run. Not edited after results; dated addenda only.

## 1. Design

| Item | Value |
|---|---|
| Runs | 10: D3, D5 × seeds 6, 7, 8, 9, 10 |
| Only change | **262,144 training items** (H81: 131,072); about 1.46 passes in 24,000 updates of batch 16 (H81: about 2.9) |
| Budget | 24,000 updates, as H81 |
| Recipe | as H81: H60 ON (λ = 1.0) × BASE, T_GLOBAL; same init seed and order RNG name |
| Training items | the H81 stream `MTv3d-train-<cell>-H81-d<seed>`, extended to 262,144 items. The first 131,072 are exactly the H81 items (checked) |
| Trainer | `ld_h68.py` code, unchanged, through `ld_h81.py` unchanged; `ld_h80.py` sets only `N_TRAIN` and the results folder |
| Evaluation | dev, DIAG and query-shuffle seed unchanged |

**Pairing.** With a larger pool, the batch sampler draws different batches from the first update, so the runs are not path-paired with H81. They are paired only by seed, initialisation and the shared first half of the items.

**Memory.** The frozen `mt_subj.py` stops a run above 1,400 MB RSS. The expected RSS is about 1.05 GB. A smoke run before launch measures it, writing to the scratchpad and not counted as a result. If a run stops on the RSS limit, that is a run failure: disclosed, and repeated only if no result json exists.

**Run failure rule.** As H81. No budget extension.

## 2. Measurements

As H81 §2: per run, target-band AUC and CI, frozen class, near AUC, aux-head localization class, query-switch main accuracy and onset (secondary); per cell, `k / 5` and the summary statistics. Fresh items are audited for overlap with dev, test and DIAG, as in H81.

## 3. Branch rules (mechanical; frozen before viewing)

Let k80(c) be the LEARNABLE count of 5 in cell c at 24,000. **D3 is the primary cell.** Comparator: H81, where D3 was 4 / 5 and D5 5 / 5.

| Branch | Rule | Label |
|---|---|---|
| U1 | k80(D3) ≥ 4 | `UPDATES_SUFFICIENT_SIGNAL_D3` |
| U2 | 2 ≤ k80(D3) ≤ 3 | `REPETITION_INCONCLUSIVE_D3` |
| U3 | k80(D3) ≤ 1 | `REPETITION_DEPENDENCE_SIGNAL_D3` |

**Added flags:**

| Flag | Rule |
|---|---|
| `D5_U_MAJORITY` | k80(D5) ≥ 4 |
| `D5_U_NONE` | k80(D5) = 0 |
| `UNLOCALIZED_LEARNER` | a LEARNABLE run not LOCALIZED (aux head) or with query switch < 0.80; reported run by run |
| `DATA_OVERLAP` | any training item equals a dev, test or DIAG item |

**Power.** As H81, P(k ≥ 4 of 5) is 0.74 at a true rate of 0.8. U2 is likely even with no repetition effect.

**Claims not allowed:**
- U1 does not show that repetition is irrelevant, only that halving it does not stop learning in this sample.
- U3 is dependence at this item count, not a mechanism such as memorisation.
- Also not allowed: distance effect, H60 claims beyond H83, L30C, L04A or SF2 / SRx. H52 stays closed.

## 4. Next

Report. The next step is chosen on the recommendation under the standing permission, unless it is H52 entry, a generator or task-semantics change (H85), or another owner-reserved step.

## 5. Compute

| Stage | Estimate |
|---|---|
| Training: 10 runs, 2 lanes, ≈ 33 min per run (data generation about 30 s longer) | ≈ 2.8 h wall |
| Analysis with data audit (262,144 items per run) | ≈ 30 min wall |
