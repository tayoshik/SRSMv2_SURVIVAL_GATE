# H69 far-failure decomposition: frozen branch

**Date:** 2026-11-01.

**Status:** EXPLORATORY_POST_HOC_DIAGNOSTIC. Not a confirmatory result. Changes no frozen verdict; `H60_H64_DIAGNOSTICS_INSUFFICIENT` stands. Seed 1, single checkpoints.

**Provenance:**
- plan and rule frozen `2019980`; code `4fef377`; run once;
- results `GEN4/RESULTS_H69/H69_RESULTS.json`, log `GEN4/h69_run.log`;
- integrity assertions passed: checkpoint hashes; stored dev logits reproduced (max abs diff < 5e-7); dev aux accuracy 0.5475 / 0.8625 reproduced; `with_meta` path equal to `make()`.

## Branch: **H69-C** (BASE and IMP disagree)

| Checkpoint | a (far top-1) | b (QSHUF) | Δ | s (query switch) | m (main far AUC) | Class |
|---|---|---|---|---|---|---|
| L30C × ON × BASE | 0.1106 | 0.0948 | 0.016 | 0.110 | 0.507 | **LOC_ABSENT** |
| L30C × ON × IMP | 0.6964 | 0.0663 | 0.630 | 0.705 | 0.539 | **LOC_PRESENT** |

Under the frozen rule, a disagreement between checkpoints is H69-C: **H68 is prioritised; H65 not yet.** It is not `FAR_LOCALIZATION_FAILURE_SIGNAL` and not `LOCALIZATION_WITHOUT_SUCCESSFUL_VALUE_READOUT_SIGNAL`; neither label applies to the pair.

**Reference values for the far band:** chance 1/30 = 0.033; band only 1/16 = 0.063; band + verb prior 0.117; query-switch chance 1/3.

## Results (DIAG split: 20,000 fresh items, 10,041 far, 9,959 near)

### Aux slot accuracy by band (top-1 with Wilson 95% CI)

| Band | BASE top-1 | BASE top-3 | BASE top-5 | IMP top-1 | IMP top-3 | IMP top-5 |
|---|---|---|---|---|---|---|
| overall | 0.540 [0.533, 0.547] | 0.630 | 0.697 | 0.837 [0.832, 0.842] | 0.981 | 0.993 |
| near | 0.973 [0.970, 0.976] | 0.997 | 0.998 | 0.979 [0.976, 0.982] | 0.999 | 1.000 |
| far | 0.111 [0.105, 0.117] | 0.267 | 0.399 | 0.696 [0.687, 0.705] | 0.963 | 0.986 |

### Distance bins

| Bin | Distance | n | BASE top-1 | BASE mean p(correct) | BASE entropy | BASE margin | IMP top-1 | IMP mean p(correct) | IMP entropy | IMP margin |
|---|---|---|---|---|---|---|---|---|---|---|
| N | 8–32 | 9,959 | 0.973 | 0.947 | 0.21 | 0.95 | 0.979 | 0.943 | 0.18 | 0.92 |
| F4 | 92–110 | 2,481 | 0.291 | 0.076 | 2.69 | 0.05 | 0.640 | 0.624 | 0.64 | 0.58 |
| F3 | 116–134 | 2,460 | 0.129 | 0.067 | 2.68 | 0.05 | 0.690 | 0.646 | 0.64 | 0.59 |
| F2 | 140–158 | 2,542 | 0.015 | 0.060 | 2.68 | 0.05 | 0.715 | 0.668 | 0.59 | 0.61 |
| F1 | 164–182 | 2,558 | 0.013 | 0.062 | 2.68 | 0.05 | 0.739 | 0.675 | 0.61 | 0.61 |

Spearman (far distance vs correct-slot probability): BASE −0.249; IMP +0.111.

- **BASE:** the far top-1 pattern is a confident-less fixed slot preference, not localization: margin 0.05, near-maximal entropy (ln 16 = 2.77), and hit rate falling across bins while p(correct) barely moves.
- **IMP:** localization is query-following and does **not** decline with distance across 92–182; it is slightly better at longer distances.

### Query switch (same rows, each of the 3 centres queried; far)

| | BASE | IMP |
|---|---|---|
| aux hit on that centre's slot | 0.110 | 0.705 |
| main accuracy against the variant's oracle | 0.335 | 0.366 |
| main prediction changes across the 3 queries | 0.520 | 0.847 |

### Conditional main head, far (post-hoc conditioning; not confirmatory)

| Subset | BASE n | BASE macro AUC [95% CI] | IMP n | IMP macro AUC [95% CI] |
|---|---|---|---|---|
| aux correct | 1,111 | 0.496 [0.471, 0.520] | 6,993 | 0.550 [0.540, 0.560] |
| aux wrong | 8,930 | 0.508 [0.499, 0.517] | 3,048 | 0.516 [0.501, 0.531] |

### Fit vs generalisation

| | BASE far AUC | BASE aux far top-1 | IMP far AUC | IMP aux far top-1 |
|---|---|---|---|---|
| TRAIN-S | 0.507 | 0.112 | 0.568 | 0.734 |
| DIAG | 0.507 | 0.111 | 0.539 | 0.696 |

Near main AUC is ≈ 0.999–1.000 on both splits and both checkpoints. Training exposure differs by protocol (BASE ≈ 1.5 passes, IMP ≈ 5.9 passes over the items), so no optimiser effect is read from this table.

## What the branch does and does not mean

**Consistent with, under IMP only:** a value / readout bottleneck. The final state carries where the far evidence is (aux 0.70, query-following) but the main head barely gets the verb (AUC 0.55 on aux-correct items).

**Not shown:**
- that the aux and main heads could not share this information under another objective;
- any mechanism: no claim that an induction-head circuit or query-matching mechanism formed;
- that distance is the cause of BASE's far failure. IMP shows long-distance localization **is** reachable by this model, so H68's "distance-limited retrieval" wording cannot mean a hard limit. What differs between BASE and IMP is a bundled protocol, including about 4× the sample exposure. *The IMP condition is a bundled training-protocol intervention and does not isolate optimizer hyperparameters from increased sample exposure.*

**Small far signal under IMP.** Main far AUC is 0.539 on DIAG (0.506 on dev-eval). It is below the MARGINAL bar 0.60 and is a secondary quantity on a non-frozen split. **The frozen L30C × ON × IMP class stays NOT_LEARNABLE.** Never promote secondary observations over frozen primary endpoints.

## Disclosures

**Dev vs DIAG discrepancy.** IMP dev far top-1 (0.741, n = 988) exceeded DIAG (0.696): z = 2.91, while dev vs TRAIN-S was z = 0.46. An unplanned integrity check on a second fresh split (`MTv3-H69diagB-L30C`, 20,000 items, `RESULTS_H69/H69_SPLIT2_INTEGRITY.json`) gave IMP 0.699 [0.690, 0.708] with far AUC 0.539, and BASE 0.109 with far AUC 0.500. So DIAG reproduces and the dev value is attributed to sampling. The check was outside the frozen plan, is disclosed here, and has no role in the branch.

**Plan additions.** The query-shuffle comparator, query switch and fit-vs-generalisation report go beyond the owner's minimum. They were all frozen before results.

## Next

H69-C → **H68 first** (owner). H65 is not started; `CAUSAL_PATH_ANALYSIS.md` is due before any H65 run. H62 is not run.
