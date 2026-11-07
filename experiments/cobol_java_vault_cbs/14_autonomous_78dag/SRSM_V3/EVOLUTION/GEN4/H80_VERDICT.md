# H80 updates vs repetition on the H81 regime: frozen verdict

**Date:** 2026-11-08.

**Provenance:**
- card `b7460f7`; wrapper, analysis and driver `bf54c01`; `ld_h68.py`, `ld_h81.py` and `h74_analysis.py` unchanged;
- 10 / 10 runs exit 0, none repeated;
- results `GEN4/RESULTS_H80/H80_ANALYSIS.json`, checkpoints hashed in `RESULTS_H80/PT_SHA256.json`;
- every run's sidecar records n = 262,144 and a fingerprint equal to the regenerated stream; in every run the first 131,072 items equal the paired H81 items (both asserted);
- test splits fingerprinted, not evaluated.

## Verdict

**Branch: U1, `UPDATES_SUFFICIENT_SIGNAL_D3`.** k80(D3) = 4 of 5 LEARNABLE at 24,000 updates with about 1.46 passes per item.

**Flags:** none. k80(D5) = 3 of 5, so neither `D5_U_MAJORITY` (≥ 4) nor `D5_U_NONE` (= 0). No `UNLOCALIZED_LEARNER`: all 7 learners are LOCALIZED with query switch ≥ 0.875. No `DATA_OVERLAP`: 0 overlaps with dev, test and DIAG in all 10 runs; 262,144 unique items per run.

| Cell | H81 (≈ 2.9 passes), LEARNABLE | **H80 (≈ 1.46 passes), LEARNABLE** | H80 fully learned (LEARNABLE, LOCALIZED, qs ≥ 0.80) | H81 fully learned |
|---|---|---|---|---|
| D3 | 4 / 5 | **4 / 5** | 4 / 5 | 3 / 5 |
| D5 | 5 / 5 | **3 / 5** | 3 / 5 | 4 / 5 |

## Runs

Far AUC, class, localization; query-switch accuracy; near AUC; first LEARNABLE checkpoint.

| Run | H80 | H81 class (first LEARNABLE) |
|---|---|---|
| D3 s6 | 0.501 N PAR; 0.337; near 0.663; — | L, PARTIAL (21,500) |
| D3 s7 | **0.997 L LOC**; 0.962; 0.997; 6,500 | L (5,500) |
| D3 s8 | **0.998 L LOC**; 0.970; 0.999; 10,000 | N |
| D3 s9 | **0.985 L LOC**; 0.938; 0.979; 17,000 | L (14,000) |
| D3 s10 | **0.986 L LOC**; 0.930; 0.588; 20,500 | L (11,000) |
| D5 s6 | **0.990 L LOC**; 0.939; 0.928; 19,000 | L (19,500) |
| D5 s7 | 0.499 N UNLOC; 0.333; 0.489; — | L (21,000) |
| D5 s8 | **0.957 L LOC**; 0.875; 0.898; 21,500 | L, qs-flagged (21,500) |
| D5 s9 | **0.998 L LOC**; 0.974; 0.982; 8,000 | L (23,000) |
| D5 s10 | 0.539 N PAR; 0.350; 0.511; — | L (20,500) |

| Cell | mean | sd | median | min | max | seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D3 | 0.893 | 0.219 | 0.986 | 0.501 | 0.998 | [0.697, 0.995] |
| D5 | 0.797 | 0.254 | 0.957 | 0.499 | 0.998 | [0.605, 0.987] |

Cumulative LEARNABLE runs (of 10) by checkpoint: 0 up to 6,000; 3 at 10,000; 3 at 16,000; 5 at 19,000; 7 at 22,000–24,000.

## Secondary observations (description only)

1. **The outcomes are bimodal again.** Every learner is at ≥ 0.957 far AUC and LOCALIZED. Every non-learner is at chance on far (0.499–0.539) with query switch about 0.33.
2. **Seed-level flips are not attributable.** With a larger pool the batches differ from the first update (card §1), so the runs are not path-paired with H81. D3 s8 learns here but not in H81; D3 s6, D5 s7 and D5 s10 learn in H81 but not here. Totals: H81 9 / 10 LEARNABLE, H80 7 / 10; fully learned 7 / 10 in both.
3. **Late escapes remain.** Three of the seven learners reach LEARNABLE after 19,000 (D3 s10, D5 s6, D5 s8). Some H80 non-learners could be escapes truncated at 24,000, as in H66 and H81. That is not tested.
4. **Far before near again.** D3 s10 has far 0.986 with near 0.588. D3 s6 (non-learner) has near 0.663 with far at chance.
5. **D5 s6 onset order.** Its main onset (19,000) is before its aux onset (21,500), lag −2,500. All other learners have aux first.

## What this shows and does not show

**Shows, in this design:** halving the repetition per item to the H74 level, with 24,000 updates unchanged, does not stop D3 far learning in this sample. D3 is 4 / 5, as in H81, and all four learners are fully learned. The step from H74 (12,000 updates) to H66 / H81 (24,000) is therefore not explained by repetition alone, for D3.

**Does not show:**
- **That repetition is irrelevant** (card §3). D5 fell from 5 / 5 to 3 / 5. With n = 5 and P(k ≥ 4) = 0.74 at a true rate of 0.8, that drop is within sampling noise and is not a D5 repetition effect. It is not claimed either way.
- A memorisation mechanism, a distance effect, or anything on H60 beyond H83, L30C, L04A or SF2 / SRx.

**H52 status.** Of the H52 entry conditions:
- **multi-seed regime:** met as a candidate (H81 C1);
- **updates vs repetition:** for D3, the budget effect holds at the H74 repetition level (this test);
- **shortcut audit:** no query-free route (H84), with the W29 task-semantics point (one query letter suffices);
- **H60 dependence:** characterized at this budget (H83, dependent);
- **non-triviality** and **a stable comparator:** open.

H52 entry is an owner decision and is not entered.

## Disclosures

1. **Results folder holds files named `H81_*_train_fp.json`.** The sidecar name comes from the unchanged `ld_h81.py`. They hold the H80 (262,144-item) fingerprints, as the analysis asserts.
2. **`ld_h68.py` result json** records `n_train` 262,144 (checked for D3 s6) and, as always, `"h60": "ON"`, which is correct here.
3. **Compute.** Training took 2 h 43 min (estimate 2.8 h), about 31 min per run. Analysis with the data audit took about 22 min (estimate 30). Maximum lane memory 965 MB, under the 1,400 MB limit; no OOM.

## Next

Report. Under the standing permission, the next step is chosen on the recommendation unless it is H52 entry, a generator or task-semantics change (H85), or another owner-reserved step.
