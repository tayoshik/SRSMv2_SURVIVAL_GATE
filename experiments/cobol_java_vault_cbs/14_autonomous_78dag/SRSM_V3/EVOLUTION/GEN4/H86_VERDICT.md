# H86 two-letter retrieval with a doubled budget on MT-SUBJ-v3-DIST-2L: frozen verdict

**Date:** 2026-11-08.

**Provenance:**
- card `c48ef9d`; trainer wrapper, analysis and driver `7de6da2`;
- generator and gate as H85 (gate ALL_PASS `844e415`);
- `ld_h68.py`, `ld_h85.py`, `h85_analysis.py`, `h74_analysis.py`, `mt_subj_v3.py`, `mt_subj_v3d.py` and `mt_subj_v3d2l.py` unchanged;
- 10 / 10 runs exit 0, none repeated;
- results `GEN4/RESULTS_H86/H86_ANALYSIS.json`, checkpoints hashed in `RESULTS_H86/PT_SHA256.json`;
- training fingerprints asserted against the H85 sidecars (the same items); test splits fingerprinted, not evaluated.

## Verdict

**Branch: R3, `ONE_LETTER_PERSISTS_D3`.** k2_48(D3) = 0 of 5.

**Flags:**
- `ONE_LETTER_PLATEAU` on D3 s6, s7, s8, s9 and D5 s6, s7, s8, s9, s10: every LEARNABLE run;
- `D5_2L_NONE`: k2_48(D5) = 0;
- `PATH_MISMATCH` on D5 s10 (see Disclosure 1).

There is no `QUERY_FREE_ROUTE`: `NONE` is at most 0.343 in every run, so the integrity rule is not triggered. There is no `DATA_OVERLAP`: 0 overlaps in all 10 runs. `UNLOCALIZED_LEARNER` cannot fire with k2 = 0.

| Cell | LEARNABLE k (48,000) | **TWO_LETTER k2** | H85 (24,000) LEARNABLE / TWO_LETTER |
|---|---|---|---|
| D3 | 4 / 5 | **0 / 5** | 3 / 5, 0 / 5 |
| D5 | 5 / 5 | **0 / 5** | 3 / 5, 0 / 5 |

## Runs

At 48,000 updates; far DIAG main accuracy by queried role and the query-letter ablation. The one-letter ceilings are 0.50 on H and 2/3 overall. Transition is from H85 at 24,000.

| Run | far AUC, class, loc | full | acc_H | acc_P1 | acc_P2 | KEEP_1 | KEEP_2 | NONE | first LEARNABLE | transition |
|---|---|---|---|---|---|---|---|---|---|---|
| D3 s6 | 0.689 L PAR | 0.529 | 0.459 | 0.668 | 0.456 | 0.340 | 0.530 | 0.340 | 44,500 | NEW_ONE_LETTER |
| D3 s7 | **0.940 L LOC** | 0.780 | 0.678 | 0.956 | 0.700 | 0.349 | 0.617 | 0.327 | 8,000 | ONE_LETTER_PERSISTS |
| D3 s8 | **0.869 L LOC** | 0.661 | 0.501 | 0.965 | 0.507 | 0.334 | 0.661 | 0.334 | 23,000 | ONE_LETTER_PERSISTS |
| D3 s9 | **0.881 L LOC** | 0.652 | 0.480 | 0.967 | 0.497 | 0.337 | 0.652 | 0.338 | 20,000 | ONE_LETTER_PERSISTS |
| D3 s10 | 0.518 N PAR | 0.341 | 0.340 | 0.347 | 0.337 | 0.341 | 0.340 | 0.339 | — | STILL_NONE |
| D5 s6 | **0.872 L LOC** | 0.647 | 0.497 | 0.956 | 0.490 | 0.335 | 0.647 | 0.335 | 31,500 | NEW_ONE_LETTER |
| D5 s7 | **0.865 L LOC** | 0.632 | 0.499 | 0.921 | 0.478 | 0.333 | 0.632 | 0.334 | 24,000 | ONE_LETTER_PERSISTS |
| D5 s8 | **0.949 L LOC** | 0.781 | 0.691 | 0.962 | 0.691 | 0.370 | 0.601 | 0.336 | 18,500 | ONE_LETTER_PERSISTS |
| D5 s9 | **0.877 L LOC** | 0.653 | 0.496 | 0.976 | 0.489 | 0.335 | 0.653 | 0.334 | 19,000 | ONE_LETTER_PERSISTS |
| D5 s10 | 0.727 L LOC | 0.521 | 0.454 | 0.662 | 0.447 | 0.343 | 0.520 | 0.343 | 45,000 | NEW_ONE_LETTER (path mismatch) |

