# DOE-N2-A — Final Report

**Final state: BLOCKED_INVALID.**
- It was determined by the frozen clause C-S0 / K4 ("no arm × seed with ≥ 90% of TEST predictions in one class"; `bb0b82e`, SAP §3 / §7).
- It has been irreversible since 2026-10-23 22:09Z (`88541f9`). The full run confirms it: `RESULTS/FINAL_STATE.json`, raw outputs frozen in `12c5757`.

**What this means:**
- No SF2-versus-Transformer conclusion of any kind.
- N2-B is not allowed.
- FAM5 stayed sealed and was never evaluated.

## 1. What was run

Everything below was as preregistered in `bb0b82e` (PRE-RUN FREEZE `1aba3ac`).
- SF2, T_GLOBAL and T_GLOBAL_PM × 3 paired seeds (20262001–3), plus T_LOCAL × 1 seed.
- Training: 8,192 shortcut-free examples (counterfactual twins, matched nuisances), frozen N1 protocol (lr 1e-4, patience 3, cap 12).
- TEST: 38,400 items = 19,200 twin pairs in 80 cells.
- Ran 2026-10-20 13:04Z → 2026-10-25 20:54Z. No exception, no OOM.

## 2. R1 — learnability and optimisation behaviour

The labels follow SAP addendum R1, fixed before any SF2 or PM value was seen.
- Validation majority = 0.5013.
- **learns** = best validation ≥ 0.5513 **and** TEST max class share < 0.90.
- **collapses** = best validation ≤ 0.5213 **or** share ≥ 0.90.

| Arm × seed | Epochs (best) | Best val | Train loss first → last | TEST max class share | AUC far | AUC near | Label |
|---|---|---|---|---|---|---|---|
| SF2 s1 | 6 (2) | 0.514 | 1.216 → 1.168 | 0.976 | 0.500 | 0.539 | collapses |
| SF2 s2 | 4 (0) | 0.501 | 1.219 → 1.194 | 1.000 | 0.500 | 0.521 | collapses |
| SF2 s3 | 7 (3) | 0.523 | 1.220 → 1.150 | 0.977 | 0.500 | 0.582 | collapses |
| T_GLOBAL s1–s3 | 4 (0) each | 0.501 | ≈ 1.217 → 1.216 | 1.000 | 0.500 | 0.500 | collapses × 3 |
| T_GLOBAL_PM s1–s3 | 4 (0) each | 0.501 | ≈ 1.217 → 1.214 | 1.000 | 0.500 | 0.500 | collapses × 3 |
| T_LOCAL s1 (diagnostic) | 4 (0) | 0.501 | 1.216 → 1.208 | 1.000 | 0.500 | 0.527 | collapses |

**EXPLORATORY_INDUCTIVE_BIAS_SIGNAL: not met.** SF2 learns in 0 / 3 seeds.

**Descriptive (exploratory; no claim):**
- The two full-attention arms showed no learning signal at all.
- SF2 seeds 1 and 3 lowered the training loss and moved validation slightly above the majority, and gained some discrimination on near items (AUC 0.54–0.58).
- SF2 never discriminated far evidence (AUC 0.500).
- This is an optimisation-behaviour difference, not a capability advantage.

## 3. Why the experiment was uninformative

1. **The shortcut-free task was not learnable at 8,192 examples under the frozen protocol, for any architecture.** N1's apparent learning depended largely on the redaction-count shortcut (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`), which N2 removed.
2. **No learnability gate was preregistered in N2** (N1 had one, as Amendment 2). The infeasibility became visible only after the compute was spent.
3. **The C-S0 constant-output clause** blocks the whole experiment whenever any primary arm collapses. That includes the case where only SF2 learns.

## 4. What remains valid and reusable

- The corrected generator and audit: counterfactual twins, swap-matched nuisances, nuisance-only probes at chance.
- The full-factorial design with the FFD block.
- The sealed FAM5 holdout.
- The run tooling: sharded evaluation, sealing guard, irreversible-BLOCK detector, quarantined monitoring.

## 5. Operations and deviations (all recorded in `RUN_OPERATIONS_LOG.md`)

| Record | What happened |
|---|---|
| O1 | memory-aware evaluation concurrency, before any epoch |
| E1 | one training-validation summary seen (T_GLOBAL s1) |
| O2 | owner: continue unchanged, quarantine |
| B1 | irreversible BLOCKED_INVALID |
| O3 | owner: run to completion for R1 only |

## 6. Consequence

The research question moves to the POST_N2 program (`POST_N2/RESEARCH_STATE.md`):
- first **learnability (DOE-L)**;
- then capability (DOE-C) only if all primary architectures are LEARNABLE;
- and, independently, long-context efficiency (DOE-E).

**Current claim: no confirmed SF2 superiority over Transformer.**
