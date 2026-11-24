# Experiment A pre-registration DRAFT: why does PC-SHIFT1 reach two-letter matching?

**Status: DRAFT, not frozen, not approved.**
- Nothing in this file has been run.
- Freezing requires owner approval: A0 is forward-only; A1 is a new arm and training (owner-reserved).
- Basis: `SHIFT_MECHANISM_EXISTING_EVIDENCE_JA.md`.
- Existing results (RL-050/051/053) are inputs only. No new result can relabel them.

The experiment has two stages. **A0** (forward-only) comes first. **A1** (training) is decided only after A0 has been reported.

---

## A0: forward-only analysis of existing checkpoints (no training)

### Hypothesis H-M1 and its forward predictions
Under H-M1, a shift model represents the conjunction of both letters on both sides of the match.

| ID | Prediction | Measure |
|---|---|---|
| P-z | Query letter 1 is linearly decodable from the last-position state z in passing shift models | H87 method |
| P-key | The target's letter C is linearly decodable at the D position (6s+4) | Stage-0 row-probe method |
| P-abl | Zeroing W_prev at inference turns far behaviour into the letter-2-only pattern | Inference ablation |

### Checkpoints (all existing, 48k finals, sha256 recorded in `E0_RESULT.json` `repro`)
- **Passing:** shiftqkv s20, s21, s30, s31, s33; shiftq s21.
- **Partial:** shiftqkv s32; shiftq s20.
- **TG:** s20, s30, s31.

That is 11 checkpoints in total.

### Measures (methods frozen from existing code; thresholds frozen here)

**M1. z-probe** (`h87_analysis.py` method: same items RNG family, 16-class linear probe, held-out accuracy).
- Outputs: acc_q1, acc_q2, cos(H, P2).
- Class `Z_HAS_L1` iff held-out acc_q1 ≥ 0.60 and acc_q2 ≥ 0.90. These are H87's own class bounds, reused unchanged.

**M2. Row-key probe** (`stage0_fwd.row_probes` method).
- Outputs: C, D and verb accuracy at block-1 input and at the final layer, at position 6s+4.
- `KEY_HAS_C` iff C accuracy ≥ 0.50 at block-1 input. Chance is 0.0625; TG measured 0.08–0.09.

**M3. Inference ablation** on the 9 shift checkpoints, using the `l1_harness` far set (`MTv3d2l-L1-dev-eval`, 1,000 far contexts):
- W_prev = 0 in both layers;
- W_prev = 0 in layer 0 only;
- W_prev = 0 in layer 1 only;
- shiftqkv only: the shift kept on q but removed from k and v, and the reverse.

Outputs: far min_q C_m, disc_H_P1, disc_H_P2.

`ABL_LETTER2_ONLY` iff all of the following hold:
- disc_H_P2 point ∈ [0.45, 0.55];
- disc_H_P1 ≥ 0.80;
- min_q C_m point ≤ 0.10.

### Reading rule (fixed before running)

| Outcome on the 6 passing checkpoints | Reading |
|---|---|
| `Z_HAS_L1` and `KEY_HAS_C` in ≥ 5 / 6, and both-layer ablation gives `ABL_LETTER2_ONLY` in ≥ 5 / 6 | **A0_CONSISTENT_M1**: forward evidence matches H-M1 |
| `Z_HAS_L1` fails in ≥ 2 / 6, or both-layer ablation leaves far min_q C_m ≥ 0.80 in ≥ 2 / 6 | **A0_AGAINST_M1** in its stated form |
| Otherwise | **A0_MIXED** |

### Limits
- Ablation removes a component the network was trained with. It shows dependence at inference, not necessity during training.
- Linear probes show presence, not use.
- The partial checkpoints and TG are reported descriptively. They enter no rule.

### Budget
- H87 measured 37 min for 20 checkpoints in 1 lane.
- A0 has 11 checkpoints for M1, plus M2 and the M3 forward passes.
- **Estimate ≈ 1.0 h, 1 lane, RSS < 1 GB.** Cap 2.0 h.
- No training.

---

## A1: is it the temporal shift or the extra capacity? (training; owner-reserved)

### Hypotheses
- **H-M1 (temporal):** mixing x_{t−1} into q/k/v is what makes two-letter matching learnable.
- **H-M2 (capacity / residual):** the same 8,192 extra parameters without temporal mixing suffice.

### Arms
Both arms keep the L1 build, seeding and recipe exactly.

| Arm | Change from TG |
|---|---|
| `lag1` | = `shiftqkv` (`l1_model.py`, unchanged) |
| `lag0` | q, k, v computed from x_t + W·x_t. W is a bias-free 64×64 matrix per layer, zero-initialised: same parameter count (8,192), same placement, no temporal information |

