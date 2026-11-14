# SF2 port sealed logs: registered read (`SF2_C1_DIAG_CARD.md` §2; opened after freeze `4879a6c`)

**Descriptive only.** RL-057 `NONE` is unchanged, and any extension would need a new card.

Each logged main loss is a **single training batch of 16** at the checkpoint, so values are noisy. Means are taken over 4 checkpoints.

| Run | Main 21–24k | Main 37–40k | Main 45–48k | Gate σ 24k (l0, l1) | Gate σ 48k | Other (24k → 48k) |
|---|---|---|---|---|---|---|
| B40 | 0.765 | 0.758 | 0.757 | 0.014, 0.015 | 0.015, 0.021 | |
| B41 | 0.811 | 0.700 | 0.855 | 0.015, 0.013 | 0.013, 0.018 | |
| a40 | 0.768 | 0.782 | 0.750 | 0.061, 0.092 | 0.119, 0.136 | sel_u / sel_v norms l0 4.86 / 2.16 → 5.92 / 2.82; l1 6.68 / 2.01 → 7.04 / 2.46 |
| a41 | 0.832 | 0.709 | 0.859 | 0.035, 0.083 | 0.071, 0.132 | l0 3.41 / 1.94 → 4.88 / 2.70; l1 8.20 / 2.06 → 8.59 / 2.57 |
| shift40 | 0.707 | 0.715 | 0.598 | 0.018, 0.024 | 0.018, 0.028 | shift norm l0 3.44 → 4.38; l1 2.89 → 3.46 |
| shift41 | 0.628 | 0.601 | 0.746 | 0.013, 0.015 | 0.012, 0.015 | l0 3.47 → 4.27; l1 2.99 → 3.73 |

**Reading:**
- **Main loss.** From 24k to 48k there is no consistent decrease. 4 of 6 runs are flat or higher at 45–48k than at 21–24k; shift40 is lower by 0.11 and B40 lower by 0.008. The swings between windows (up to ±0.15) are of the size expected from single-batch noise. A late onset in the s32 style is not visible, but these noisy single-batch logs cannot exclude it.
- **Gates.** In B and (b), σ stays at 0.01–0.03 from 24k to 48k. In (a), ρ grows from 0.04–0.09 to 0.07–0.14.
- **Added parameters.** The selector and shift norms still grow slowly at 48k.
