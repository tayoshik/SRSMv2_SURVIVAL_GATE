# H88 speed trial: main runs not started (budget rule), 2026-11-08

**Provenance:** card `dd44629`; code `774bf09`; trial `RESULTS_H88/H88_TRIAL.json`, `trial.log`, `run.log`. Trial model in the scratchpad (seed 10, discarded; its accuracy is not used).

**Outcome: `NOT_STARTED`.** By the frozen rule (card §2), the main runs did not start. No seeds or updates were changed.

| Check | Value | Rule |
|---|---|---|
| Compatibility | ok: both blocks `SF2Attention`; z [16, 64]; losses finite (main 1.19, aux 3.53); salience gradients 0.38 and 0.26; aux-head gradient 65.6 | must pass: **pass** |
| 500-update segment (incl. 1 dev eval) | 108 s and 108 s | — |
| Fixed cost (data, fingerprint, bootstrap, save) | 37 s | — |
| Analysis per run (h74 analyse + role / ablation measure, 2 threads) | 931 s (15.5 min) | — |
| **Per-run estimate** | 0.6 + 48 × 1.8 + 15.5 = **102.5 min** | ≤ 80 min: **fail** |
| Max RSS | **1,405 MB** | ≤ 1,400 MB: **fail** (by 5 MB) |
| Trial wall time | 19.7 min | cap 20 min: within |

**Notes:**
- Training alone is 86 min per run at 2 threads, so the limit fails even without analysis. The pre-registration estimate of about 72 min (half the 48,000 estimate, from GEN3 timings) was low.
- The RSS value includes the compatibility model built in the same process, so a main run may be slightly lower. However, `ld_h68.py` stops a run when RSS exceeds 1,400 MB (`mt_subj.RSS_LIMIT_MB`), so a main run at this level could be stopped by the guard.
- Parameter counts: SF2 144,979 and TG 128,323 (recorded, as the card requires).

**Next.** Any change (budget, RSS guard, threads, seeds or updates) is a new registration. A total above 6 h is an owner decision. Returned to the owner.
