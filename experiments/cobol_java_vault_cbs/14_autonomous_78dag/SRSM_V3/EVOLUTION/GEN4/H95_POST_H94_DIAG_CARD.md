# H95 post-H94 diagnostics (C1–C3) and the last-arm selection rule: card (FROZEN before any H95 run)

**Status: interim-aware prospective addendum.** This is not a full pre-registration. When writing it I knew the full H94 verdict (`GEN4/H94_VERDICT.md`, `50e3fb1`):
- `IMPROVEMENT_NOT_DETECTED`;
- near non-inferior only in s7 (s6, s8, s9 inferior);
- gate final sigmoid 0.33–0.58;
- far weight 0.22–0.59;
- band share fell in 6 / 8.

I had **not** seen any of the type-split pair rates, intervention results or gradient measures below. The criteria are fixed on those unseen quantities.

**Authority.**
- The owner forwarded the integrated review of the post-H94 plan (2026-11-09). Its conclusion sets diagnostics C1–C3, at most 1 h each, each run after a frozen card, plus the selection rule D frozen before C.
- Claude runs C1–C3 under the standing permission (forward / backward on existing checkpoints, about 3 h in total).
- **Owner-reserved, not started:**
  - any training arm: both candidate arms are new arms;
  - the series' total budget (proposed: 17 h cumulative);
  - the series' closing text;
  - task changes.
- C2 is the gradient diagnostic previously called H93; it is folded into this card, and H93 stays unused.

**Common.**
- Items: the H94 analysis items (`random.Random("MTv3d2l-H94-D3")`), 1,000 far and 500 near, with the same contexts as the H94 primary.
- Models: H94 s6–9 and H88 s6–9 (SF2); TG H86 s6–10 (C1 only); seed-rebuilt initial models (C2 only).
- Pair definitions (H90):
  - **L1 pair** = H and P2 correct (the two differ only in letter 1);
  - **L2 pair** = H and P1 correct (they differ only in letter 2).
- Paired bootstrap: context level, 2,000 resamples, 95 %.
- Nothing here modifies the H94 verdict.
- Code: `h95_diag.py`, with the attention override set on module instances only. Frozen files are not touched.
- Output: `GEN4/RESULTS_H95/H95_ANALYSIS.json`.
- Cap: 60 min per part (`timeout`).

## C1 Official measures by letter type and the one-letter bound (descriptive)

**Analytic bound, from the generator.**
- `render` gives the three centre rows a permutation of the 3 labels, so H, P1 and P2 always carry **distinct** labels.
- A model whose output does not depend on query letter 1 gives the same answer to H (ab) and P1 (ad), so it scores **exactly 0 on L2 pairs**.
- Likewise, a model that ignores letter 2 scores exactly 0 on L1 pairs.
- So a one-letter model can reach a pooled pair rate of up to 0.5. Only **min(L1, L2) > 0** indicates use of both letters.
- No empirical tie-break search is needed.

**Measures.**
- far and near L1, L2, min(L1, L2), and pooled, for H94, H88 and TG;
- paired L1 and L2 differences H94 − H88.

## C2 Gate and salience: effective update (descriptive; the former H93)

**Time points.**
- The seed-rebuilt init and the 24,000 checkpoint, for H94 and for H88. The aux head at init is rebuilt from the same RNG stream as in training.
- **No intermediate checkpoints exist**; only the logged gate values every 500 steps. The review's intermediate time point cannot be measured without retraining. I record this and do not retrain.

**Loss and batches.**
- Loss: the training loss, main CE + 1.0 × aux CE (`ld_h68.py:65-67`), without clipping.
- Batches: 10 far batches and 10 near batches of 50 items, from the H94 items (original query).

**Measures per model.**
1. **Gate.**
   - dL/dg per layer: mean, and the share of batches with dL/dg > 0 (descent closes the gate).
   - Decay term: 0. The code audit shows AdamW with wd 0 for all parameters (`ld_h68.py:59`).
   - The logged trajectory slope over updates 12,000–24,000 (from the logs).
