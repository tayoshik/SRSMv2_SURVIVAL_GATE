# H95 verdict: post-H94 diagnostics C1–C3, rule D, exploratory descriptors

**Registration.**
- Card `GEN4/H95_POST_H94_DIAG_CARD.md` and `h95_diag.py`: `2aea5eb`, frozen before any run. It is an interim-aware addendum, written with the H94 verdict known.
- Addendum 1 `GEN4/H95_ADDENDUM_1.md` with `h95_explore.py`: `d67f094`, committed before any C1 / C3 / C2 result was opened. It contains:
  - an erratum: the card text had the one-letter pair types swapped; computations are unaffected;
  - a rule-D clarification for rows 1 and 3 firing together;
  - fixed interpretation limits;
  - the exploratory list.
- Results: `RESULTS_H95/H95_ANALYSIS.json` (C1, C2, C3) and `H95_EXPLORE.json`.
- Run times: C1 6 min, C3 31 min, C2 6 min, explore 25 min. All forward / backward on existing checkpoints; no training.

## Rule D (frozen; applied mechanically)

| Row | Criterion | Result |
|---|---|---|
| 1 | ≥ 2 of the near-inferior H94 seeds (6, 8, 9) recover under A (A − actual LB > 0 and ≥ 50 % of the deficit) | **0 / 3**: not fired |
| 3 | oracle − sham pooled pair LB > 0.05 and margin difference > 0, in ≥ 3 / 4 | **0 / 4**: not fired |
| → | row 2: row 1 not fired, inference oracle not established | **propose the candidate-oracle training arm** (new arm; owner decision; not started) |

Rows 1 and 3 did not fire together, so the clarification in addendum 1 was not needed.

The interpretation limits fixed in addendum 1 apply to this proposal (next section). They weaken the case for it; the proposal itself stands as the rule's output.

## C3 Interventions on H94 (H88 for reference)

**Near removal** (near role-balanced accuracy, 500 items):

| Seed | actual | A (far out of the denominator) | B (far values zeroed) | C (far values from another item) | H88 actual |
|---|---|---|---|---|---|
| 6 | 0.549 | 0.490 | 0.512 | 0.545 | 0.732 |
| 7 | 0.718 | 0.595 | 0.671 | 0.693 | 0.724 |
| 8 | 0.383 | 0.373 | 0.371 | 0.389 | 0.731 |
| 9 | 0.623 | 0.417 | 0.399 | 0.567 | 0.746 |

- Removing the far path **lowers** H94 near accuracy, by up to 0.21. The recovery share is negative in every near-inferior seed (s6 −0.33, s8 −0.03, s9 −1.67). A stays inferior to H88 by 0.13–0.36.
- A − B: s6 −0.022 and s7 −0.076 (A below B); s8 and s9 intervals contain 0.
- C (value statistics kept, item content swapped) costs much less than B in s7 and s9.
- In H88, A, B and C change near by ≤ 0.01.
- **Reading** (addendum 1 limits):
  - H94's near computation was learned **with** far-key contributions in it.
  - At these checkpoints, the near deficit is not an inference-time dilution by far mass.
  - The small loss under C suggests that much of the far contribution used for near is not item-specific content.
  - This argues against the separate-softmax arm's premise for these checkpoints. It says nothing about training a separate-softmax model.

**Inference oracle** (far, pooled pair):
- oracle − sham is within ±0.006 in all 4 H94 seeds (every interval contains 0), also with the gate forced open.
- oracle − vperm is within ±0.004.

| Seed | actual | oracle | sham | no-insertion − sham |
|---|---|---|---|---|
| 6 | 0.028 | 0.028 | 0.031 | −0.003 [−0.011, 0.005] |
| 7 | 0.040 | 0.042 | 0.041 | −0.001 [−0.011, 0.009] |
| 8 | 0.035 | 0.018 | 0.017 | +0.018 [0.010, 0.028] |
| 9 | 0.035 | 0.024 | 0.029 | +0.005 [−0.004, 0.015] |

Exploratory insertion record (decision position, first 500 far items):
- The forced positions were mostly new to the top k: 7.5–8.9 of 9 in H94.
- In H94 they received 10–23 % of the attention mass, about the same under oracle and sham.
- In H88 they received only 0.7–1.9 % (closed gate). So the H88 oracle is uninformative.
- **Reading:**
  - In H94, the candidate rows were placed in the selected set and received mass, but this did not change two-letter far behaviour beyond sham.
  - In s8, insertion itself costs (oracle and sham both below no-insertion). By addendum 1, s8's oracle negative is not read as "candidates cannot be used".
  - For s6, s7 and s9 the oracle negative stands at these checkpoints. It is a pooled-metric negative; position prior and push-out are not separated.

## C1 Letter-type pair rates (exploratory columns from `H95_EXPLORE.json`)

| Model | far L1 | far L2 | near L1 | near L2 | far same-answer L1 / L2 | near same-answer L1 / L2 |
|---|---|---|---|---|---|---|
| SF2 H88 s6–9 | 0.008–0.018 | 0.011–0.063 | 0.49–0.53 | 0.49–0.58 | 0.89–0.95 / 0.64–0.94 | 0.23–0.28 / 0.23–0.30 |
| SF2 H94 s6–9 | 0.018–0.036 | 0.034–0.056 | 0.08–0.48 | 0.11–0.48 | 0.83–0.89 / 0.69–0.83 | 0.27–0.57 / 0.27–0.50 |
| TG H86 s6, 8, 9, 10 | 0.000–0.002 | 0.11–0.49 | 0.000–0.002 | 0.09–0.44 | 0.99–1.00 / 0.02–0.36 | 0.99–1.00 / 0.02–0.44 |
| TG H86 s7 | 0.385 | 0.652 | 0.000 | 0.476 | 0.61 / 0.02 | 1.00 / 0.04 |

