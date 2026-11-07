# H81 fresh-seed confirmation at 24,000 updates: frozen verdict

**Date:** 2026-11-07.

**Provenance:**
- card `dfa554d`; wrapper, analysis and driver `374c553`; `ld_h68.py` and `h74_analysis.py` unchanged; 10 / 10 runs exit 0, none repeated;
- results `GEN4/RESULTS_H81/H81_ANALYSIS.json`, checkpoints hashed in `RESULTS_H81/PT_SHA256.json`;
- Test splits are fingerprinted and not evaluated.

**Data audit.** For all 10 runs, the training-item fingerprint written by the trainer matches the regenerated fresh items. Each run has 131,072 unique items, with **0** exact overlaps with the original training items, the dev split, the test split and the DIAG split. `DATA_OVERLAP` is not raised.

## Verdict

**Branch: C1, `FRESH_SEED_CONFIRMED_D3`.** k(D3) = 4 of 5 LEARNABLE at 24,000 updates, on fresh initialisations, batch orders and training items.

**Flags:**
- `D5_MAJORITY`: k(D5) = 5 of 5.
- `UNLOCALIZED_LEARNER` on **D3 s6** and **D5 s8** (below). Under card §3 these are returned to the owner run by run.

**The C1 count includes a flagged run.** D3 s6 is LEARNABLE but PARTIAL in localization, with query-switch accuracy 0.496. Counting only runs that are LEARNABLE, LOCALIZED and at least 0.80 on query switch gives D3 3 / 5 and D5 4 / 5. The branch rule counts LEARNABLE runs, so C1 stands as frozen. It is not changed in either direction.

| Cell | Distance | LEARNABLE, H81 (fresh) | Also LOCALIZED and query switch ≥ 0.80 | H66 (H74 seeds) | Pooled, descriptive |
|---|---|---|---|---|---|
| D3 | 98–122 | **4 / 5** | 3 / 5 | 4 / 5 | 8 / 10 |
| D5 | 158–182 | **5 / 5** | 4 / 5 | 3 / 5 | 8 / 10 |

## Run matrix at 24,000

Each entry gives target-band AUC, class (**L** / N) and localization class, then query-switch main accuracy (chance 1/3), then near AUC.

| Cell | s6 | s7 | s8 | s9 | s10 |
|---|---|---|---|---|---|
| D3 | **0.744 L PAR**; 0.496; near 0.483 ⚑ | **0.992 L LOC**; 0.956; 0.994 | 0.518 N PAR; 0.341; 0.505 | **0.996 L LOC**; 0.969; 0.880 | **0.997 L LOC**; 0.953; 0.999 |
| D5 | **0.985 L LOC**; 0.933; 0.986 | **0.987 L LOC**; 0.908; 0.992 | **0.747 L LOC**; 0.536; 0.687 ⚑ | **0.973 L LOC**; 0.882; 0.572 | **0.995 L LOC**; 0.958; 0.982 |

⚑ = `UNLOCALIZED_LEARNER`.

Seven runs are fully learned: far AUC ≥ 0.973, LOCALIZED, and query switch 0.882–0.969. The two flagged runs are at about 0.745. D3 s8 is at chance.

## The two flagged runs (secondary; description only)

Both are **late escapes still rising at the cutoff**. Their first LEARNABLE checkpoint is at 21,500 for both.

| Update | 19,500 | 20,500 | 21,500 | 22,500 | 23,500 | 24,000 |
|---|---|---|---|---|---|---|
| D3 s6 far AUC | 0.548 | 0.623 | 0.652 | 0.705 | 0.732 | 0.744 |
| D5 s8 far AUC | 0.562 | 0.615 | 0.681 | 0.702 | 0.735 | 0.747 |

