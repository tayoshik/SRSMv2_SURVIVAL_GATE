# DOE-L — generator contamination record (2026-10-31; appended record, no earlier file changed)

**Status:** **DOE_L_GENERATOR_CONTAMINATED**, under the frozen rule of `EVOLUTION/BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_PLAN.md` (`f57f8f4`).

**Evidence.** Data-only results (`49a8787`), committed before any Stage 2 metric was opened.

**Pair shortcut:**
- **Mechanism:** in E1G1 the missing twin contains `??s`, because R1's verb is always `s`. The present twin's matched line has a random verb after the actor mark.
- **One-bigram rule:** pair-AUC 0.916 on E1G1 far pairs and 0.604 on all DEV_VAL far pairs.
- **Consequence:** the shortcut alone reaches the MARGINALLY_LEARNABLE L1 bar (≥ 0.60, LB > 0.52).

**YES / NO training-label count shortcut:**
- zone-count AUC 0.71 overall, 0.83 in near items;
- it does not act on L1 directly (twins are invariant to it).

**Scope.** 12 of the 48 far cells (E1G1). This is not every far cell, so under the frozen rule **Stage 2 continues**. Nothing is deleted. The preregistered L1 analysis is unchanged; it will carry this caveat.

**Owner decisions requested:**
1. Whether an E1G1-excluded L1 is reported as an additional interpretation.
2. Whether Stage 2 compute should continue.
3. Whether to build a corrected generator. It would need a **new experiment ID** and a new preregistration, and is never a continuation of DOE-L.

See `EVOLUTION/BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md`.

## Final addendum (owner decision 2026-10-31)

**This supersedes the "Stage 2 continues" handling above.** The record is kept, not edited.

**Owner decision.** Stage 2 is **aborted**: `STAGE2_ABORT_DECISION.md` (`bb6e512`), `STAGE2_ABORT_MANIFEST.json`.
- The training-label shortcut can contaminate the optimisation itself, so non-E1G1 cells cannot be rescued.
- The questions in the record above are answered:
  1. E1G1-excluded L1 → exploratory sensitivity only. It is never a criterion.
  2. Stage 2 → stopped.
  3. Generator correction → a new experiment ID, DOE-L-CLEAN, designed after LD-MT.

**DOE-L is now a historical contaminated experiment.**
- Stage 1 records (`STAGE1_RESULTS.json`) are kept unchanged.
- Their learnability reading carries the contamination caveat. The training data had the YES / NO count shortcut, and the DEV_VAL L1 had the E1G1 pair shortcut.
