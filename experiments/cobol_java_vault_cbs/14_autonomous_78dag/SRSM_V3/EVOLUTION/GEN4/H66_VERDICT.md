# H66 budget test on D cells: frozen verdict

**Date:** 2026-11-03.

**Provenance:**
- card `57793d7`; wrapper, analysis and driver `25564f6`; `ld_h68.py` and `h74_analysis.py` unchanged; 15 / 15 runs exit 0, none repeated;
- results `GEN4/RESULTS_H66/H66_ANALYSIS.json`, checkpoints hashed in `RESULTS_H66/PT_SHA256.json`;
- Test splits are fingerprinted and not evaluated.

**Pairing.** Every run repeated its stored H68 / H74 path for the first 12,000 updates exactly (largest far-AUC difference 0.0 over 24 checkpoints, all 15 runs). So each run is the same run, continued.

## Verdict

**Branch: B1, `BUDGET_TRUNCATION_SIGNAL`.** 11 of 15 runs are LEARNABLE at 24,000 updates, against 4 of 15 at 12,000.

**Flags:**
- `CELL_MAJORITY_AT_24K` for D1 (4 / 5) and D3 (4 / 5). These are **candidate** reliable regimes at this budget.
- `LEARNED_RUN_LOST`: none. All 4 runs learned at 12,000 are still LEARNABLE.

| Cell | Distance | LEARNABLE at 12,000 | LEARNABLE at 24,000 | Seeds 2–5 only, at 24,000 |
|---|---|---|---|---|
| D1 | 38–62 | 2 / 5 | **4 / 5** | 3 / 4 |
| D3 | 98–122 | 1 / 5 | **4 / 5** | 3 / 4 |
| D5 | 158–182 | 1 / 5 | 3 / 5 | 2 / 4 |
| All | | 4 / 15 | **11 / 15** | 8 / 12 |

## Cell × seed matrix at 24,000

Each entry: target-band AUC, class (**L** / N), localization class; then query-switch main accuracy (chance 1/3).

| Cell | s1 | s2 | s3 | s4 | s5 |
|---|---|---|---|---|---|
| D1 | **0.998 L LOC**; 0.968 | **0.988 L LOC**; 0.940 | **0.994 L LOC**; 0.954 | **0.997 L LOC**; 0.962 | 0.482 N PAR; 0.334 |
| D3 | **0.990 L LOC**; 0.962 | **0.992 L LOC**; 0.950 | **0.990 L LOC**; 0.948 | **0.992 L LOC**; 0.956 | 0.507 N PAR; 0.333 |
| D5 | **0.987 L LOC**; 0.950 | 0.506 N PAR; 0.335 | **0.997 L LOC**; 0.966 | 0.517 N PAR; 0.338 | **0.995 L LOC**; 0.960 |

Every LEARNABLE run has far AUC ≥ 0.987, is LOCALIZED, and follows a query switch (0.940–0.968). Every other run has far AUC ≤ 0.517. No run is MARGINAL.

## Replication summary at 24,000 (5 seeds; bimodal, so the mean is not a typical run)

| Cell | Mean AUC | SD | Median | Min | Max | Seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D1 | 0.892 | 0.229 | 0.994 | 0.482 | 0.998 | [0.686, 0.997] |
| D3 | 0.894 | 0.216 | 0.990 | 0.507 | 0.992 | [0.701, 0.992] |
| D5 | 0.800 | 0.264 | 0.987 | 0.506 | 0.997 | [0.606, 0.994] |

## Escape over time (secondary)

Cumulative runs past their first LEARNABLE checkpoint, of 15:

| Update | 10k | 11k | 12k | 14k | 15k | 16k | 17k | 18k | 19k | 20k | 22k | 24k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Runs | 1 | 3 | 4 | 4 | 5 | 6 | 7 | 8 | 9 | 9 | 11 | 11 |

- **New escapes keep arriving** from 15,000 to 22,000, with none before 9,500. The curve has not flattened: 4 runs are still on the plateau at 24,000, and more budget might move some of them. No further extension is run (card).
- **Readout lag** (main onset − aux onset) in the 11 learned runs: 0 to 8,000 updates, median 2,000.
- **D3 s3** was the H74 "LOCALIZED, not read" run (a 0.789, m 0.51 at 12,000). It became LEARNABLE at 16,000. This is one case consistent with H76 (readout lag).

## Descriptive observations (after the verdict; not frozen endpoints)

1. **Far can be solved before near.** D5 s1 is LEARNABLE on the far band (0.987, query switch 0.950) with near AUC still 0.509. This contradicts H79 as stated ("solved on both or on neither").
2. **Near can lead far.** D1 s5 and D3 s5 end with near 0.80 and 0.78, rising, and far still at chance. So escape is not one joint event in every run.
3. **Seed pattern is weaker than in H74.** Seed 2 learned D1 and D3; seed 5 learned D5 only. H77 (initialisation dependence) gets no support beyond H74 observation 4.
4. **No sign of overfitting** at about 2.9 passes. Fresh DIAG m equals the dev AUC within 0.006 in every learned run.

## What this shows and does not show

**Shows, in this design:** at 12,000 updates the D cells were mostly truncated, not incapable. With 24,000 updates, most D1 and D3 runs and 3 of 5 D5 runs learn far evidence. They hold up on fresh generated items and follow query switches. This includes distances 98–122 and 158–182.

**Does not show:**
- **No fresh-seed confirmation.** These are the H74 seeds and data, continued. D1, D3 and D5 were picked after H74, and the budget was chosen after H74. Seed 1 was selected because it was positive.
- **No distance effect.** D5's 3 / 5 against 4 / 5 is not a difference that 5 seeds can resolve.
- **Updates and repetition are confounded.** The ×2 budget also doubles passes over the same 131,072 items.
- **H60 necessity** is not tested; H60 was ON throughout.
- **Nothing about L30C, L04A or any SF2 / SRx comparison.** No mechanism claim. **H52 stays closed.**

## Disclosures

1. **Scope.** The H66 backlog entry named ×4–×8 on L04A. This test was ×2 on D1, D3 and D5 (card scope note).
2. **Observations are post hoc** and not part of any branch. No significance test was run.
3. **Compute.** Training took 4 h 10 min (estimate 4.5 h), about 32 min per run. D5 s5 ran alone at the end, in 22.5 min. Analysis took 22 min (estimate 25). No OOM, reboot or container loss; maximum lane memory 771 MB.

## Next

Stop for the owner. Not entered: H52, SFx comparison, H62, FAM5, 22-level, H75, H60 OFF, H77, any further budget.
