# Information roles of positions 181 and 182 (input to the SF2 port card; code reading + generator count)

## 1. Facts from the code

- **Sequence.** T = 183 tokens: 30 rows of 6 tokens, then the query `?` (180), letter 1 (181), letter 2 (182) (`mt_subj_v3.render`). Every row is `actor(2) verb target(2) ';'`: positions 6s, 6s+1 (actor), 6s+2 (verb), 6s+3, 6s+4 (target), 6s+5.
- **Decision.** The decision is read at **182 only**: `Net.forward` takes `z = x[:, -1]`.
- **Oracle.** The label is the verb of the unique row whose target equals letters 181 + 182 (`mt_subj_v3.oracle`). The answer row's verb sits **before** its target (6s+2 vs 6s+3/6s+4).
- **Centres.** The 3 centre ids are a hub triple, H = ab, P1 = ad, P2 = cb (`mt_subj_v3d2l.hub_triple`); the query is one of them with probability 1/3 each. In D3-far the centres lie in slots 10–14 (positions 60–89, distance 98–122 from 182). In near, they lie in slots 25–29.
- **The 27 distractor rows.** They are spread over all other slots, including the 2 non-centre in-band slots. Their verbs are a fixed multiset (s, c, k four times each, plus r, p, n, w).

## 2. What one letter determines (generator count, 4,000 items, `labels = {answer}` among rows with a label verb)

| Queried role | Letter 1 only: centres / band / all rows | Letter 2 only: centres / band / all rows |
|---|---|---|
| H = ab | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| P1 = ad | 0.00 / 0.00 / 0.00 | **1.00** / 0.97 / 0.63 |
| P2 = cb | **1.00** / 0.96 / 0.62 | 0.00 / 0.00 / 0.00 |

So:
- 182 (letter 2) alone determines P1.
- 181 (letter 1) alone determines P2.
- Only the pair determines H.

A one-letter reader is right on one role and at chance 1/2 between two rows on the other two (the "2/3 ceiling"). Outside the band, distractors that share the letter cut the uniqueness to 0.62–0.63. This is why the band carries the matching problem.

## 3. Consequences for where a shift can act

**Query side (decision at 182).** 182 holds letter 2 itself. Letter 1 is at 181, one step back.
- In TG and SF2 it must be moved by attention. 181 is inside SF2's local window (16), so SF2 can reach it locally.
- A causal one-token shift puts x_181 into 182's own input in every layer.
- A2 audit item 1: letter 1 at the block-1 input of 182 was linearly identifiable ≥ 0.90 in only 3 / 8 SF2 / S1 models. Letter 2 was 1.00 everywhere.

**Key side (rows).** A row's id is 2 tokens (6s+3, 6s+4), and its verb is 2 tokens earlier (6s+2).
- With a one-token shift, 6s+4 contains both id letters. That is a two-letter key at one position.
- The verb reaches 6s+4 only after 2 steps: a shift in layer 0 (6s+2 → 6s+3), then a shift in layer 1 (6s+3 → 6s+4), or attention. A shift on keys alone does not place the verb next to the key.

**SF2 far access.** Far access is by query-independent salience (top-16 over positions outside the window; W17).
- Information at 181 and 182 cannot steer which far rows are selected; it can only shape how the selected keys are read.
- **(a) A2 type** (the selector reads 181 + 182): this makes far selection query-dependent. It targets the W17 / A2 gap.
- **(b) L1 type** (shift inside SF2 attention): this gives two-letter keys and a two-letter query at 182. It does not change the selector, so far selection stays query-blind.
- These are different estimands. (a) asks whether query-conditioned selection plus a two-letter query suffices. (b) asks whether two-letter keys and query suffice inside SF2's existing access, which W17 suggests is not enough on its own.

## 4. Implementation notes for the card (no decision)

- **Shift on the residual input of SF2 attention**, as in L1: q, k and v come from x_t + W·x_{t−1}, with W zero-initialised.
  - The salience reads h_j; whether it also gets the shifted input is a design choice that must be fixed.
  - If it does, (b) also changes the selector's inputs, but not their query dependence.
- **Query-conditioned selector:** for (a), the selector score must depend on 181 + 182, for example sal_j = ⟨f(h_181, h_182), g(h_j)⟩ at the decision position.
  - Hard top-k passes gradient only to selected keys (A2 audit item 2).
  - The gate mass route (A2 audit item 3, `BYPASS_ESSENTIAL` in S1) must be specified. Without it, selected far mass stayed ≈ 0.01.
