# H90 near-band two-letter dependence of existing checkpoints: card (FROZEN before any H90 code or run)

**Type.** Exploratory diagnostic.
- Forward pass only, on existing checkpoints. No training, no backward pass, no probe fitting.
- Cap 60 min.
- It does not change H88 (S3), H89 (stopped, no result) or any frozen endpoint.

**Trigger and authority.**
- H89 addendum 1 (`3120aa9`) found that frozen SF2 (H88) is above the one-letter ceiling on near dev items (0.72–0.76, roles equal). It proposed H90.
- The owner then forwarded an external review (ChatGPT and Claude, 2026-11-09). Its recommended decision is to run H90 as an exploratory, forward-only diagnostic with revised criteria: role-sum constraints instead of acc_H alone; valid-input counterfactuals instead of out-of-distribution deletion; seed-level judgment, 3 of 4.
- This is a forward-only diagnostic of existing checkpoints, run under the standing permission to take the recommended option.

**Criteria choice.** The thresholds below were set after the near observation. Results are exploratory confirmation, not confirmatory evidence.

## 1. Generator audit (code read, `mt_subj_v3d2l.py`, `mt_subj_v3.py`)

| Point | Finding |
|---|---|
| Queried role | `role = rng.randrange(3)`, drawn independently of the context draws |
| Slot of each role | the 3 centre slots are `rng.sample(band, 3)`; the centre-to-slot map depends on the shuffled labels and y. So **which slot holds H, P1 or P2 varies per item**: no fixed query → position map |
| Near / far | the `far` flag is drawn before and independently of the answer; all 3 centres are in the same band. Near = slots 25–29 (distance 8–32) |
| Answer | the verb of the row whose target equals the query; the 3 centre verbs are distinct (`lab` is a permutation of `sck`) |
| Row | actor (2), verb, target (2), `;`. The query letters are compared with the target letters |

Because the slots are random, picking the queried row requires reading the row contents. The review concern that a counterfactual test could be passed by a query-string → role map does not apply here, since a role is not tied to a position.

## 2. Test (valid inputs only)

**Items.** 1,000 fresh near contexts of cell D3: `random.Random("MTv3d2l-H90-D3")`, `example_v3(..., with_meta=True)`, keeping items with `far == False` until there are 1,000.

For each context, three valid inputs are built: the same rows, with the final two query tokens set to H, to P1 and to P2. The label of each is the label index of the verb of the row whose target equals that query. As a check, the label of the original query must equal the generated y.

**Pair measures, per context.**
- **L1 pair** (H vs P2: `ab` vs `cb`, which differ only in letter 1): the model is correct on both.
- **L2 pair** (H vs P1: `ab` vs `ad`, which differ only in letter 2): the model is correct on both.

The two answers in a pair always differ. So a model that ignores the differing letter gives (nearly) the same prediction for both inputs and scores about 0 on that pair. This holds whatever its role bias. A random guesser scores 1/9.

**Per-run success.**
- the L1-pair rate is ≥ 0.25 **and** the L2-pair rate is ≥ 0.25;
- both 95% bootstrap lower bounds are ≥ 0.15 (bootstrap over contexts, 2,000 resamples, `random.Random("H90-boot")`).

**Primary.** `SF2_NEAR_BOTH_LETTERS` if at least 3 of the 4 H88 SF2 runs (D3, seeds 6–9, 24,000) succeed. Otherwise `NOT_SHOWN`.

**Reference (not counted).** TG H86 D3 seeds 6–10 at 48,000.
- Expected: L1-pair rate about 0, because TG ignores letter 1. L2-pair rate is free.
- If any TG learner has an L1-pair rate ≥ 0.15, the flag `TG_L1_NOT_NULL` is reported: the null assumption is questioned, and the result is read with that caveat. It does not change the label.

**Secondary (descriptive, no label).**
- per-role accuracy and the sums acc_H + acc_P2 and acc_H + acc_P1. One-letter models give ≤ 1.
- the three-query all-correct rate;
- the same measures on the original 1,001 near dev items, to reproduce addendum 1;
- a split by the farthest centre's distance: 32 (slot 25 used) versus ≤ 26.

## 3. Claims

**If `SF2_NEAR_BOTH_LETTERS`:** the saved SF2 checkpoints' near-band predictions depend on both query letters, on valid inputs, with the answer row located by content.

Not claimed:
- an ordered or non-additive binding (additive letter matching suffices on this generator);
- TWO_LETTER;
- far-path ability;
- the mechanism (local attention, state channel or residual);
- that TG cannot.

**If `NOT_SHOWN`:** the near accuracy of addendum 1 is not evidence of two-letter dependence.

**Next.** Any training follow-up goes to the owner, under a new number. Candidates: fixed-band selection screen; gate change; a local variant with anti-shortcut conditions.
