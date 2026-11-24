# A0 card: forward-only analysis of PC-SHIFT1 checkpoints (FROZEN before any A0 computation)

## Approval and scope

**Approval.** Owner decision on RL-078, 2026-11-24: 「案件AのA0を実行すること」.
- A1 is **not** approved.
- B and B0 are not to be done.
- No training.
- No change to frozen results, existing ledger rows, evaluation data, DOEs, or the SF2 closure.
- FAR_PASS is not used.

**Source.** `AB_DESIGN_20261124/EXPERIMENT_A_PREREG_DRAFT.md` §A0. Thresholds and the reading rule are unchanged from the draft. This card only fixes procedural details the draft left open; they are marked *(clarified)*.

## Checkpoints (existing 48k finals; sha256 prefixes as in `RESULTS_E0/E0_RESULT.json` `repro`)

| Group | Checkpoints |
|---|---|
| Passing (rule set, 6) | shiftqkv s20, s21 (`RESULTS_L1`); shiftqkv s30, s31, s33 (`RESULTS_L1C`); shiftq s21 (`RESULTS_L1`) |
| Partial (descriptive) | shiftqkv s32 (`RESULTS_L1C`); shiftq s20 (`RESULTS_L1`) |
| TG (descriptive; M1 and M2 only) | tg s20 (`RESULTS_L1`); tg s30, s31 (`RESULTS_L1C`) |

Each checkpoint is loaded with `l1_eval.load` (`l1_train.build` + state dict; arm and seed asserted). The full sha256 of each file is written to the result.

## Measures

### M1: z-probe (observation: is query letter 1 linearly present in z?)
- Method copied from `h87_analysis.py` (same functions, re-implemented without importing `h85_analysis`, which patches `ld_h68` on import) *(clarified)*.
- **z** = output of the final LayerNorm `nf` at the last position (182).
- **Items** = far items from RNG `MTv3d-diag-D3`, 20,000 drawn with the 2L generator. **Probe fit set** = 20,000 from `MTv3d2l-probefit-D3`.
- 16-class linear probe, LBFGS, L2 1e-4, `torch.manual_seed(0)`.
- Outputs: held-out acc_q1, acc_q2, fit accuracies, w1 and w2 (z change when letter 1 or letter 2 is replaced by a free letter, ablation RNG `H85-qablate`), ρ = w1 / w2, median cos(H, P2), median cos(H, P1), median det Gram, n_exact.
- **`Z_HAS_L1`** iff held-out acc_q1 ≥ 0.60 and acc_q2 ≥ 0.90.

### M2: row-key probe (observation: is the target's letter C present at the D position?)
- Method copied from `stage0_fwd.row_probes`.
- Position 6s+4 (target ID letter 2 = D) of a D3-band row. Targets: C = token at 6s+3 (target ID letter 1), D = token at 6s+4, verb = token at 6s+2.
- The actor ID (6s, 6s+1) is **not** used.
- RNGs `MTv3d2l-L1-rowprobe-fit` (4,000) and `MTv3d2l-L1-rowprobe-test` (1,000).
- Representations: block-1 input and final.
- **`KEY_HAS_C`** iff block-1-input C accuracy ≥ 0.50 (chance 0.0625).

### M3: inference-time shift removal (intervention; the shift models only)
- Far items: `l1_eval.items()` far set (RNG `MTv3d2l-L1-dev-eval`, 1,000 contexts). Harness: `l1_harness.evaluate` (unchanged).
- Conditions:

| Condition | Change at inference | Models |
|---|---|---|
| `base` | none | all 8 shift models |
| `off_all` | W_prev = 0 in both layers | all 8 |
| `off_L0` | W_prev = 0 in layer 0 only | all 8 |
| `off_L1` | W_prev = 0 in layer 1 only | all 8 |
| `q_only` *(clarified: implemented as a forward that takes q from qkv(x + W_prev·x_{t−1}) and k, v from qkv(x))* | shift kept on q, removed from k and v | shiftqkv only |
| `kv_only` *(clarified: the reverse)* | shift kept on k and v, removed from q | shiftqkv only |

- Weights are restored after each condition; `l1_model.py` is not edited.
- Outputs: far min_q C_m (point and bootstrap CI), disc_H_P1, disc_H_P2, C_m by query, same_answer_3q.
- **`ABL_LETTER2_ONLY`** iff all of: disc_H_P2 point ∈ [0.45, 0.55]; disc_H_P1 ≥ 0.80; min_q C_m point ≤ 0.10.

**Integrity check** *(clarified)*. For the 4 development shift models, `base` uses the same items and code as `L1_DEV_EVAL.json`. Its far min_q C_m point, disc_H_P1 and disc_H_P2 must equal the stored values exactly. If they differ, A0 stops before any further condition and reports.

## Reading rule (unchanged from the draft; on the 6 passing checkpoints)

| Outcome | Reading |
|---|---|
| `Z_HAS_L1` and `KEY_HAS_C` in ≥ 5 / 6, and `off_all` gives `ABL_LETTER2_ONLY` in ≥ 5 / 6 | **A0_CONSISTENT_M1** |
| `Z_HAS_L1` fails in ≥ 2 / 6, or `off_all` leaves far min_q C_m point ≥ 0.80 in ≥ 2 / 6 | **A0_AGAINST_M1** (in its stated form) |
| otherwise | **A0_MIXED** |

If both of the first two conditions hold, the label is AGAINST *(clarified: AGAINST takes precedence)*.

## Observation vs interpretation (owner item 7)

The result records M1 / M2 (probes: presence) and M3 (removal: dependence at inference) in separate sections. The reading states which statements are observations and which are interpretations.
- Probes do not show use.
- Removal does not show necessity during training.
- Neither establishes a training-time mechanism.

## Operations
- Code: `a0_analysis.py`, a new file. It writes `RESULTS_A0/A0_RESULT.json` only; it refuses to overwrite and records code sha256, git HEAD, and checkpoint sha256.
- 1 lane, 2 threads, `ulimit -v` ceiling 3 GB; WSL venv.
- **Budget:** estimate ≈ 1 h; cap 2.0 h. Passing the cap is recorded as a deviation. A run that fails mid-way may be restarted once after a code fix that does not touch rules or thresholds; the fix is disclosed.
- No result changes an existing RL row or verdict.