| Cell | far AUC mean | sd | median | min | max | seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D3 | 0.779 | 0.174 | 0.869 | 0.518 | 0.940 | [0.625, 0.902] |
| D5 | 0.858 | 0.081 | 0.872 | 0.727 | 0.949 | [0.786, 0.916] |

Cumulative LEARNABLE runs (of 10) by checkpoint: 6 at 24,000; 7 from 32,000; 9 from 45,000 to 48,000.

## Reading (description; the branch is the frozen rule)

1. **Doubling the budget adds learners, all one-letter.** Three more runs become LEARNABLE (D3 s6, D5 s6, D5 s10), and none regresses. All 9 learners keep the letter-2 pattern: acc_P1 0.66–0.98, acc_H ≤ 0.69, KEEP_1 near chance.
2. **Two runs move past the one-letter ceiling, short of the TWO_LETTER bar.** D3 s7 and D5 s8 (the two earliest learners) reach full 0.78, above the 2/3 one-letter ceiling. Their acc_H is 0.68–0.69, above the 0.50 ceiling, and KEEP_2 (0.60–0.62) is now below full. So in these two runs letter 1 contributes to the answer. Neither reaches acc_H ≥ 0.80, so by the frozen rule they are not TWO_LETTER. This is a secondary observation and does not change the branch.
3. **The other learners stay at the one-letter pattern exactly** (KEEP_2 = full, acc_H ≈ 0.50), including D3 s8 and s9 and D5 s7 and s9, which were LEARNABLE for 24,000–28,000 further updates.

## What this shows and does not show

**Shows, in this design:** on MT-SUBJ-v3-DIST-2L with H60 ON, doubling the budget to 48,000 updates does not produce two-letter retrieval by the frozen rule (0 / 10). It makes more runs learn the one-letter route (9 / 10). In the two earliest learners, a partial use of letter 1 appears by 48,000.

**Does not show:**
- **That two-letter retrieval is impossible.** R3 is "not at 48,000". Point 2 leaves open whether a longer budget would carry D3 s7 and D5 s8 further; that is not tested.
- Why letter 2 is used, or why letter 1 starts to be used in two runs (no mechanism claim; H87 measures the state).
- Anything about distance, H60 beyond H83, L30C, L04A or SF2 / SRx. **H52 stays closed.**

## Disclosures

1. **`PATH_MISMATCH` on D5 s10.** The training data fingerprint equals H85 (the same 131,072 items). The curves differ from the first checkpoint (step 500) by float rounding only, for example train main loss 1.1057993 vs 1.1057994. The difference grows chaotically: by 24,000, H85 D5 s10 was NOT_LEARNABLE (far 0.494), while the H86 path is at max over checkpoints 0.727 by 48,000 (maximum curve difference over the first 48 checkpoints 0.066).
   - The other 9 runs match H85 exactly (difference 0.0).
   - So training is not bit-deterministic in every run. The H82 observation (difference 0.0) does not hold universally.
   - Per the card, the D5 s10 result at 48,000 counts, and its "NEW_ONE_LETTER" transition is not a within-run continuation. The branch does not depend on it (D3 is primary, and D5 s10 is not TWO_LETTER).
   - Float nondeterminism of this kind is an instance of the IPER R-layer point: with no proven gap, rounding can flip a learn / not-learn outcome.
2. **D3 s6 is LEARNABLE but PARTIAL** (aux a 0.518, main accuracy vs variant oracle 0.531). `UNLOCALIZED_LEARNER` applies only to TWO_LETTER runs (card), so it is not flagged.
3. **Compute.** Training took 4 h 44 min, from 14:46 to 19:30 (estimate 5.3 h). Analysis took 25 min (estimate 30). Maximum lane memory was 769 MB; no OOM.

## Next

Report (card §4). H87 (the IPER state-collision diagnostic, frozen `4a28404`, `512834d`) runs now on the H85 and H86 checkpoints. The next step after H87 is chosen on the recommendation under the standing permission, unless it is owner-reserved (H52 entry, a generator change, compute far above about 6 h).
