# H87 IPER diagnostic of the one-letter collision on MT-SUBJ-v3-DIST-2L: card (FROZEN before any H87 code or run)

**Trigger.**
- **Owner instruction (2026-11-08):** take up the IPER framework (Influence, Projection, Exterior / rank, aRithmetic robustness) as a design and verification guideline, including "fibre collision" (inputs that should stay distinct collapse in the internal representation, and no downstream head can separate them again).
- **H85 `ab874f8`:** every learner matches query letter 2 only. One question is open: is letter 1 **lost in the state z** (a fibre collision, which no readout can undo), or **present in z but unused** by the readout?

**Objective.** Measure, inference only, whether the one-letter behaviour of H85 (24,000) and H86 (48,000) is a collision in z.

**Scope.**
- Diagnostics on existing checkpoints only. No training, and no change to any model, S\*, SF2, generator or oracle.
- Integrating IPER into an engine is a separate candidate (backlog CAND); it is not part of H87.

**Freeze.** Committed before any H87 code or run. Not edited after results; dated addenda only.

## 1. Material

| Item | Value |
|---|---|
| Checkpoints | H85: 10 runs at 24,000 (`RESULTS_H85`). H86: 10 runs at 48,000 (`RESULTS_H86`), after H86 completes |
| State | z = the 64-dim T_GLOBAL state at the last position (the aux-head input), as in H83 |
| Evaluation items | the far DIAG items of H85 (`MTv3d-diag-<cell>`, 2L generator), with the H85 `KEEP_1` / `KEEP_2` variants (`random.Random("H85-qablate")`) |
| Probe fit items | 20,000 items from `MTv3d2l-probefit-<cell>` (new name; 2L generator) |

## 2. Measures per run (IPER mapping)

| Layer | Measure | Definition |
|---|---|---|
| **I** Influence | w1, w2, ρ = w1 / w2 | w_k = mean over far DIAG items of ‖z(q) − z(q with letter k replaced)‖². Letter 1 is replaced by the `KEEP_2` variant and letter 2 by `KEEP_1`, with free letters as in H85 |
| **P** Projection / separability | acc_q1, acc_q2 | Held-out accuracy (far DIAG items) of a linear probe from z to query letter k (16 classes, chance 1/16). Probe: `Linear(64, 16)`, `torch.manual_seed(0)`, LBFGS (lr 1, max_iter 300, history 20, strong Wolfe), CE + 1e-4 ‖W‖², as H83 |
| **E** Exterior / rank | det Gram | For each far DIAG item, z with the query switched to each of H, P1, P2, centred by the mean z of the far DIAG items, unit-normalized. Gram determinant of the 3 vectors (= ‖u_H ∧ u_P1 ∧ u_P2‖², in [0, 1]); median over items. Also median cos(u_H, u_P2) and cos(u_H, u_P1) |
| **R** Arithmetic gap | n_exact | Number of items with ‖z_H − z_P2‖ ≤ 1e-6 ‖z_H‖, i.e. equal within float32 resolution (an exact collision, not an approximate one) |

**Per-run class** (LEARNABLE runs; reported for all):
- `STATE_COLLISION`: acc_q1 < 0.30 and acc_q2 ≥ 0.90;
- `LETTER1_CARRIED`: acc_q1 ≥ 0.60;
- `PARTIAL_CARRY`: otherwise.

## 3. Branch rules (mechanical; frozen before viewing)

Primary set: the 6 H85 LEARNABLE runs (D3 s7, s8, s9; D5 s7, s8, s9) at 24,000. Let k_col be the number of these in `STATE_COLLISION`.

| Branch | Rule | Label |
|---|---|---|
| C1 | k_col ≥ 5 | `STATE_COLLISION_SIGNAL`: letter 1 is lost in z; the one-letter limit is in the state |
| C2 | 2 ≤ k_col ≤ 4 | `MIXED_COLLISION` |
| C3 | k_col ≤ 1 | `READOUT_LIMIT_SIGNAL`: letter 1 is in z but not used for retrieval |

The H86 runs at 48,000 get the same measures and classes, descriptively, paired by run with H85.

**Claims not allowed:**
- A linear probe failing does not prove that the information is absent (only that it is not linearly decodable). C1 is "not linearly separable in z", not "information-theoretically absent", unless n_exact shows exact collisions.
- No mechanism claim about why letter 2 wins; no claim about S\* or SF2 (T_GLOBAL only).
- Also not allowed: H52, SF2 / SRx claims.

## 4. Next

Report. The next step is chosen on the recommendation under the standing permission, unless it is an owner-reserved step.

## 5. Compute

Inference only: 20 checkpoints × (about 30,000 forward items for z under 5 query variants + 20,000 probe-fit items + 2 probe fits). Estimate about 40 min in 1 lane, run after H86 analysis finishes.