- **Note on `lag0`.** qkv(x + W·x) = W_qkv·(I + W)·x is a re-parameterisation of the existing linear map. It adds parameters and changes the optimisation path, but no expressive capacity. That is intended: it isolates "extra parameters / optimisation" from "temporal information". A control with real extra capacity (for example a non-linear residual) is not in the minimum design. This is a stated limit of what `A1_CAPACITY_SUFFICES` can and cannot mean.
- **No TG arm.** TG's failure is established on 10 seeds: H85/H86 s6–s10, L1 s20, s30, s31.
- **No lag-2 arm.** For the minimum comparison it does not separate H-M1 from H-M2. This is stated as a limit.
- New code is needed: a `lag0` variant in a new file, without editing `l1_model.py`.
- Implementation checks before freezing:
  - identity to TG at W = 0;
  - causality;
  - gradient on W at init;
  - parameter count equal to `lag1`.

### Seeds and data
- **Seeds 60, 61, 62, 63, 64.** They are new; a collision check against all recorded seeds is required at freeze.
- Both arms use the same seeds, so data, order and initialisation are paired by construction.
- Data: `MTv3d2l-train-D3-d<seed>`, order `MTv3d-order-D3-<seed>`.
- Evaluation: a new far/near set from RNG `MTv3d2l-A1-eval`, 1,000 far and 500 near. It is not opened before all runs are valid.
- The generator and oracle are frozen and unchanged.

### Training
- 48,000 updates per run, the same for both arms.
- AdamW 3e-4 (0.9, 0.95), wd 0, bs 16, clip 1.0, λ = 1 aux, 2 threads.
- Only the 48k checkpoint is judged.

### Primary metric (one) and why it is not FAR_PASS
- **Primary metric:** far min_q C_m, context bootstrap 95 % lower bound (2,000 resamples), at 48k.
- Per run: `TWO_LETTER_A1` iff LB ≥ 0.80.
- **Why not FAR_PASS:** FAR_PASS is retired as a decision criterion for future SRSM work (`SF2_D3_CLOSURE_RECORD.md` §11).
- **Why this metric:** min_q C_m is the single measure that the stage-0 shortcut table showed separating every one-letter and query-ignoring policy (≤ 0.003) from the matcher (1.0).
- **Why 0.80:** it is the same number as the earlier min_q component. It is registered here anew, before any A1 result.
- The H-series `acc_H ≥ 0.80` and its 3 branches belong to the H85/H86 DOEs. They are not changed, and they are not used here, because acc_H rewards one-letter policies up to 2/3 and cannot separate the hypotheses.

### Decision rule (fixed)
Definitions:
- D = number of seeds where `lag1` is TWO_LETTER_A1 and `lag0` is not;
- R = the reverse count;
- k0 = number of TWO_LETTER_A1 runs in `lag0`.

| Condition | Label |
|---|---|
| k0 ≥ 3 | **A1_CAPACITY_SUFFICES**: H-M2 supported; H-M1 is not needed for learnability |
| k0 ≤ 1 and D ≥ 4 and R = 0 | **A1_TEMPORAL_REQUIRED**: H-M1 supported at this scale |
| otherwise | **A1_INCONCLUSIVE** |

**Statistical limit.** With 5 pairs, an exact one-sided sign test gives p = 0.031 only at D = 5, R = 0; D = 4 gives p = 0.0625. The labels are registered decision rules, not significance claims. No general superiority claim follows.

### Secondary (cannot change the label)
- Near min_q C_m, disc_H_P1 and disc_H_P2.
- The A0 measures M1 and M2 applied to the 10 new checkpoints.
- ‖W‖ trajectory from the sealed logs, opened after evaluation.

### Stop conditions and non-determinism
- **Resume test first:** `lag0`, seed 99, 1,000 updates; continuous vs stop-and-resume at 500.
- **Invalid run** (rc ≠ 0, missing `done`, steps ≠ 48,000): one restart from scratch. A second invalid run stops the chain.
- **RSS guard:** 1,400 MB per run (`ulimit -v` ceiling). L1 runs measured ≤ 683 MB.
- **Watcher:** stop on 2 VM restarts in 24 h or 3 in total.
- **Original runs are kept.** No run is repeated because of its result. Float-level nondeterminism is reported, not "fixed" by rerunning.

### Budget (1 lane; see `CPU_BUDGET_AND_POWER_JA.md`)
- 10 runs × 0.64–0.76 h (L1 measured 2,300–2,732 s per 48k run) ≈ 6.4–7.6 h.
- Plus the resume test ≈ 0.05 h, implementation checks ≈ 0.1 h and evaluation ≈ 0.4 h.
- **Total ≈ 7.0–8.2 h, over the 6 h guide.**
- Options:
  - 4 seeds (8 runs, ≈ 5.7–6.6 h); the best label then needs D = 4 (p = 0.0625);
  - 2 lanes (≈ 3.6–4.2 h), which needs the owner to lift the one-lane memory rule for this run. Each run is ≈ 0.7 GB.

### Claims
- **If `A1_TEMPORAL_REQUIRED`:** "on 2L D3, in a 2-layer causal softmax model, the zero-initialised one-token shift, not an equal-size non-temporal addition, made far two-letter matching learnable in N / 5 paired seeds."
- **In every case, not claimed:** a general mechanism, other tasks or distances, a success rate, or anything about SF2.
