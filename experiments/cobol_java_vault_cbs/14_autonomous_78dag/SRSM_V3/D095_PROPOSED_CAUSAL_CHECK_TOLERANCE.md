# D095 (PROPOSED, NOT ADOPTED) — 2026-10-07 — H-DOM22 stop event: causal-mask check requires bitwise equality

## Stop event

- **What happened.** On the first authorized export (`--role S_star`, 2026-10-07T01:50Z), the frozen exporter `h_dom22_export_observations.py` (sha256 `a03d4292…`) stopped with `STOP: causal-mask failure (max_abs_diff=2.384185791015625e-07)`.
- **Where the check sits.** It runs before any observation is written. It requires the decision logits at the original last position to be identical, `max_abs_diff == 0.0`, after a suffix is appended.
- **Provenance.** The launcher's import provenance was PASS (26 project modules, all from the isolated worktree).
- **Stop policy applied.** The run sequence stopped immediately: T\* was not exported, and no memory run was executed.
- **Observations.** None exist. `H_DOM22/observations/` was never created. No metric of either champion on any H-DOM22 evaluation item has been computed or seen.

## Scope determination (diagnostic, not an H-DOM22 observation)

`H_DOM22/causal_mask_diagnostic.py` uses only 5 training smoke-set probes × 4 suffixes per champion, in float32 and float64. The result is in `causal_mask_diagnostic_result.json`.

| Champion | float32 max abs / max rel diff | exact-zero pairs | float64 max abs / max rel diff | exact-zero pairs |
|---|---|---|---|---|
| S\* SRSM_FIXED_SOFTMAXFREE_k16 | 4.8e-7 / 1.7e-7 | 4/20 | 8.9e-16 / 4.0e-16 | 6/20 |
| T\* TRANSFORMER_CONTROL_k16 | 2.4e-7 / 6.7e-8 | 19/20 | 4.4e-16 / 1.6e-16 | 11/20 |

**Finding.**
- **Rounding, not leakage.** The deviation scales with machine epsilon (float32 eps 1.19e-7, float64 eps 2.2e-16): about 1–2 ulp in each precision. A causal leak would not shrink by roughly 9 orders of magnitude when precision increases.
- **Cause.** Changing the sequence length changes the CPU matmul and reduction blocking, and therefore the floating-point summation order.
- **Both architectures are affected.** T\* also fails exact equality in float32 on 1 of 20 probe pairs, so the frozen exporter could stop on either model, depending on the probe.
- **This is a defect in the frozen check, not a model property.** The criterion `== 0.0` is not guaranteed by IEEE-754 CPU inference.

## Proposed remedy (requires owner approval; nothing changed yet)

**Option A (recommended).** Replace the single-probe exact test with a precision-aware causal test:
1. Use the same 5 smoke-set probes × 4 suffixes as the diagnostic.
2. Rerun the check in float64 and require `max_rel_diff ≤ 1e-12` on the decision logits. This is about 4500 × eps64 of headroom, while any genuine leak would leave differences many orders of magnitude larger.
3. Additionally require `max_rel_diff ≤ 64 × eps32 ≈ 7.6e-6` in float32.
4. Record all values in the observation header.

The check stays a hard STOP condition, identical for both models. Evaluation itself remains float32, as preregistered.

**Option B.** Keep exact equality but evaluate the check in float64 only. Rejected: float64 is not bit-exact either (8.9e-16 observed).

**Option C.** A float32 tolerance only. Weaker: a tiny leak could hide below the float32 tolerance.

## If approved

1. Record D095 as adopted.
2. Change only the causal-check block of `h_dom22_export_observations.py` and, if needed, the header field description in `H_DOM22_OBSERVATION.schema.json`.
3. Add a unit test that demonstrates rejection of an injected leak and acceptance of rounding-level noise.
4. Regenerate the code manifest. Readiness must again pass every check.
5. Commit before any observation. Then rerun the full export sequence from scratch (S\*, T\*, memory ×3 each, sequential). There is no partial reuse, because nothing was produced.

Thresholds, metrics, axis definitions, champions, dataset, split and the scoring driver remain unchanged.

## H-DOM22 status

**NOT_EVALUATED** (nS = nT = nE = nI = 0, nB = 22). The evaluation is halted at the stop condition pending this decision.
