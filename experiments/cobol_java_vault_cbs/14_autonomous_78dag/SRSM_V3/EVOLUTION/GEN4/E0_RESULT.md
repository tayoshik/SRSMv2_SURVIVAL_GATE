# E0 result (card `E0_CARD.md`, frozen `06b94a9` before any trained-model E0 output)

**Outcome: `E0_ALL`** — 5 / 5 primary runs are `E0_PASS` (far).

> E0 で定義した近道（位置〔T1・T3〕、問い無視〔T2〕、追加の片文字競合〔T4〕、T5 型のテンプレート漏洩）は、合格 5 run で検出されなかった。

The L1 verdict (「L1 確認基準達成」) is unchanged; E0 narrows its interpretation only. **Known limit (card §2):** partial query-ignoring at the (context, query) level around 25 % passes E0 alone; it is covered by the primary min_q C_m and triple, which these runs passed.

**Records:**
- `RESULTS_E0/E0_RESULT.json` and `e0_run.log`; 504 s, forward only.
- Code sha `c5c968e15e7d8867`, the frozen version. The item sha256 is `11596ce9b78d8429`.
- Torch 2.14.0+cpu, 2 threads.
- Reproducibility: shiftqkv s30 was reloaded and re-evaluated, and the result is **identical**.

## Far (primary), 95 % context-bootstrap bounds

| Run | Base accuracy | T1 CF_cond | T2 QuerySwap (n = 921) | T3 perm − base | T4a diff / capture | T4b diff / capture | T5 leak | E0 |
|---|---|---|---|---|---|---|---|---|
| shiftqkv s30 (conf.) | 0.999 | 1.000 [1.000, 1.000] | 0.999 [0.997, 1.000] | +0.001 [0.000, 0.003] | +0.001 / 0.000 (UB 0.001) | 0.000 / 0.000 (UB 0.001) | 0.279 (UB 0.294) | **PASS** |
| shiftqkv s31 (conf.) | 1.000 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 | 0.000 / 0.000 | −0.001 / 0.001 (UB 0.002) | 0.180 (UB 0.193) | **PASS** |
| shiftqkv s33 (conf.) | 0.992 | 0.997 [0.995, 0.999] | 1.000 [1.000, 1.000] | 0.000 [−0.004, 0.004] | −0.007 [−0.012] / 0.012 (UB 0.016) | −0.003 [−0.006] / 0.006 (UB 0.008) | 0.070 (UB 0.079) | **PASS** |
| shiftqkv s20 (dev) | 0.991 | 0.995 [0.992, 0.997] | 0.998 [0.994, 1.000] | +0.001 [−0.003, 0.005] | 0.000 [−0.002] / 0.006 (UB 0.008) | −0.003 [−0.007] / 0.009 (UB 0.013) | 0.254 (UB 0.270) | **PASS** |
| shiftqkv s21 (dev) | 0.994 | 0.996 [0.994, 0.998] | 1.000 [1.000, 1.000] | −0.000 [−0.004, 0.003] | −0.006 [−0.009] / 0.009 (UB 0.013) | −0.010 [−0.013] / 0.010 (UB 0.014) | 0.115 (UB 0.126) | **PASS** |

Every margin to its bound is large:
- T1 LB ≥ 0.992 against 0.75;
- T2 LB ≥ 0.994 against 0.70;
- the worst diff LB is −0.013 against −0.05;
- capture UB ≤ 0.016 against 0.10;
- leak UB ≤ 0.294 against 0.50.

The near band also passes in 5 / 5 (in `E0_RESULT.json`; not part of the verdict).

## Reference runs (not judged)

| Run | Base | T1 | T2 | T4a capture | T4b diff / capture | T5 | E0 far |
|---|---|---|---|---|---|---|---|
| shiftqkv s32 | 0.737 | 0.783 [0.767] | **0.716 [0.687]** | **0.093 (UB 0.104)** | −0.026 / **0.168 (UB 0.180)** | 0.209 | fail (T2, T4a, T4b) |
| tg s30 | 0.356 | **0.549** | **0.351** | 0.313 | −0.005 / 0.323 | 0.339 | fail (T1, T2, T4a, T4b) |
| tg s31 | 0.650 | 0.800 | 0.928 | 0.152 | **−0.192 / 0.420** | 0.124 | fail (T4a, T4b) |
| tg s20 | 0.452 | **0.647** | **0.489** | 0.240 | −0.069 / 0.406 | 0.261 | fail (T1, T2, T4a, T4b) |

Bold marks bounds that are missed.

**Descriptive:**
- s32 near passes all E0 tests: base 0.979, T2 0.989, captures ≤ 0.031. Its far failures concentrate in the decoy tests, with the letter-2 decoy capturing 0.17, and in QuerySwap.
- TG s31 is captured by the letter-2 decoy (0.42) far and near. This is the letter-2-only pattern again.
- TG s31 passes T2 (0.93). A letter-2-only reader answers queries of distractor rows, which rarely share letter 2 with another row. So T2 alone does not test letter-1 use; T4b does.

## Scope after E0

**Supported** (5 primary runs, far D3 band): the answer follows the queried row's content when it moves (T1) and when all rows are shuffled within band and out of band (T3). It follows queries of non-centre rows (T2). It is not captured by extra rows sharing either query letter (T4). It does not reproduce the removed row's verb when the target is absent (T5).

**Still not established:**
- a seed-general success rate;
- template leakage of types other than T5;
- distance extrapolation;
- the mechanism;
- superiority over shiftq;
- anything about SF2.

**Branch (step 5):** no serious shortcut was found in the primary runs. By the owner's order, the default next step is the SF2 port card, with its estimand fixed first. That card is an owner decision; the owner has said SF2 may be modified.
