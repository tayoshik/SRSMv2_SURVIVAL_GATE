# Gen-1b discovery protocol (written before any gen-1b result; based only on gen-1 train / validation curves)

## Gen-1 outcome (dev task: 363 positions, patience 3, cap 10)

| Arm | Epochs | Best epoch | Best val | Note |
|---|---|---|---|---|
| SF2 | 4 | 0 | 0.46 (= majority) | loss still falling 1.257 → 1.21; promo far content-following 0.00 |
| T_global | 9 | 5 | 0.56 | |

**Failure taxonomy:**
- SF2: **INSUFFICIENT_TRAINING / OPTIMIZATION_FAILURE**. Patience on a flat validation curve stopped a model whose loss was still decreasing.
- The dev task at this budget is hard even for T_global.

**Consequences:**
- Gen-1 candidate comparisons are **UNRESOLVED** (not rejected). The lane was stopped before the candidates trained.
- New weakness **W15** (SF2): slow early learnability; flat validation for ≥ 4 epochs (compare v0/v1 E02 in SF2_DEV_LOG).

## Gen-1b rule (identical for every arm)

| Item | Rule |
|---|---|
| Patience | patience 3 counted **only after a minimum of 8 epochs**; cap 20 |
| Kept weights | best-epoch weights kept |
| Convergence flag | CONVERGENCE_NOT_ESTABLISHED if the best epoch is the last epoch at the cap |
| Promotion set | **fresh** EV_PROMO2 (seeds EV-PROMO2-*); EV_PROMO was inspected under gen 1 and is retired |
| Unchanged | dev training data (EV_DEV_train), arms, candidates, probes |

**Arms, in order:** SF2, T_GLOBAL, CAND_SF2_002, CAND_SF2_003, CAND_SF2_004, S_STAR, T_LOCAL.

**Scope.** This changes only the Evolution discovery budget. It is not a DOE-N1 / N2 rule; those keep their own frozen protocol.
