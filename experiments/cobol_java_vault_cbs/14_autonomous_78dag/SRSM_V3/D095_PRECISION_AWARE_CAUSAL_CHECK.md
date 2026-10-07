# D095 — 2026-10-07 — Precision-Aware Causal-Mask Numerical Tolerance

**Status:** APPROVED (owner, 2026-10-07; Option A, amended to a dtype-aware combined absolute + relative bound).

**Classification:** PRE-OBSERVATION VALIDATION-CHECK CORRECTION.

**Scientific status before change:** H-DOM22 = NOT_EVALUATED (nS = nT = nE = nI = 0, nB = 22).

## Reason

Bit-exact floating-point equality is not a valid numerical implementation of the intended causal-invariance check.

## Evidence (diagnostic only, not counted as an H-DOM22 result)

- **Stop event.** The first authorized S\* export through the D094 launcher passed import provenance (26 modules), then stopped at the v1 exact-zero check with `max_abs_diff = 2.384e-7`. No observation directory was created. T\* and the memory runs were not executed.
- **Diagnostic.** `H_DOM22/causal_mask_diagnostic.py` ran 5 training smoke-set inputs × 4 suffixes on each champion; results are in `H_DOM22/causal_mask_diagnostic_result.json`. Repeated runs were identical.

| Champion | float32 max abs / rel | exact-zero pairs | float64 max abs / rel | exact-zero pairs |
|---|---|---|---|---|
| S\* | 4.8e-7 / 1.7e-7 | 4/20 | 8.9e-16 / 4.0e-16 | 6/20 |
| T\* | 2.4e-7 / 6.7e-8 | 19/20 | 4.4e-16 / 1.6e-16 | 11/20 |

Both champions show few-ULP differences. These shrink by about 9 orders of magnitude in float64, which identifies them as summation-order rounding, not leakage.

## Decision

### Criterion

For every decision-logit element of every (input, suffix) pair, with z the logit without the suffix and z′ the logit with it:

    d = |z − z′|,   s = max(1, |z|, |z′|),   pass ⇔ d ≤ 64 · ε_dtype · s

- float32: 64 · ε = 7.63e-6.
- float64: 64 · ε = 1.42e-14.
- A non-finite logit, or a length mismatch, fails the pair.

### Two-stage check (both must pass)

The same 20 pairs (the first 5 smoke-set inputs shorter than MAX_LEN − 64, × 4 fixed suffixes) are checked twice:

- **Check A:** float64, at 64 · ε64.
- **Check B:** float32, at 64 · ε32.

Any failed pair is a **hard STOP**: nothing is exported. The H-DOM22 evaluation itself remains float32.

### Recording

- **Observation header.** `causal_check` keeps the schema-required `pass` and `max_abs_diff` keys and adds `inputs`, `suffixes_per_input`, `pairs`, and per dtype: `epsilon_multiplier`, `epsilon`, `max_abs_diff`, `max_normalized_diff` (d / s), `failed_pairs`, plus `status`.
- **Per-pair audit.** All 20 × 2 per-pair records are written to `causal_check_<main|memory_runN>.json` next to the observations. On a failure they are printed to stderr.

### Memory isolation

The check runs in a forked child process. Its float64 model copy therefore cannot raise the parent's `ru_maxrss`, which is the T22 peak-RSS measurement.

## Implementation history

- **Exporter v1** (`h_dom22_export_observations.py` sha256 `a03d4292…`): single-probe exact-zero causal check. REJECTED before any observation.
- **Exporter v2**: precision-aware check, delegated to the new module `h_dom22_causal_check.py`. D095-approved and REFROZEN before any observation, with a new code manifest entry. The exporter hash changes, so from this point on the exporter is not described as unchanged.
- **Tests.** `test_h_dom22_causal_check.py` covers exact equality (PASS), few-ULP noise (PASS), a deliberate perturbation (FAIL / hard STOP), the 63ε PASS / 65ε FAIL boundary for both dtypes, near-zero logits, non-finite values, and toy causal vs leaky models, including through the forked path.

## Unchanged by D095

S\*, T\*, the dataset, the split, H-DOM22 thresholds, Holm correction, the 3-seed confirmation rule, metric definitions, axis definitions, the blocked-axis policy, float32 evaluation precision, the scoring driver, and the observation schema.

## Execution after refreeze

Clean restart: S\* export, T\* export, then 3 memory runs per model (sequential), followed by frozen 16-axis scoring with the 6 blocked axes preserved and total = 22. Nothing from the stopped v1 run is reused; it produced no observations.
