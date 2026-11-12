# SF2 port, development result

**Records:**
- card `SF2_PORT_CARD.md` (`e4f3e8a`); addendum 1 (`a381abf`, file-name collision, deviation disclosed);
- diagnosis card `SF2_DIAG_CARD.md` (`5d863de`);
- `RESULTS_SF2P/SF2P_DEV_EVAL.json` and `eval.log`; `RESULTS_SF2P/SF2_DIAG_RESULT.json` and `diag.log`; `RESULTS_SF2P/chain.log` and `run.log`.

## Outcome: `NONE`

k = B 0 / 2, (a) 0 / 2, (b) 0 / 2. `flag_B_partial` is not raised. The card's wording:

> Neither modification reaches the criteria at 48k; the SF2 port is not supported. Any change needs a new card.

## Validity and operations

**Runs.** 6 / 6 completed 48,000 updates, each with rc 0 and a `done` line:

| Run | Time (s) | Max RSS (MB) |
|---|---|---|
| B40 | 9,633 | 1,150 |
| a40 | 13,493 | 1,355 |
| B41 | 9,364 | 1,146 |
| a41 | 13,428 | 1,340 |
| shift40 | ≈ 9,640 | — |
| shift41 | 9,800 | 1,169 |

No VM restart and no resume occurred.

**Resume test (corrected design) PASS.** c1 = c2 = r = `032213ecc5032a25`, with determinism SAME.

**Addendum 1.** The (b) runs were first skipped by a case-insensitive file-name collision. B and (a) were opened before (b) was trained (deviation). (b) was then trained under the frozen code with fixed file names, and all 6 were evaluated afresh. The B / (a) values equal those of the partial evaluation.

**Time:**
- chain 12:08 (11-12) → 07:45 (11-13): ≈ 19.6 h, inside the 20 h normal cap;
- plus the diagnosis battery, ≈ 0.55 h: ≈ 20.2 h in total, **above the 20 h normal cap and inside the 24 h absolute cap** (disclosed).

## Primary results (development set `MTv3d2l-SF2P-dev-eval`, 1,000 far and 500 near)

| Run | Far min_q C_m [LB] | Far disc H/P1 / H/P2 | Far triple | Near min_q C_m [LB] | Near disc | Near triple | Gate σ (l0, l1) |
|---|---|---|---|---|---|---|---|
| B40 | −0.004 [−0.008] | 0.501 / 0.500 | 0.000 | 0.474 [0.423] `NEAR_COLLAPSE` | 0.85 / 0.85 | 0.260 | 0.015, 0.022 |
| B41 | −0.004 [−0.007] | 0.501 / 0.501 | 0.000 | 0.479 [0.428] `NEAR_COLLAPSE` | 0.85 / 0.85 | 0.242 | 0.013, 0.018 |
| a40 | −0.018 [−0.027] | 0.501 / 0.497 | 0.000 | 0.461 [0.407] `NEAR_COLLAPSE` | 0.84 / 0.85 | 0.230 | 0.119, 0.136 |
| a41 | −0.015 [−0.021] | 0.500 / 0.500 | 0.000 | 0.458 [0.408] `NEAR_COLLAPSE` | 0.85 / 0.83 | 0.234 | 0.071, 0.132 |
| shift40 (b) | −0.006 [−0.010] | 0.501 / 0.501 | 0.000 | **0.816 [0.779]** | 0.96 / 0.94 | 0.628 | 0.018, 0.028 |
| shift41 (b) | −0.002 [−0.004] | 0.500 / 0.500 | 0.000 | **0.811 [0.769]** | 0.95 / 0.94 | 0.608 | 0.012, 0.015 |

**Far.** Far answers are at chance in all 6 runs: C_m ≈ 0 for every query and both disc values at 0.50. This is not a one-letter pattern; far content is not used at all.

**Near.** Descriptive; not part of the label. The shift (b) raises near two-letter matching (min_q 0.47 → 0.81, triple 0.25 → 0.62). (a) does not change near.

## Diagnosis battery (descriptive for failing runs, card §4)

**Far output tests.** All 6 runs fail T2 and T4, as answers at chance must (base accuracy 0.33, capture ≈ 0.33). T1, T3 and T5 pass trivially, because a near-random answer is unchanged by moving rows. No interpretation is drawn.

**Selection at the decision position 182** (300 far contexts × 3 queries):

| Run | l0: queried row selected (any / both target tokens) | l0 mass on row | l1: selected (any / both) | l1 mass on row |
|---|---|---|---|---|
| B40 | 0.160 / 0.001 | 0.0009 | 0.114 / 0.001 | 0.019 |
| B41 | 0.234 / 0.007 | 0.0008 | **0.844 / 0.382** | 0.020 |
| a40 | 0.001 / 0.000 | 0.0001 | 0.353 / 0.001 | 0.021 |
| a41 | 0.217 / 0.019 | 0.0011 | 0.222 / 0.001 | 0.017 |
| shift40 | 0.256 / 0.011 | 0.0006 | 0.011 / 0.000 | 0.025 |
| shift41 | 0.097 / 0.000 | 0.0009 | 0.063 / 0.000 | 0.0004 |

For comparison, the near mass on the queried row is 0.13–0.17 in all runs.

**Reading (descriptive):**
- **Mass.** Far mass on the queried row stays at ≤ 0.025 in every run. That holds even where the row is selected (B41 layer 1: 84 % of cases), and even where the gate opened to 0.12–0.14 under separate normalisation ((a)).
- **Selection.** (a)'s query-conditioned selector did not learn to pick the queried row. Selection of both target tokens is ≤ 0.02.
- Far access in SF2 therefore stops at **selection and mass together**. This reproduces the A2-audit pattern (items 2 and 3) under both modifications at 48k.

## Scope

**Not claimed:**
- "SF2 cannot" (only 48k, 2 seeds, these two packages);
- any mechanism;
- the interaction of (a) and (b) (untested by design).

L1's success with TG + shift and this failure are consistent with the bottleneck being SF2's far access, not two-letter binding. That is a reading, not a test.

**Next (owner; new card needed).** Options include:
- a mass route that does not pass the gate, for example an S1-style bypass for selected far keys in natural training;
- supervised or auxiliary training of the selector;
- (a+b);
- closing the SF2 port line with this result.
