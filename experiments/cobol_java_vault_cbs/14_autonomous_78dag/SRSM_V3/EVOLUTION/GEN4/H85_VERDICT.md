# H85 two-letter retrieval on MT-SUBJ-v3-DIST-2L: frozen verdict

**Date:** 2026-11-08.

**Provenance:**
- card `1a7de60`; generator, invariant tests and gate wrapper `dc7102c`; trainer wrapper, analysis and driver `012b0e3`;
- gate ALL_PASS `844e415` (`MT_SUBJ_V3D2L_AUDIT_FREEZE.md`);
- `ld_h68.py`, `h74_analysis.py`, `mt_subj_v3.py` and `mt_subj_v3d.py` unchanged;
- 10 / 10 runs exit 0, none repeated;
- results `GEN4/RESULTS_H85/H85_ANALYSIS.json`, checkpoints hashed in `RESULTS_H85/PT_SHA256.json`;
- training fingerprints asserted against the sidecars; test splits fingerprinted, not evaluated.

## Verdict

**Branch: Q3, `TWO_LETTER_NOT_REACHED_D3`.** k2(D3) = 0 of 5.

**Flags:**
- `ONE_LETTER_PLATEAU` on D3 s7, s8, s9 and D5 s7, s8, s9: every LEARNABLE run;
- `D5_2L_NONE`: k2(D5) = 0.

There is no `QUERY_FREE_ROUTE`: `NONE` is at most 0.342 in every run, so the integrity rule is not triggered. There is no `DATA_OVERLAP`: 0 overlaps in all 10 runs.

| Cell | LEARNABLE k | **TWO_LETTER k2** | H81 (v3-DIST) LEARNABLE, for reference only |
|---|---|---|---|
| D3 | 3 / 5 | **0 / 5** | 4 / 5 |
| D5 | 3 / 5 | **0 / 5** | 5 / 5 |

## Runs

Far DIAG main accuracy by queried role, and the query-letter ablation. The one-letter ceilings are 0.50 on H and 2/3 overall.

| Run | far AUC, class, loc | full | acc_H | acc_P1 | acc_P2 | KEEP_1 | KEEP_2 | NONE | first LEARNABLE |
|---|---|---|---|---|---|---|---|---|---|
| D3 s6 | 0.546 N PAR | 0.381 | 0.374 | 0.400 | 0.368 | 0.333 | 0.382 | 0.333 | — |
| D3 s7 | **0.880 L LOC** | 0.651 | 0.497 | 0.956 | 0.489 | 0.336 | 0.651 | 0.335 | 8,000 |
| D3 s8 | **0.721 L LOC** | 0.506 | 0.423 | 0.658 | 0.432 | 0.332 | 0.506 | 0.332 | 23,000 |
| D3 s9 | **0.873 L LOC** | 0.664 | 0.506 | 0.966 | 0.508 | 0.337 | 0.664 | 0.337 | 20,000 |
| D3 s10 | 0.504 N PAR | 0.329 | 0.330 | 0.323 | 0.336 | 0.323 | 0.329 | 0.324 | — |
| D5 s6 | 0.511 N PAR | 0.340 | 0.335 | 0.340 | 0.346 | 0.331 | 0.340 | 0.331 | — |
| D5 s7 | **0.661 L LOC** | 0.499 | 0.444 | 0.606 | 0.449 | 0.328 | 0.499 | 0.328 | 24,000 |
| D5 s8 | **0.861 L LOC** | 0.645 | 0.491 | 0.966 | 0.483 | 0.340 | 0.644 | 0.337 | 18,500 |
| D5 s9 | **0.840 L LOC** | 0.625 | 0.475 | 0.921 | 0.481 | 0.333 | 0.626 | 0.334 | 19,000 |
| D5 s10 | 0.494 N PAR | 0.339 | 0.341 | 0.339 | 0.336 | 0.341 | 0.339 | 0.342 | — |

