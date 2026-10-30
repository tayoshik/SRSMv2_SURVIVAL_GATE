# A3 — READOUT checkpoint-only analysis plan (FROZEN before any analysis output is seen)

**Scope.**
- H28 READOUT (CAND_SF2_010). Frozen best checkpoints `RESULTS/MT_SUBJ_READOUT_s{1..6}.pt` from run 2b (seed 1) and the stability audit (seeds 2–6).
- No retraining.
- Data: the MT-SUBJ TEST set, regenerated exactly as `mt_subj.py` does (`random.Random("GEN3-MT-test-False")`, 2,000 items).
- This is diagnostics of frozen checkpoints only. Nothing here selects or tunes anything. The frozen verdict (`82b584d`) and the audit result (`9b1df2a`) are not changed.
- Also included: the H54 near-miss split (`../GEN4_HYPOTHESES.md`). It uses the saved TEST logits of every run 2b / audit arm. No model is involved.

**Sanity gate.** The re-implemented forward pass in INTACT mode must reproduce `model(ids)` logits to a maximum absolute difference < 1e-4 on every batch. If it fails → IMPLEMENTATION_BUG, stop, nothing is reported.

## Positions (from the generator, `mt_subj.py` `example`)

- Row r occupies positions 6r … 6r+5 = actor ID (0, 1), verb (2), target ID (3, 4), `;` (5).
- The relevant row's target ID equals the subject x.
- x appears nowhere else except the query.
- Query positions: T−3 `?`, T−2 and T−1 the two characters of x. T−1 is the decision position.
- T = 183. Uniform mass per position = 1 / 183.
- **Near-miss row:** a distractor row whose target shares exactly one letter with x.
- **Near-miss item (H54 flag):** all 29 distractor targets are near-miss IDs. This is the generator's "hard" branch. For the other branch the chance is ≈ (28 / 239)^29, which is negligible.

## Attention-mass measures (INTACT readout weights a_j, averaged per item group)

Groups: far items, near items, all items.
- rel_row: mass on the relevant row, plus its parts rel_actor (0–1), rel_verb (2), rel_target_id (3–4), rel_sep (5);
- query: mass on T−3 … T−1, plus its parts q_mark, q_x0, q_self (T−1);
- distractor_row_mean: mean mass per non-relevant row;
- distractor_row_max: maximum over the non-relevant rows;
- nearmiss_row_mean and clean_row_mean: per-row mean over near-miss rows vs the other distractor rows (pooled over items);
- ratios to uniform (6 / 183 per row, 1 / 183 per position).

## Counterfactual readout probes

Only the readout is changed. The SF2 layers, z and the head are unchanged, and the SF2 layers still see every token.

| Mode | Definition |
|---|---|
| INTACT | a = softmax(s) |
| OFF | z' = z (no read) |
| UNIFORM | a_j = 1 / T: same read path and parameters, no query-conditioning |
| MASK_ID | s_j = −∞ at relevant-row target-ID positions (3, 4), renormalised |
| MASK_VERB | s_j = −∞ at the relevant-row verb position (2) |
| MASK_ROW | s_j = −∞ at all 6 relevant-row positions |
| MASK_DROW | s_j = −∞ at all 6 positions of one distractor row (control for MASK_ROW) |
| MASK_DVERB | s_j = −∞ at that distractor row's verb position (control for MASK_VERB) |
| MASK_QUERY | s_j = −∞ at T−3 … T−1 |

**Distractor row choice.** For item i, the distractor row is drawn uniformly from the 29 non-relevant rows by `random.Random(f"A3-drow-{i}")`, so it is identical for all seeds.

**Per mode and seed:** far AUC (frozen FAR-EVIDENCE AUC definition), far acc, near acc, overall acc, and Δ vs INTACT.

## Pre-declared reading rules (exploratory; seeds are the unit)

**EFFECT(mode)** ⇔ mean over the 6 seeds of Δ far AUC ≤ −0.02 **and** Δ far AUC < 0 in ≥ 5 / 6 seeds.

| Question | Rule |
|---|---|
| Q1 READOUT path is used for far items | EFFECT(OFF) |
| Q2 the benefit needs query-conditioning (not only extra parameters or pooled features) | EFFECT(UNIFORM). If EFFECT(OFF) but not EFFECT(UNIFORM) → the benefit is attributed to a non-query-conditioned pooled read |
| Q3 retrieval from the relevant row | EFFECT(MASK_ROW) **and** mean Δ(MASK_ROW) < mean Δ(MASK_DROW) − 0.02 |
| Q4 the verb position is read | EFFECT(MASK_VERB) **and** mean Δ(MASK_VERB) < mean Δ(MASK_DVERB) − 0.02 |
| Q5 the target-ID positions are read | EFFECT(MASK_ID) **and** mean Δ(MASK_ID) < mean Δ(MASK_DROW) − 0.02 |
| Q6 query self-read matters | EFFECT(MASK_QUERY) |

