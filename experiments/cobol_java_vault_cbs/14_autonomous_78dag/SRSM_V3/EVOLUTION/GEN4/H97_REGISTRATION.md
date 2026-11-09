# H97 registration: verb-permutation diagnostic, selection baselines, main/aux gradient split (exploratory)

**Status.** Exploratory. It enters no rule and changes no verdict. Registered before the main run, after the code check.

**Source and authority.** The owner forwarded the integrated conclusion of the fourth review round (`H96_discussion.md`, 2026-11-09). Its section "自律実行してよい事項" lists items 1–6. These run inside the remaining diagnostic budget, about 1 h 33 min if the 6-min overrun is absorbed there; that accounting is the owner's decision.

**Already seen when registering:**
- everything in H94, H95 and H96;
- the code check (`h97_swap.py check`):
  - synthetic rule models separate the classes: perfect matcher match 1.0; letter-2 rule match 0.667 / misattribution 0.333; constant unstable 1.0;
  - **H94 s6 far, first 20 contexts: unstable 1.0** (a real-data peek, disclosed here).

## Items

1. **Layout and generator audit** (code reading, no run):
   - Decision position: T − 1 = 182 = query letter 2. Query letter 1 is at 181 and "?" at 180 (`render`; `Net.forward` reads `x[:, -1]`).
   - The centre labels are a uniform random permutation of the 3 labels (`rng.shuffle(lab)`). Centre identities, actors and distractors are drawn independently of the labels.
   - Permuting the centre verbs keeps the label set, so it stays in distribution as a label set. Permuting three non-centre verbs keeps the verb multiset.
   - TG s7 far and near use the same code path and item generator; only the far / near bucket differs.
2. **Nulls** for the triple measure:
   - independent uniform guessing: 1/27;
   - context-free fixed map from query to distinct labels: 1/6 (the labels of H, P1 and P2 are a uniform permutation);
   - a query-insensitive model: 0.
3. **Verb-permutation diagnostic**, run on 300 far and 300 near contexts:
   - **Method.** All 6 permutations of the three centre-row verbs. Per (context, query): consistent match / consistent misattribution / unstable; a 3 × 3 role confusion; a mean follow-margin. The analytic null for "consistent with a fixed row" is 3 × (1/3)^6 = 1/243.
   - **Conditions:**
     - H94 s6–9: far, near, and far with oracle insertion;
     - sham: the same permutation on three non-centre rows, where a matching model is invariant;
     - H88 s6–9: the same, with H88 near as the positive control;
     - TG s6–10: far and near.
   - **Predictions written now:**
     - If content reaches the decision but is not matched to the query, SF2 far shows consistent classes, mostly misattribution: about one query matched and two misattributed per context, given its low query-change rate.
     - If content does not reach the decision, SF2 far is mostly unstable, with or without the oracle.
     - H88 near should show high match.
     - TG s6, 8, 9, 10 should show the letter-2 pattern: match on P1; on H and P2, a fixed row that is matched or misattributed.
4. **Selection rate** of the queried row's two target letters at the decision position, against two baselines:
   - uniform: 16 × 15 / (167 × 166);
   - token-type-matched: given the m selected target-letter positions among the M far ones, m(m − 1) / (M(M − 1)).
5. **Gradient routes** (code): the salience enters as a score bias on the selected keys, so it receives gradient through the selected positions, including oracle-inserted ones. Measured here: the main versus aux split for the gate and salience weights of both layers (norms, cosine), on 20 mixed batches of 16.
6. **No-oracle path identity** with the stock model: already verified in H95 (maximum difference 0.0); `h95_diag.fwd` is reused unchanged.

Not done (owner): training, new arms, the TG cut, ledger tooling beyond a template.
