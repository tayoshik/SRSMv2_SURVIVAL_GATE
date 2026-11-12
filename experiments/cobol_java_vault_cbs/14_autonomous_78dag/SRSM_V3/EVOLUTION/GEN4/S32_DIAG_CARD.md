# s32 diagnosis card, version 1 (frozen BEFORE the sealed loss logs are opened; exploratory, no verdict)

**Owner instruction (2026-11-12).** Save the first version of a diagnosis card, then open the sealed loss logs and look for the factor that separates the 2 groups. A forward intervention on the shift component is exploratory.

**Not opened before this card.** None of the sealed logs of the confirmation runs (`RESULTS_L1C/sealed/*.jsonl`) has been viewed. The repeat-training comparison used `cmp` only.

**Seen before this card:**
- every evaluation output of s32;
- `TABLES.json` and `STEP2_TABLES.json`;
- E0;
- the H−P2 score histogram in `S32_EXPLORE.md` §2.

Every analysis below is descriptive. None changes RL-051 or RL-053.

## D1. Sealed loss logs (descriptive)

**Runs.** shiftqkv s30–s33 and tg s30–s31 (`RESULTS_L1C/sealed/`).

**Per run:**
- main loss and aux loss at every 1k;
- `w_prev_norm` per layer (shift runs).

**Summaries fixed now:**
- (i) the first checkpoint where main loss ≤ 0.10;
- (ii) the least-squares slope of main loss over the last 9 checkpoints (40k–48k), per 1k;
- (iii) main loss at 24k and at 48k;
- (iv) `w_prev_norm` at 48k per layer.

**Wording rule.** s32 is called "still improving at 48k" only if its slope (ii) is negative and its magnitude exceeds 3 × the median absolute slope of s30, s31 and s33. Otherwise it is called "flat at 48k".

## D2. What separates the 2 groups of far contexts (s32)

**Group definition.** Far confirmation contexts, H query, p(H) − p(P2), with p the mean probability over the 6 permutations (`dump_shiftqkv_s32.json.gz`).
- **Group I** (indifferent): −0.2 ≤ diff ≤ 0.2.
- **Group S** (separating): diff > 0.2.
- Contexts with diff < −0.2 are excluded and counted.

The ±0.2 band was chosen **after** seeing the histogram (disclosed). A second, pre-existing definition is reported alongside: H/P2 identical predictions on all 6 permutations (`ident_H_P2`).

**Candidate factors (fixed now; computed from the regenerated confirmation items, RNG `MTv3d2l-L1-confirm-eval`):**

| Factor | Definition |
|---|---|
| F1 | distance of the H row (4 bins of 8) |
| F2 | distance of the P2 row (4 bins) |
| F3 | H row before P2 row (slot order) |
| F4 | slot gap between H and P2 |
| F5 | number of distractor rows (any slot) whose target starts with H's letter 1 |
| F6 | number of distractor rows whose target ends with H's letter 2 |
| F7 | an in-band non-centre row's target shares a letter with H |
| F8 | H's verb (s / c / k) |
| F9 | identity of letter 1 (16 levels) |
| F10 | letter 1 of H also occurs as an actor letter in a band row |

**Statistic.** The share of group I per factor level, with a chi-square test of independence. The factor is binned as above, and levels with fewer than 20 contexts are merged into a neighbour.
- Bonferroni over 10 factors × 2 group definitions (α = 0.05 / 20).
- Effect size: Cramér's V.
- A factor is called "associated" only if it passes Bonferroni **and** V ≥ 0.10. Otherwise it is "no association detected".
- The same table is computed for s33 with the same definitions, as a reference; its group I is expected to be nearly empty.

## D3. Forward intervention on the shift component (s32; reference s33)

**Conditions.** At inference, set `blocks[l].attn.shift.weight` to 0 for:
- l = 0;
- l = 1;
- both.

**Statistics.** On the confirmation items (`l1_harness.evaluate`, the frozen functions): far and near min_q C_m, triple, disc H/P1 and disc H/P2, and `ident_H_P2`.

**Wording rule.** A layer is called "required" in that model if zeroing it lowers far min_q C_m by ≥ 0.30. Otherwise it is "not required at this level". This is about the trained model's use of the component, not about training.

## Out of scope

- Training of any kind: perturbed re-runs, crossing data / order / init. These need a training card from the owner.
- Any change to RL-051 or RL-053.
- Any change of thresholds.