- **D3 s6:** the aux loss never reached the onset bar (last values 1.1–1.5), and a = 0.466. Far AUC rose on fresh DIAG items (m = 0.726) with near still at chance (0.483), and query switch is 0.496.
- **D5 s8:** LOCALIZED (s = 0.644, Δ = 0.371), with the aux loss down to about 0.45 and near rising (0.687). Its flag comes from query switch 0.536 < 0.80 only.

**Reading:** these look like runs caught mid-transition at 24,000, not like a stable shortcut. That reading is post hoc. The card bars further budget, so it is not tested here. The flags stand.

## Replication summary (H81 runs only; bimodal, so the mean is not a typical run)

| Cell | Mean AUC | SD | Median | Min | Max | Seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D3 | 0.849 | 0.215 | 0.992 | 0.518 | 0.997 | [0.659, 0.996] |
| D5 | 0.937 | 0.107 | 0.985 | 0.747 | 0.995 | [0.842, 0.990] |

## Escape over time (secondary)

Cumulative runs past their first LEARNABLE checkpoint, of 10:

| Update | 6k | 11k | 14k | 20k | 21k | 22k | 23k | 24k |
|---|---|---|---|---|---|---|---|---|
| Runs | 1 | 2 | 3 | 4 | 6 | 8 | 9 | 9 |

- **All five D5 runs escape late,** with first LEARNABLE checkpoints from 19,500 to 23,000. At 12,000 updates every D5 run would have been NOT_LEARNABLE. This matches H66: 12,000 was a truncation.
- **D3 escapes are spread out:** 5,500, 11,000, 14,000 and 21,500.
- Readout lag, where both onsets exist: −2,000 to 5,500, median 1,500 (8 runs).

## Descriptive observations (after the verdict; not frozen endpoints)

1. **Far before near again.** D5 s9 solves far (0.973, query switch 0.882) with near at 0.572. D3 s6 has far 0.744 with near at chance. Together with H66 D5 s1, this is three runs against H79.
2. **D5 looks no harder than D3 at this budget.** It just escapes later. Here D5 is 5 / 5 and D3 is 4 / 5. Pooled, both are 8 / 10. With n = 5 per cell this is not a distance result.
3. **Fresh data did not lower the rate.** The H74-data runs (H66) and the fresh-data runs (H81) give similar counts. So the H66 result was not specific to one training set.

## What this shows and does not show

**Shows, in this design:** at 24,000 updates, with H60 ON, T_GLOBAL learns far evidence on D3 (98–122) in most fresh-seed, fresh-data runs. The runs that fully learn hold up on fresh generated items and follow query switches. The same holds for D5 (158–182) in this sample. One of the four D3 learners, D3 s6, is flagged and only partly learned.

**Does not show:**
- **H60 necessity.** H60 was ON throughout. This is now the most direct open question for this regime.
- **Updates rather than repetition** (H80). About 2.9 passes in every run.
- **A distance effect,** or a difference between D3 and D5.
- **Anything about L30C, L04A or any SF2 / SRx comparison,** and no mechanism claim.
- **H52 entry.** C1 meets one H52 entry condition, a multi-seed regime, as a candidate with the flag above. Still open: the shortcut audit (now including the two flagged runs), non-triviality, H60 dependence and a stable comparator. **H52 stays closed.**

## Disclosures

1. **Cells and budget** come from H66, which was itself chosen after H74. H81 fixes the seeds and data but not that selection.
2. **The power statement** in card §3 holds. At a true rate of 0.8, C1 had probability 0.74.
3. **Observations are post hoc** and not part of any branch. No significance test was run.
4. **Compute.** Training took 2 h 56 min (estimate 2.8 h), about 33 min per run. Analysis with the data audit took about 19 min (estimate 20). No OOM, reboot or container loss; maximum lane memory 758 MB.

## Next

Stop for the owner: card §3 returns `UNLOCALIZED_LEARNER` to the owner. The standing permission to choose recommended steps does not cover shortcut flags. **Not entered:** H52, SFx comparison, H62, FAM5, 22-level, H75, H60 OFF, H77, H80, any further budget.
