# L1 confirmation result: PC-SHIFT1 shiftqkv on 2L D3, new seeds 30–33

**Records:**
- card `L1_CONFIRM_CARD.md` (`ac8146f`, frozen before training);
- addendum A `L1_CONFIRM_ADDENDUM_A.md` (`0459130`, registered before any confirmation model was evaluated);
- `RESULTS_L1C/L1_CONFIRM_EVAL.json` (card), `RESULTS_L1C/L1_CONFIRM_EVAL_A.json` (addendum A), `chain.log`, `run.log`, `eval.log`, `eval_a.log`.

## Outcomes (both registered before opening; reported side by side)

| Rule | Outcome | k / 4 | TG |
|---|---|---|---|
| **Addendum A (primary)** | **`A_MET`: 「L1 確認基準達成」** | 3 | `TG_AUDIT` not raised |
| Original card | `C1` | 3 | `TG_BASELINE_DIFFERS` not raised |

The two rules agree seed by seed: s30, s31 and s33 pass; s32 fails.

## Validity

- 6 / 6 runs completed 48,000 updates: rc 0, a `done` line with a state hash, no interruption, no resume, no restart.
- Run time 2,300–2,732 s; max RSS ≤ 676 MB; no VM restart.
- Sealed loss logs are still unopened.
- Wall clock: chain 15:32 → 20:06, plus addendum A evaluation 307 s, ≈ 4.65 h. This is inside the 5.5 h normal cap.
- **Resume test: `FAIL`, disclosed in addendum A §A7.**
  - The test never exercises a mid-run resume. This also holds for the development PASS.
  - The FAIL comes from float-level CPU nondeterminism between two uninterrupted runs, about 1e-7 relative in loss.
  - No confirmation run was interrupted, so no run depends on resume.
  - Bit-exact reproduction of a run is not guaranteed.

## Per-seed results (far = 1,000 contexts at distance 98–122, near = 500; natural condition, 48k)

LB and UB are context-bootstrap 95 % bounds (2,000 resamples). "Triple" means all 6 permutations correct.

| Run | Far min_q C_m [95 %] | Far triple [LB] | Far disc H/P1 [LB] | Far disc H/P2 [LB] | Near min_q C_m [95 %] | A: FAR_PASS |
|---|---|---|---|---|---|---|
| shiftqkv s30 | 0.998 [0.996, 1.000] | 0.995 [0.990] | 1.000 [0.999] | 1.000 [0.999] | 1.000 [1.000, 1.000] | **pass** |
| shiftqkv s31 | 0.999 [0.997, 1.000] | 0.999 [0.997] | 1.000 [0.999] | 1.000 [0.999] | 1.000 [1.000, 1.000] | **pass** |
| shiftqkv s32 | 0.460 [0.435, 0.485] | 0.003 [0.000] | 0.885 [0.878] | 0.788 [0.775] | 0.926 [0.896, 0.949] | fail (all 3 far conditions) |
| shiftqkv s33 | 0.977 [0.964, 0.988] | 0.973 [0.962] | 0.994 [0.991] | 0.998 [0.996] | 0.990 [0.977, 0.996] | **pass** |
| tg s30 | −0.006 [−0.016, −0.005] | 0.000 | 0.519 [0.515] | 0.500 [0.500] | −0.027 [−0.064, −0.005] | fail, `NEAR_COLLAPSE` |
| tg s31 | −0.030 [−0.056, −0.004] | 0.000 | 0.980 [0.976] | 0.500 [0.500] | −0.023 [−0.059, −0.002] | fail, `NEAR_COLLAPSE` |

**Summary (shiftqkv, 4 seeds):**
- far min_q C_m point: median 0.988, worse seed 0.460 (s32);
- per-condition fail counts: min_q 1, triple 1, disc 1, all from s32;
- near collapse: 0 / 4.

**Descriptive difference to TG on shared seeds** (far min_q C_m, shiftqkv − TG): s30 +1.004, s31 +1.029. No test is done.

## Secondary observations (descriptive; not promoted over the primary)

1. **s32 dissociates far from near.**
   - Far is partial: min_q 0.46, triple 0.003, disc H/P2 0.79. Wrong far counts go mostly between H and P2, which share letter 2 (H→P2 1,196; P2→H 1,191), so letter 1 is used only in part at far.
   - Near is high: 0.926 [0.896, 0.949]; both disc ≥ 0.97.
   - In development every run was either high on both or low on both. s32 shows the two can come apart.
   - The integrated draft's reading that "near and far succeed or fail together" is therefore not supported as a general rule. Its wording 「近傍・遠方の照合がそろって成立」 applies only to the 3 passing seeds.
2. **TG reproduces the historical pattern in a weak form.**
   - s31 is letter-2-only at far and near: disc H/P1 0.98, disc H/P2 0.500, P1 accuracy 0.95, L1 pair 0.001.
   - s30 shows no far learning at all: every role ≈ 1/3, both disc ≈ 0.5, the same answer to all 3 queries 0.41. On near it is letter-2-only (C_m on P1 0.62, disc H/P2 0.500).
   - This fits TG's earlier mix of learners and non-learners.
3. **TG near disc H/P2 = 0.500 in both seeds.** This is the "near also lacks letter 1" check proposed in the discussion, obtained here at no extra cost.
   - It shows that letter-1 use is missing on near as well.
   - It does not show that near and far failures share one cause. The remote-interference and forgetting hypotheses stay open.

## Claim (addendum A §A8)

> 2層・D3・距離98〜122・登録した候補構成（零初期化の 1 token causal shift を q/k/v に入れる）で、新しい 4 seed のうち 3 seed（s30, s31, s33）が、事前登録した遠方 2 文字照合の基準を満たした。基準はすべて 95 % 下限で判定し、単純な第 1 文字のみ・第 2 文字のみの方策では説明しにくい片文字競合識別を含む。同時対照 TG（s30, s31）はどちらも基準を満たさなかった。

**Not claimed:**
- a per-seed success rate (P(≥ 3 / 4 | p = 0.5) ≈ 0.31; one of 4 new seeds was partial);
- superiority over shiftq;
- distance extrapolation;
- the mechanism;
- the cause of near 0.00;
- anything about TG in general, SF2 or SRSM;
- that the task and evaluator are correct in general;
- that shortcuts beyond single-letter policies are excluded. E0 was not run: no evaluator and no registered thresholds exist.

## Next (owner; separate cards)

- **E0 card:** define the PairMove, QuerySwap and RowPerm evaluators and their thresholds, then run them forward-only on the 3 passing confirmation models and the 2 development models.
- **q/k/v path ablation:** shiftk and others, including what separates s32 from the other seeds.
- **Porting the shift into SF2:** A2 (selector input 181 + 182 with the shift), or a prior on SF2's attention input.
- **Opening the sealed loss logs for description:** the s32 curve, still improving or flat at 48k. This is allowed after freezing; it has not been done yet.
