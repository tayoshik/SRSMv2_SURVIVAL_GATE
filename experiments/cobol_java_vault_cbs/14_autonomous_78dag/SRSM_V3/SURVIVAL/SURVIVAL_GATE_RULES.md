# SRSM Survival Gate — Frozen Decision Rules (owner decision, 2026-10-08)

Frozen before any Survival Gate comparative observation exists. H-DOM22 R2 is immutable. Survival Gate axes (T07X, T06X, T10X, and later T18′/T20′ if authorized) are **new experiments**. They never replace or reinterpret any H-DOM22 axis. T18′ ≠ H-DOM22 T18 and T20′ ≠ H-DOM22 T20.

## Confirmed SRSM capability advantage (all four required)

1. The effect size is at least δ = 0.05.
2. The applicable Holm-adjusted criterion passes on the screening seed. For pair axes this means `h_dom22_metrics.classify` with the Holm level from the Survival Gate pair family.
3. All three preregistered seeds (20260927, 20260928, 20260929) reproduce the direction and the margin.
4. The result survives the axis's dataset-dependence checks. For pair axes: removing the dominant program must not reverse the sign at any seed. Otherwise the axis is PROGRAM_CONCENTRATION_DEPENDENT.

A directional point estimate alone never counts.

## Decision hierarchy

| Condition | Decision |
|---|---|
| confirmed high-value capability SRSM_WIN ≥ 1 | **CONTINUE_SRSM** (as a research architecture, not production-ready). If the semantics-preserving optimized latency is still ≥ 5× the Transformer's: **CONTINUE_SRSM_RESEARCH_ONLY** |
| confirmed SRSM_WIN = 0, and a separately preregistered mechanism-ablation program shows ≥ 1 reproducible local benefit of an SRSM mechanism inside a Transformer baseline | **PIVOT_SRSM_MECHANISMS_INTO_TRANSFORMER** |
| confirmed SRSM_WIN = 0, **and** semantics-preserving optimized latency is measured ≥ 5× the Transformer's, **and** no independently useful SRSM mechanism has been demonstrated | **FREEZE_SRSM_AS_INDEPENDENT_ARCHITECTURE** |
| confirmed SRSM_WIN = 0, and mechanism ablations are not yet complete | **SURVIVAL_GATE_PENDING_ABLATION** (neither PIVOT nor FREEZE is chosen prematurely) |

**Optimized latency is measured, not forecast.** The SG02 expectation of about 20× (RegularityMonitor is live, so removing it is an ARCHITECTURE_CHANGE) is not a measurement.

## Recorded findings these rules rely on

- **SG02.** About 87.8% of the observed T21 latency gap is RegularityMonitor FFT computation, which is O(T² log T · D) because prefix FFTs are recomputed sequentially. Forcing `is_laminar` = True changes 150 of 234 validation decisions. Removing it is therefore an **ARCHITECTURE_CHANGE**, never an optimization.
- **SG03.** The Phase-2 6.3× memory disadvantage was substantially inflated by the unbounded K41 bias cache. The verified semantics-preserving redesign (one max-length bias, sliced as needed) was bit-identical on the tested validation sample, with the cache going from 628 MB to 28.6 MB. The H-DOM22 T22 result stays unchanged, and any optimized-memory benchmark is a new result.

## Sequencing

1. SG07 T07X.
2. SG08 T06X and SG09 T10X, each only if a grounded, non-pseudo-replicated dataset exists.
3. Survival Gate synthesis.
4. **T18′/T20′ are deferred.** After SG07–SG09:
   - If there is ≥ 1 confirmed SRSM win, proceed only if they materially help characterize its domain.
   - If there are 0 wins, return to the owner for a cost/information-value decision before any new-task training.
