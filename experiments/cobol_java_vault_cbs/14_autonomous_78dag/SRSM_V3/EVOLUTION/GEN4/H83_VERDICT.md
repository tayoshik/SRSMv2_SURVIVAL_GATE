# H83 H60 OFF control on the H81 regime: frozen verdict

**Date:** 2026-11-08.

**Provenance:**
- card `c992d49`; wrapper, analysis and driver `cea1afd`; `ld_h68.py`, `ld_h81.py` and `h74_analysis.py` unchanged;
- 10 / 10 runs exit 0, none repeated;
- results `GEN4/RESULTS_H83/H83_ANALYSIS.json`, checkpoints hashed in `RESULTS_H83/PT_SHA256.json`;
- every run's sidecar records `h60 OFF, λ = 0`, and every run's training-item fingerprint equals its paired H81 run (both asserted);
- test splits fingerprinted, not evaluated.

## Verdict

**Branch: P3, `H60_DEPENDENCE_SIGNAL_D3`.** k_OFF(D3) = 0 of 5. **Flag:** `D5_OFF_NONE`, k_OFF(D5) = 0 of 5. No `UNLOCALIZED_LEARNER` or `OFF_ONLY_LEARNER`.

| Cell | ON (H81), LEARNABLE | OFF (H83), LEARNABLE | OFF far AUC: mean (min–max) | OFF seed-boot 95% CI |
|---|---|---|---|---|
| D3 | 4 / 5 | **0 / 5** | 0.519 (0.504–0.539) | [0.507, 0.530] |
| D5 | 5 / 5 | **0 / 5** | 0.491 (0.474–0.512) | [0.481, 0.502] |

**Paired by seed.** The training items, initialisation and batch order are identical, and only λ differs. Every ON learner (9 runs) has an OFF partner that is NOT_LEARNABLE. D3 s8 is NOT_LEARNABLE in both.

## OFF runs (secondary)

| Measure | OFF runs (10) | Paired ON runs, same probe (10) |
|---|---|---|
| Far AUC at 24,000 | 0.474–0.539 | 0.518–0.997 |
| Best far AUC over all checkpoints | 0.514–0.551 | — |
| Near AUC at 24,000 | 0.494–0.524 | 0.483–0.999 |
| Query-switch main accuracy | 0.332–0.336 | 0.341–0.969 |
| Probe localization class | UNLOCALIZED in all 10 | LOCALIZED 7, PARTIAL 3 |
| Probe a (evidence-slot top-1 on target items) | 0.064–0.132 | 0.475–0.966 |
| Probe fit top-1 on its own fit items | 0.112–0.119 | 0.384–0.963 |

- **OFF runs learn nothing measurable.** Far and near both stay at chance for all 24,000 updates. No run departs (departure needs far ≥ 0.55 at two consecutive checkpoints), and the cumulative LEARNABLE count is 0 at every checkpoint.
- **Probe readout.** Probe fit accuracy is about 0.11. That is about what knowing only which half (near band or target band) the evidence is in gives, about 0.1, against 1/30 for no information. So the OFF state z does not carry the evidence slot. In ON runs the same probe reads it (fit 0.95–0.96 in fully learned runs).
- **Probe check on ON runs.** The probe gives the same localization picture as the aux head for the fully learned ON runs (a 0.938–0.966). For D3 s6 it also agrees (PARTIAL, a 0.475 vs aux 0.466). The ON non-learner D3 s8 is probe-PARTIAL (a 0.551). This matches the H74 "localizes, not read" state; it is description only.

## What this shows and does not show

**Shows, in this design:** at 24,000 updates on MT-SUBJ-v3-DIST, with T_GLOBAL and BASE, the H81 result depends on H60. Removing the aux slot loss, with everything else paired, takes D3 from 4 / 5 to 0 / 5 and D5 from 5 / 5 to 0 / 5. Without it, the model does not learn the near band either.

**Does not show:**
- **That H60 is necessary in general.** OFF might escape with more updates. H66 showed that the budget matters, and the card bars an extension here. This is "dependence at 24,000", not "impossible without H60".
- **Why** the aux loss helps (no mechanism claim).
- Anything on L30C, L04A, SF2 / SRx, or a distance effect.

**H52 status.** Of the H52 entry conditions:
- **multi-seed regime:** met as a candidate (H81 C1);
- **shortcut audit:** no query-free route (H84), but there is a task-semantics point (W29: one query letter suffices);
- **H60 dependence:** now characterized at this budget (dependent);
- **non-triviality** and **a stable comparator:** open.

H52 entry is an owner decision and is not entered.

## Disclosures

1. **`ld_h68.py` writes `"h60": "ON"`** in every H83 result json. That field is wrong for H83, as disclosed in the card; the sidecars hold the real setting.
2. **The probe is a new measure** (card §2). Its classes are not the frozen aux-head classes of earlier tests.
3. **Compute.** Training took 2 h 42 min (estimate 2.7 h), about 31 min per run. Analysis with 20 probe fits took 37 min (estimate 40). Maximum lane memory 760 MB; no OOM.

## Next

Report. Under the standing permission, the next step is chosen on the recommendation unless it is H52 entry or another owner-reserved step.