2. **Salience boundary margin** at the decision position, per layer:
   - m = (k-th largest far salience) − (max salience over the queried row's verb and target positions);
   - m > 0 means the evidence is outside the top k;
   - reported as the median of m, the share with m ≤ 0, and m / std(far salience).
3. **First-order effect of a descent step on m:** d = ⟨∇θ m̄, −∇θ L⟩, over all parameters and over the salience weights only. Reported as the share of batches with d < 0 (descent narrows the gap).
4. **Near–far gradient relation:**
   - the cosine between ∇L(near batch) and ∇L(far batch), over all parameters and over each layer's q/k/v;
   - 10 batch pairs of equal size, same loss normalisation.

## C3 Interventions on the H94 checkpoints (and H88 for reference)

The attention forward is re-implemented with the frozen equations (`srsm_sf2_attention.py:84-153`; check: `actual` must reproduce the stock output to 1e-5). The weights split into a local part and a far part: w = w_loc + w_far, with w_far = w on the selected far keys.

**Near removal** (near items, role-balanced accuracy and correct-label margin):

| Mode | Definition | Removes |
|---|---|---|
| actual | stock forward | none |
| A | far gate logit −30: far mass leaves the denominator, near renormalised | far mass + far content |
| B | out = w_loc · v: far value contribution set to 0, weights unchanged (near mass stays diluted) | far content only |
| C | out = w_loc · v + w_far · v′, where v′ is the value at the same positions from another item of the batch (cyclic shift) | far content, keeping far mass and value statistics |

The gate set to −4 is not run. It changes both the scale and the normalisation, so it is descriptive only, and H92 already covers that direction.

**Inference oracle** (far items; pair rates and margin):
- **oracle:** for every query position, the verb and the two target positions of all three centre rows (H, P1, P2; 9 positions) are forced into the selected far set wherever they are far for that query. The rest of the k = 16 is filled by salience. The selected keys keep the salience score bias.
- **sham:** the same insertion rule for 3 non-centre filled rows in slots 0–26. They are chosen per item by `random.Random(f"H95-sham-{i}")`.
- **oracle-vperm:** oracle selection, but the 9 oracle positions' far values are taken from the next item's oracle positions.
- Gate conditions: the actual gate (primary) and the forced-open gate, logit 0 (descriptive).

## D. Rules (frozen now, before C)

**Near recovery under A**, per near-inferior H94 seed (s6, s8, s9):
- **recovered** iff:
  - the paired near role-balanced difference A − actual has a lower bound > 0, **and**
  - its point estimate is ≥ 50 % of the H88 − H94 near deficit (from the H94 verdict).
- **Row 1 fires** iff ≥ 2 of these 3 seeds recover.

**Inference oracle established** iff:
- in ≥ 3 of 4 H94 seeds, the paired far pooled-pair difference (oracle − sham, actual gate) has a lower bound > 0.05, **and**
- the margin difference (oracle − sham) is > 0 in the same seeds.

**Selection of the last arm** (proposal to the owner; nothing starts without approval):
1. Row 1 fires → propose the **separate-softmax arm**:
   - near and far are normalised separately, and the far output is added with a gate;
   - gate init 0, seeds 6–9, 24k, control H94;
   - the initial near / far output-norm ratio is matched to H94.
2. Otherwise, if the inference oracle is **not** established → propose the **candidate-oracle training arm**: oracle selection during training, control H94.
3. Otherwise (oracle established) → no training arm. Record "consistent with selection being limiting" and propose closing the series. Making the selector learnable is a separate series.
4. None applies, or the owner does not approve → close the series.

**Additional success condition for either arm.**
- The primary is the paired difference against H94: lower bound > 0.05 in ≥ 3 / 4.
- Near non-inferiority is judged separately.
- Calling the **series** successful also requires that the far pair rate is not below H88 (paired lower bound > −0.05).

C1 and C2 are descriptive and do not enter D.

## Claims

- Not allowed:
  - causal claims about training from inference interventions;
  - "the selector is the bottleneck";
  - pooled pair gains read as two-letter use;
  - any change to H94, H88, the public SF2 claims, S\*, SF3 or SF4.
- TG "letter-2 only" stays provisional until the C1 type split and a layer-0 181→182 path check exist; the path check is not part of this card.
