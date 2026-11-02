# H68 distance ladder: frozen verdict

**Date:** 2026-11-02.

**Status:** descriptive diagnostic. Seed 1, one run per cell, H60 ON × BASE. Changes no earlier verdict.

**Provenance:**
- card `9129035`; gate ALL_PASS, `2498a0c`; every cell run once;
- results `GEN4/RESULTS_H68/` (`H68_ANALYSIS.json`, per-cell json and logs, `PT_SHA256.json`);
- Test splits are fingerprinted and **not evaluated**.

## Verdict

- **Outcome (card §6): `NON_MONOTONE`.** D1 is not LOCALIZED, and D2 and D3, which follow it, are.
- **First failure:** D1, for both localization and performance. No distance interval can be reported, because no earlier band passed.
- **Owner stop:** D3 is LEARNABLE, so **a clean far-learnable regime is found**. D2 is a clean intermediate regime. No replication or further run is started.

## Primary (dev-eval, final checkpoint)

| Cell | Distance | Target-band AUC [95% CI] | Near AUC | Dev loss | Share | Class |
|---|---|---|---|---|---|---|
| D1 | 38–62 | 0.512 [0.487, 0.539] | 0.526 | 1.097 | 0.514 | NOT_LEARNABLE |
| D2 | 68–92 | **0.987** [0.981, 0.993] | 0.994 | 0.172 | 0.343 | **LEARNABLE** |
| D3 | 98–122 | **0.983** [0.976, 0.989] | 0.974 | 0.267 | 0.346 | **LEARNABLE** |
| D4 | 128–152 | 0.508 [0.482, 0.534] | 0.571 | 1.094 | 0.717 | NOT_LEARNABLE |
| D5 | 158–182 | 0.528 [0.502, 0.553] | 0.493 | 1.104 | 0.526 | NOT_LEARNABLE |

## Secondary localization (fresh DIAG split, 20,000 items per cell)

| Cell | a (top-1) | b (QSHUF) | Δ | s (query switch) | Top-3 | m (main AUC) | Main acc. vs variant oracle | Near top-1 | Class |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 0.592 | 0.234 | 0.358 | 0.5986 | 0.941 | 0.502 | 0.330 | 0.918 | PARTIAL |
| D2 | 0.939 | 0.189 | 0.751 | 0.940 | 0.998 | 0.991 | 0.958 | 0.936 | **LOCALIZED** |
| D3 | 0.931 | 0.177 | 0.755 | 0.931 | 0.999 | 0.987 | 0.917 | 0.929 | **LOCALIZED** |
| D4 | 0.585 | 0.258 | 0.327 | 0.589 | 0.942 | 0.499 | 0.336 | 0.856 | PARTIAL |
| D5 | 0.263 | 0.265 | −0.002 | 0.267 | 0.753 | 0.497 | 0.331 | 0.435 | UNLOCALIZED |

**Reference values:** chance 1/30 = 0.033; band only 0.200; band + verb prior ≈ 0.265; query-switch chance 1/3.

D5's a (0.263) is the band + verb prior. It shows no query-following in the target band.

## Is D2 / D3 real query-conditioned learning?

The evidence on this run supports it:
- DIAG main AUC reproduces the dev value on 20,000 fresh items (0.991, 0.987).
- With the same document and the query changed to each of the 3 centres, the main head matches the changed oracle answer 0.958 and 0.917 of the time (chance 1/3). The same measure is about 0.33 in the three failed cells.
- The D2 and D3 gate configs PASS (max AUC 0.5103 and 0.5087).

**No mechanism is claimed.** This is not a claim that an induction-head circuit or query-matching mechanism formed, and it is not an architecture result. H60 ON was fixed, so it belongs to `SUPERVISION_STRUCTURE_SIGNAL` territory. There is no H60 OFF cell, so whether supervision is required is not measured.

## Learning curves (read after the verdict; descriptive only)

| Cell | Far AUC first ≥ 0.65 (1,000-step grid) | Near AUC first ≥ 0.65 | State at step 12,000 |
|---|---|---|---|
| D2 | 7,000 | 9,000 | solved |
| D3 | 10,000 | 11,000 | solved; near still rising |
| D1 | never | never | main flat; single-batch aux loss 0.68 at the end |
| D4 | never | never | near 0.571, rising only at the last checkpoint; aux loss 0.44 |
| D5 | never | never | flat; aux loss 1.20 |

- In D2 and D3 the transition is abrupt: main AUC stays near chance, then rises within about 3,000 steps. The aux loss falls first.
- D2 and D3 solve far before near. L30C × ON × BASE showed the opposite: near solved, far not.
- D1 and D4 end with aux a ≈ 0.59 and m ≈ 0.50. They may have stopped partway through the same sequence: the run ended at 12,000 updates. **This is a reading of the curves, not a tested result.** Aux losses here are single-batch and noisy, and no run was extended.

## H68 hypothesis

- **Expected signature not observed.** Performance was not high at the shortest band and did not fall steadily with distance.
- **Falsifier not met.** Target-band AUC spans 0.508–0.987 across cells, far beyond 0.05.
- **Reading.** Distance as an ordered cause is **not supported** on this seed. With one seed per cell, a distance effect cannot be separated from variation in when the plateau breaks. So D1, D4 and D5 are not evidence of a limit at their distances, and D2 and D3 are not evidence that those distances are easier.

## What this does not show

- **Not an L30C result.** D3 is not a replication of L30C (card §1). The frozen L30C × H60 × H64 classes stay NOT_LEARNABLE and `H60_H64_DIAGNOSTICS_INSUFFICIENT` stands.
- **Band width and per-slot exposure are confounded with the regime.** A target band of 5 slots instead of 16 places the queried evidence in a given target slot about 3.2× as often (about 0.10 vs 0.03), which equals the near band's rate.
- **Not a robust regime.** One seed, abrupt transition, and two neighbouring cells fail. Nothing says D3 would be LEARNABLE on another seed.
- **No H52 or SFx entry, and no SF3 / SF4 promotion,** follows from this verdict alone.

## Disclosures

1. **D1 falls short of LOCALIZED by 0.0014.** s = 0.5986 against the 0.60 bar, with a 95% CI of [0.593, 0.604]. The frozen rule stands: D1 is PARTIAL and the outcome is `NON_MONOTONE`. If D1 had reached the bar, the localization outcome would have read `DISTANCE_TRANSITION_FOUND`. The performance result would not change: D1 stays NOT_LEARNABLE, before LEARNABLE D2 and D3.
2. **Curves.** The curves were read after the classes were final. They were not used for any class.
3. **Compute.** Training took 43 min and the analysis about 7 min, against the addendum's 30–35 min and the card's ≈ 10 min for the analysis. Wall time only. Each cell took about 15 min in two lanes; D5 took 9 min 18 s, of which most ran alone after D3 ended.
4. **Environment.** No OOM and no reboot during training. Containers stayed up; maximum lane memory was about 750 MB for D3.

## Next

Stop for the owner. No follow-up run, replication, Test evaluation, H65, H62, H52 or SFx work starts without approval.

## Addendum (2026-11-02, after H74)

The owner first classed this result as `CLEAN_FAR_LEARNABILITY_SIGNAL — SINGLE TRAINING SEED`. H74 (`GEN4/H74_VERDICT.md`) gives `NON_REPLICATED_DISCOVERY_SIGNAL` with `DISTANCE_PATTERN_NOT_REPLICATED`: D2 and D3 are LEARNABLE on 0 of 4 new seeds. "Clean far-learnable regime found" above therefore describes one run, not a property of the cell at this budget. The classes and tables above stay as recorded.