| Cell | far AUC mean | sd | median | min | max | seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D3 | 0.705 | 0.177 | 0.721 | 0.504 | 0.880 | [0.564, 0.846] |
| D5 | 0.674 | 0.174 | 0.661 | 0.494 | 0.861 | [0.534, 0.808] |

Cumulative LEARNABLE runs (of 10) by checkpoint: 1 from 8,000 to 18,000; 3 at 19,000; 4 at 20,000; 6 at 24,000.

## Reading (description; the branch is the frozen rule)

1. **Every learner is a second-letter matcher.** All six LEARNABLE runs show the exact one-letter pattern of matching letter 2:
   - acc_P1 is high (0.61–0.97), because P1's second letter is unique among the centres;
   - acc_H and acc_P2 are at or below 0.5, because two centres share that letter;
   - `KEEP_2` equals the full accuracy, and `KEEP_1` is chance.

   The best runs (D3 s7, s9, D5 s8) are at the one-letter ceiling: full 0.645–0.664 against 2/3. This is the same letter as in H84 on v3-DIST.
2. **The one-letter route passes the LEARNABLE bar.** As the card anticipated, a one-letter model reaches far AUC 0.84–0.88. So far AUC ≥ 0.65 alone does not separate one-letter from two-letter retrieval on this task. The frozen TWO_LETTER rule (acc_H ≥ 0.80) does.
3. **Learning is later than in H81.** Five of the six learners first reach LEARNABLE at or after 18,500 updates. In H81, by comparison, the median D3 first LEARNABLE was 12,500 (descriptive, different data). Some runs may still be rising at 24,000. Nothing here tests whether two-letter retrieval would appear later.
4. **Localization is intact.** All learners are LOCALIZED (aux head a 0.63–0.65). The band slot is found; the query match within it uses one letter.

## What this shows and does not show

**Shows, in this design:** on MT-SUBJ-v3-DIST-2L, at 24,000 updates with H60 ON, no run learns retrieval that uses both query letters (0 / 10). Every run that learns anything uses the second (final-token) letter only, and stops at the one-letter ceiling. With H84, this suggests that in the H81 regime the learned far "retrieval" is a one-character match against row ids, not a 2-letter id match, on either generator.

**Does not show:**
- **That two-letter retrieval is impossible** for T_GLOBAL or this recipe. The budget is not extended (card §5), and the learners are late.
- Why the second letter is used (no mechanism claim).
- Anything about distance, H60 beyond H83, L30C, L04A or SF2 / SRx. The comparison with H81 is descriptive only.

**H52 status.** Of the H52 entry conditions:
- **non-triviality:** H85 is evidence against non-trivial (2-letter) retrieval in this regime at 24,000;
- **multi-seed regime:** met as a candidate on v3-DIST (H81), where one letter suffices;
- **H60 dependence:** H83, dependent;
- **updates vs repetition:** H80;
- **a stable comparator:** open.

H52 entry, and which generator it would use, are owner decisions. Not entered.

## Disclosures

1. **Gate attempt 1** (2 lanes, ulimit 3 GB) produced no output (memory error). It is disclosed in the audit freeze; attempt 2 passed.
2. **DIAG RNG name.** DIAG uses the name `MTv3d-diag-<cell>` with the 2L generator (card §1); 0 overlap with training.
3. **`UNLOCALIZED_LEARNER` applies only to TWO_LETTER runs** (card §5). With k2 = 0 it cannot fire. All six LEARNABLE runs are LOCALIZED anyway; their query switch is 0.50–0.65, below 0.80, as the one-letter ceiling implies.
4. **Compute.** Training took 2 h 45 min, from 10:50 to 13:35 (estimate 2.7 h). Analysis took 29 min (estimate 30). Maximum lane memory was 762 MB; no OOM. The gate took 1 h 56 min in 1 lane.

## Next

Report to the owner (card §6). Candidates are owner decisions:
- H52 entry, and on which generator;
- a 2L budget extension (for example 48,000 updates; about 5.5 h), to test whether the one-letter plateau turns into two-letter retrieval;
- a recipe change aimed at two-letter matching.