## Interpretation boundary (stated before the results)

- **Contextual mixing.** The final state at a position mixes its causal context through SF2's local window (16) and far paths. The target-ID states (positions 3–4) are 1–2 tokens after the verb, so they can carry the verb. Q4 vs Q5 therefore distinguishes **which positions the read uses**, not "ID matching" vs "verb retrieval" as information types. Calling an effect "ID matching" needs more evidence (e.g. the weight goes to x-matching IDs on rows with a different verb) and is otherwise UNKNOWN.
- **Masking is not ablation of information.** Masking removes the readout's access to positions. Their information can still reach z through SF2. A null effect does not prove the information is unused.
- **Not testable checkpoint-only:**
  - whether **full-context softmax** is necessary (H52 tests an associative alternative);
  - whether the gain comes from the **parameter count** (UNIFORM only partly controls this; a retrained capacity control is needed);
  - transfer to longer T.

  All three stay **UNKNOWN** here.

## H54 (frozen card)

- Near accuracy is split by the near-miss flag for every arm × seed with saved TEST logits (8 run 2b arms; READOUT / SF2 seeds 2–6).
- **Falsifier:** near acc(near-miss items) ≥ near acc(clean items) − 0.05 (mean over the arms) → H54 FALSIFIED.

## Outputs

- `A3_READOUT_ANALYSIS.json`: per seed, aggregate, sanity gate, H54.
- `A3_READOUT_ANALYSIS.md`: tables and the reading-rule outcomes.
- The script refuses to overwrite.

## Addendum A3b (appended 2026-10-31 AFTER the A3 outputs were seen; frozen before A3b is run)

**Why.**
- A3 shows that masking the relevant row's **verb position** removes READOUT's far gain, while masking the target-ID positions does nothing.
- In a causal model, the state at the verb position (6r+2) cannot contain the subject x, which appears at 6r+3…4.
- One alternative explains this without query-conditioning, a **verb-count shortcut**. Distractor verbs are uniform over `sckrpnw`, and the label verb is always one of `s c k`. The label class therefore has, in expectation, one more occurrence among the 30 verbs. A read that pools s / c / k verb positions could exploit that.
- **Status of the rule:** A3's Q2 rule (UNIFORM) tests *content weighting*, not *dependence on the query*. Its "query_conditioning_needed" label over-states what it tests. The A3 rule outcomes are reported as computed, with this caveat.

**A3b probes (READOUT seeds 1–6, same TEST):**

| Probe | Definition |
|---|---|
| QSHUF | readout scores use rq(z) of **another item** (batch roll by 1); keys, values and the item's own z are unchanged |
| QCONST | readout scores use rq(z̄), with z̄ = the mean decision state over the batch |
| COUNT rule (generator only, no model) | score_c = number of rows whose verb is c (c ∈ s, c, k), over all 30 rows; far AUC and far accuracy (argmax, ties broken uniformly) |
| COUNT_EXCL rule | the same count, excluding the relevant row. Under the generator this must be at chance; it is a check of the generator logic |
| VERBSET mass | mean readout mass per distractor verb position whose verb ∈ {s, c, k} vs ∈ {r, p, n, w} (far items) |
| Logit–count association | per seed, the Spearman correlation between the READOUT class score s_c and count_c on far items, pooled over classes |

**Pre-declared reading:**
- **QUERY_DEPENDENT** ⇔ EFFECT(QSHUF) **and** EFFECT(QCONST), using the A3 EFFECT definition.
- **COUNT_SHORTCUT_AVAILABLE** ⇔ COUNT-rule far AUC ≥ 0.55.
- **COUNT_SHORTCUT_USED (supported)** ⇔ COUNT_SHORTCUT_AVAILABLE **and** not QUERY_DEPENDENT **and** VERBSET mass ratio (s / c / k vs r / p / n / w) ≥ 2.
- If COUNT_SHORTCUT_AVAILABLE, MT-SUBJ has a **SHORTCUT** that is independent of distance. That is a generator-validity problem:
  - it is recorded in the Weakness Ledger;
  - it is reported to the owner;
  - the LD-MT generator must remove it **before** LD-MT runs (amendment to `GEN4_HYPOTHESES.md`);
  - the frozen MT-SUBJ verdicts are **not** changed, but their interpretation gets a SHORTCUT caveat.
