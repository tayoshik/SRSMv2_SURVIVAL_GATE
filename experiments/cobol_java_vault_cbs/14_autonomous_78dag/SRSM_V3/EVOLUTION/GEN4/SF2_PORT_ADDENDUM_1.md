# SF2 port, addendum 1: file-name collision (deviation, disclosed; fix registered before the (b) runs)

## What happened

- The chain names output files `SF2P_<cond>_s<seed>`. On `/mnt/c` (NTFS, case-insensitive), `SF2P_b_s40.pt` is the same file as `SF2P_B_s40.pt`.
- After B40 and a40 had finished, the chain step for (b) seed 40 found "its" final file already present and skipped it. The same happened for seed 41.
- So **(b) was never trained**. The chain then reached the evaluation with only 4 real runs (B40, a40, B41, a41) and started it, because its existence checks passed. This **violates the card's opening rule** (§5.1, "all 6 runs valid").
- The evaluation scored B40, B41, a40 and a41, then stopped: loading "(b) s40" gave a B checkpoint, and the condition assertion failed. No JSON was written.

**Opened by the faulty evaluation** (`RESULTS_SF2P/eval_partial_1.log`): far `FAR_PASS` false in all 4, with far min_q C_m points:

| Run | Far min_q C_m |
|---|---|
| B40 | −0.004 |
| B41 | −0.004 |
| a40 | −0.018 |
| a41 | −0.015 |

**Not opened:** the near values, the other statistics and the sealed logs.

Cause: my design error in the tag naming, not a training or VM problem. The 4 completed runs are valid: rc 0, `done` lines, 48k each.

## Fix (only file names; training, seeds, criteria, labels and selection rule unchanged)

- `sf2p_train.NAME = {"B": "B", "a": "a", "b": "shift"}`. Tags are now `SF2P_B_s*`, `SF2P_a_s*` and `SF2P_shift_s*`; the existing B and a files keep their names.
- `sf2p_eval.py` and `sf2_diag.py` load through `ST.NAME`; `sf2p_chain.sh` maps `b` to `shift` for the tag.
- The partial evaluation log is renamed to `eval_partial_1.log`. The chain's evaluation, after (b) seeds 40 and 41, recomputes all 6 runs from scratch; the evaluation is deterministic (RL-052).

## Effect on the inference

- The (b) runs are fully determined by the frozen code, seeds and recipe, and nothing seen can change them.
- The development label is a fixed function of k (card §4). Given B 0 / 2 and (a) 0 / 2 as seen, the label now depends only on (b):

| (b) | Label |
|---|---|
| 2 / 2 | `B_SHIFT_ONLY` |
| 1 / 2 | `SEED_DEPENDENT` → (b) |
| 0 / 2 | `NONE` |

- The deviation is that the B and (a) results were seen before (b) finished training. It is recorded and does not alter any rule.

## Budget

- Elapsed for the 4 runs: 12:08 → 01:50, 13.7 h.
- (b) × 2 is ≈ 5.1 h (2.55 h each) and the evaluation ≈ 0.6 h, for a total of ≈ 19.4 h, inside the 20 h normal cap.
