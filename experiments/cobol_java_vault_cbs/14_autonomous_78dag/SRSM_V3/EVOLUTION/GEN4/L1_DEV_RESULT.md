# L1 development result: PC-SHIFT1 on 2L D3

**Records:**
- card and code `c953d1f` (frozen before training);
- results `RESULTS_L1/L1_DEV_EVAL.json`, `RESULTS_L1/chain.log`, `RESULTS_L1/run.log`, `RESULTS_L1/sealed/`.

**Outcome: `D1_PROMISING`.** All 4 shift runs are PROMISING under the frozen rule. This is a development-stage label, **not a success claim**. The card's next step is a confirmation card on new seeds, whose budget is the owner's decision.

## Validity

- Resume test PASS (bit-identical, `a2b7434a97e13534`).
- 5 / 5 runs completed 48,000 updates (rc 0, `done` with a state hash), with no resume or restart.
- Run time 2,484–2,675 s each; max RSS ≤ 683 MB; no VM restart.
- Sealed logs were not viewed before evaluation.
- Wall clock 11:06 → 14:55 = 3.82 h, inside the 5 h normal cap. Stage 0 used about 0.35 h.

## Results (natural condition, no forcing; 1,000 far and 500 near contexts)

| Run | Far min_q C_m [95 %] | Far triple, all 6 permutations | disc H/P1 | disc H/P2 | L1 / L2 pair | Near min_q C_m | Near triple, all 6 permutations | Label |
|---|---|---|---|---|---|---|---|---|
| shiftq s20 | 0.156 [0.105, 0.169] | 0.048 | 0.831 | 0.615 | 0.18 / 0.38 | 0.026 | 0.000 | PROMISING |
| shiftq s21 | **1.000** [1.000, 1.000] | **1.000** | 1.000 | 1.000 | 1.00 / 1.00 | 0.999 | 0.996 | PROMISING |
| shiftqkv s20 | **0.980** [0.969, 0.986] | **0.941** | 0.995 | 0.994 | 0.98 / 0.98 | 0.977 | 0.942 | PROMISING |
| shiftqkv s21 | **0.974** [0.964, 0.984] | **0.955** | 0.993 | 0.998 | 0.98 / 0.98 | 0.993 | 0.980 | PROMISING |
| tg s20 (control) | −0.022 [−0.064, −0.018] | 0.000 | 0.710 | **0.499** | 0.00 / 0.21 | −0.019 | 0.000 | — |

**TG control.** It shows the known letter-2-only pattern again: H/P2 discrimination at 0.50, L1 pair 0, and the same pattern on near.

**shiftqkv.** Both seeds reach near-ceiling far **and** near two-letter matching. min_q C_m is ≥ 0.97, triple over permutations is ≥ 0.94, and both one-letter competitions are ≥ 0.99. Every shortcut policy in the stage-0 table scores ≈ 0 on min_q C_m and on triple over permutations.

**shiftq.** One seed reaches the ceiling (s21). The other is partial (s20: min_q 0.16, and near also weak). It passes the PROMISING bar only narrowly (disc H/P2 0.615 vs the 0.60 bar).

## Selecting the confirmation candidate

The card says to pick the best PROMISING variant by far min_q C_m, with ties broken by triple over permutations. It does not say how to combine the two seeds of a variant. This ambiguity is disclosed here:

| Reading | shiftqkv | shiftq | Picks |
|---|---|---|---|
| Mean over seeds | 0.977 | 0.578 | shiftqkv |
| Worse seed | 0.974 | 0.156 | shiftqkv |
| Best single run | — | 1.000 (s21) | shiftq |

The mean and the worse-seed readings both pick shiftqkv; only the best-single-run reading picks shiftq. **The candidate is `shiftqkv`.**

## Reading (development level; scope)

1. **The project has, for the first time, a model that does far (distance 98–122) two-letter matching on 2L D3 in the natural condition.** The task and generator are unchanged; the architecture adds a zero-initialised causal one-token shift. This answers the open "task too hard?" question at development level. The task is learnable by a 2-layer model when a previous-token mixing prior is available. Confirmation on new seeds is still required.
2. **The stage-0 diagnosis fits.**
   - TG lacked letter 1 on both sides: query at 182, row key at D.
   - The shift that reaches q, k and v worked in 2 / 2 seeds.
   - The query-only shift worked in 1 / 2. A layer-0 query shift can, in principle, still move C into D's representation through attention, which may explain s21.
   - This is a reading, not a tested mechanism.
3. **Limits:**
   - Nothing is claimed about plain TG, SF2, or the SF2 selector / gate.
   - 2 seeds per variant.
   - A 24k copy exists but is not evaluated.
   - The δ for "success" has not been frozen yet; that belongs to the confirmation card.

## Next (owner)

Confirmation card `L1_CONFIRM_CARD_DRAFT.md`. Its budget is the owner's decision.