**Same-answer rate.** The three centre labels are distinct, so a pair answered identically is always wrong. Under independent uniform guessing the same-answer rate would be 1/3.

**Analytic bound** (corrected, addendum 1): a model that ignores query letter 1 scores exactly 0 on L1 pairs (H & P2); a model that ignores letter 2 scores exactly 0 on L2 pairs (H & P1).

**Readings** (descriptive):
- **SF2 at far.**
  - Both arms give the same answer to both queries of a pair in 64–95 % of contexts, far above 1/3. Role accuracies are ≈ 1/3.
  - At the far distance, the decision does not depend on the query, for either letter.
  - The far failure is consistent with query insensitivity at the decision, not only with missing evidence selection.
  - **This is a new primary candidate for the far failure**, and it bears on the row-2 proposal: an oracle-trained selector does not address it.
- **SF2 at near.** H88 uses both letters (L1 and L2 ≈ 0.5; same-answer below 1/3). This repeats H90 on new items.
- **TG.** In 9 of 10 cell-seed conditions, the L1 same-answer rate is ≥ 0.99 and there are 0–2 correct L1 pairs per condition. Behaviourally, TG's output does not depend on query letter 1. In s7–9 it answers P1 (unique letter 2) at 0.95–0.97, and H and P2 at ≈ 0.5.
  - The exception is s7 at far (L1 0.385, same-answer 0.61). This is the seed where H91 measured 0.132 attention on letter 1. At near, s7 is again letter-1-invariant.
  - TG s10 has not learned (role-balanced accuracy 0.34).
  - The "letter-2-only" description is now supported behaviourally. The 181→182 path check is still not done, so this is not a mechanism claim.
- **H94 − H88, type-wise.** L1 +0.007 to +0.021; L2 −0.019 to +0.045. All are small and at the floor, so no type-specific gain is hidden behind the pooled H94 result.

## C2 Gate and salience: local gradients (descriptive; init and 24k only; eval mode, unclipped, main + aux; far batches)

**Gate.** At 24k, layer 1's dL/dg is negative in all 8 trained models (H94 4 / 4, H88 4 / 4), with 0 / 10 batches closing. Descent locally **opens** layer 1.
- Logged H94 layer-1 slopes over 12k–24k, per 1,000 updates: s7 +0.026, s9 +0.005, s6 −0.006, s8 −0.005.
- Layer 0 slopes are −0.016 to −0.031 per 1,000 in all 4.
- Layer 0's local gradient is mixed (H94: 2 opening, 2 closing).
- The local direction and the drift agree for H94 layer 1 in s7 and s9 and disagree in s6 and s8.
- Not resolved, because:
  - the checkpoints hold no optimizer state;
  - C2 used far batches only, while training mixes near and far;
  - clipping and Adam history are not reproduced.

**Salience.**
- At the decision position, the share of items whose evidence is inside the layer's top k falls from init to 24k in 5 of 8 H94 layer-seeds (layer 1: 0.39 → 0.08, 0.24 → 0.32, 0.16 → 0.02, 0.18 → 0.09).
- The boundary margin grows (H94 layer 1 median 0.01–0.04 → 0.14–0.81; H88 up to 2.2).
- A descent step narrows the gap in 0–100 % of batches, without a consistent direction across seeds.

**Near–far gradient cosine** (all parameters, 10 batch pairs):
- H88 at 24k: −0.21, −0.93, −0.44, −0.25 (all negative);
- H94 at 24k: −0.16, −0.16, +0.23, −0.23;
- at init: −0.08 to +0.13.

These cosines are consistent with near and far objectives competing on shared parameters after training; it is not a causal claim.

## Claims

**Allowed:**
- At these H94 checkpoints, removing far contributions does not recover near.
- Forcing the candidate rows into the selected set does not raise far pair rates over sham.
- At far, SF2 answers both queries of a pair identically in most contexts, in both arms.
- TG's output is behaviourally invariant to query letter 1 in 9 of 10 conditions.

**Not claimed:**
- training-time causes;
- "the selector is / is not the bottleneck";
- that a separate-softmax or oracle-trained model would or would not work;
- a TG mechanism;
- any change to H94, H88, the public SF2 claims, S\*, SF3 or SF4.

## For the owner

1. **Rule D's output.** Propose the candidate-oracle training arm.
   - My recommendation is **not** to run it.
   - The inference oracle is negative, with mass delivered to the candidates.
   - At far, the decision is query-insensitive in both arms. Oracle selection alone would not change that.
   - If the series is closed instead, the closing text should name the query insensitivity.
2. **A possible new series.** Query sensitivity at far: why the decision ignores the query when the evidence is far but uses it when near.
3. **TG.** The letter-1 invariance is now behavioural; the 181→182 path check is still pending.
4. **Budget accounting.** H94 ran about 6 min over; H95 used about 68 min of the diagnostic budget.
