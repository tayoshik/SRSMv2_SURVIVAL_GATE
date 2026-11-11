# L1 confirmation, addendum A (registered BEFORE the confirmation evaluation was opened)

**Status.** Registered 2026-11-11, about 18:45 JST. At that time:
- runs shiftqkv s30, tg s30 and shiftqkv s31 had completed;
- run s32 was training; tg s31 and shiftqkv s33 had not started;
- no confirmation model had been evaluated;
- the sealed loss logs had not been opened.

Only `done` lines (rc, state hash, time, RSS) have been read.

**Basis.** The owner's integrated conclusion of the external discussion (ChatGPT / Claude) on the development result and the draft card. It was received after `L1_CONFIRM_CARD.md` had already been frozen (`ac8146f`) and training had started.

**Relation to the frozen card:**
- The card is not modified.
- Training is unchanged: same arms, same seeds and order, 48k fixed, no extension.
- The card's evaluation `l1_confirm_eval.py` still runs as frozen, and its C1 / C2 / C3 outcome is reported as the **original-card outcome**.
- **The primary verdict is the addendum-A outcome below.** Both outcomes are reported side by side, whatever they are; neither is chosen afterwards.

## A1. Per shiftqkv seed: `FAR_PASS` (all by 95 % lower bound)

Every lower bound comes from a context bootstrap: 2,000 resamples, with the original context as the unit.

| Condition | Threshold | Bootstrap |
|---|---|---|
| far min_q C_m LB | ≥ 0.80 | min taken inside each resample, as before |
| far triple over all 6 permutations, LB | ≥ 0.80 | the per-context indicator; the 6 permutations are not independent samples |
| far disc_H_P1 LB and far disc_H_P2 LB | each ≥ 0.90 | contexts resampled; the ratio pooled as in `l1_harness.disc` |

A value equal to its threshold passes.

Change from the card: the card judged triple and disc by point estimate. This change was decided after the development result had been seen; the confirmation data had not been seen.

## A2. Near (not gating)

- near min_q C_m [95 %] is always reported, together with per-query C_m.
- If near LB < 0.50, the run is flagged `NEAR_COLLAPSE` and the report says "far acquisition came with a near collapse".
- No near-maintenance claim is made in this addendum. Wording such as 「近傍・遠方の照合がそろって成立」 may be used only descriptively, with the numbers.

Change from the card: near (N) was gating at LB ≥ 0.50.

## A3. Overall

| k = FAR_PASS seeds of 4 | Label |
|---|---|
| 3–4 | `A_MET`: 「L1 確認基準達成」 |
| 2 | `A_SPLIT`: 未達 (results split; no automatic extra seeds; any follow-up is a new card) |
| 0–1 | `A_NOT_MET`: 未達 |

The label 「陽性対照確立」 is not used. With a true per-seed success rate of 0.5, P(≥ 3 / 4) = 5/16 ≈ 0.31; 3 / 4 is an operating rule, not an estimate of the success rate.

The report also shows, separately, for each seed:
- every seed's continuous values with their CIs;
- the worse seed and the median;
- per-condition fail counts;
- the pass count.

No CI is placed on a 4-seed mean.

## A4. TG concurrent control

- **Role:** monitoring the pipeline and checking that the historical TG pattern reproduces.
- **Statistics:** the same as above.
- **If a TG seed meets all of A1:** the run is flagged `TG_AUDIT`. Hashes, data, configuration and evaluator are audited. It is not an invalidation.
  - The shiftqkv verdict is unchanged.
  - The reading that "the shift is needed" is withdrawn if the audit finds nothing.
- **Descriptive comparison:** on seeds 30 and 31, the per-seed difference shiftqkv − TG is reported. No test is done.

## A5. Technical invalidity

**Invalid only for:**
- NaN / non-finite;
- non-zero rc;
- a corrupt checkpoint;
- a hash or configuration mismatch.

Poor performance is never a reason.

**Handling:**
- An invalid run is rerun once with the same seed and settings, from scratch.
- If it is still invalid, it counts as not passing, and the denominator stays 4.
- The chain's frozen behaviour (CHAIN_STOP on rc ≠ 0; one restart from scratch on an interrupted run) is consistent with this. A rerun after a CHAIN_STOP is started by hand under this rule, within the 7.0 h absolute cap.

## A6. Diagnostics (not gating; reported for every run)

- per-query C_m;
- `errors_to_role`: which competitor receives the wrong permutation counts;
- the original card's quantities (pairs, single triple, `same_answer_3q`).

**Not in this addendum, because no evaluator and no registered thresholds exist in the records:**
- the E0 counterfactual battery (PairMove, QuerySwap, RowPerm, decoys);
- distance extrapolation, which also needs items outside the generator's registered band.

A search of the repository and the discussion files found no definitions and no "existing plan values". Defining them now would be inventing them. These become a separate card, owner (see `L1_CONFIRM_RESULT.md` when written). The claim sentence therefore does **not** include the integrated draft's clause on a counterfactual audit.

## A7. Disclosure: resume test

- `RESULTS_L1C/chain.log` records `RESUME_TEST FAIL a=a2b7434a97e13534 b=647f6b7cf92a22b6`.
- **Cause:** `--stop-at 500` only takes effect at the first checkpoint (1,000 = the end of the test). The test therefore compares two uninterrupted 1,000-update runs and never exercises a mid-run resume. This also holds for the development chain, whose PASS showed determinism, not resume.
- **This time:** the two runs differ at float precision. The loss at 1,000 updates was 1.12339270 vs 1.12339282, about 1e-7 relative, so the divergence comes from CPU nondeterminism. Run a equals the development hash.
- **Consequences:**
  - bit-exact reproduction of a run is not guaranteed on this machine;
  - completed confirmation runs are uninterrupted and valid;
  - an interrupted run is restarted from scratch (the frozen chain path).

## A8. Claim if A_MET

> 2層・D3・距離98〜122・登録した候補構成（零初期化の 1 token causal shift を q/k/v に入れる）で、新しい 4 seed のうち少なくとも 3 seed が、事前登録した遠方 2 文字照合の基準を満たした。この基準には、単純な第 1 文字のみ・第 2 文字のみの方策では説明しにくい片文字競合識別を含む。

**Not claimed:**
- the success rate;
- superiority over shiftq;
- distance extrapolation;
- the mechanism (induction head etc.);
- the cause of near 0.00;
- anything about TG, SF2 or SRSM;
- that the task, generator and evaluator are correct in general. What is shown is only that the task is answerable, and that the primary measures separate a matching model from TG.

## Code

- `l1_confirm_eval_a.py`: reuses `l1_confirm_eval.items()`, `l1_harness`, and `h98_metrics.per_context`. It was unit-tested on synthetic rows: the pooled disc equals `l1_harness.disc`.
- Run after the frozen evaluation. Output: `RESULTS_L1C/L1_CONFIRM_EVAL_A.json`.
