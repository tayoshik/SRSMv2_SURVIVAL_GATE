# s32 diagnosis result (card `S32_DIAG_CARD.md`, frozen `2eee3d3` before the sealed logs were opened; exploratory)

**Records:**
- code `s32_diag.py`;
- `RESULTS_S32DIAG/S32_DIAG.json`;
- log `RESULTS_S32DIAG_run.log`.

The sealed loss logs of the confirmation runs were opened by this script for the first time. No verdict changes (RL-051, RL-053).

## D1. Sealed loss logs

| Run | First main ≤ 0.10 | Main at 24k | Main at 48k | Slope 40k–48k (/1k) | w_prev_norm at 48k (l0, l1) |
|---|---|---|---|---|---|
| shiftqkv s30 | 25k | 0.306 | 0.000 | ≈ 0 | 2.84, 3.73 |
| shiftqkv s31 | 11k | 0.000 | 0.000 | ≈ 0 | 4.05, 2.10 |
| **shiftqkv s32** | **47k** | **1.092** | **0.048** | **−0.078** | 4.08, 2.67 |
| shiftqkv s33 | 17k | 0.000 | 0.000 | ≈ 0 | 4.79, 3.73 |
| tg s30 | — | 1.109 | 1.036 | +0.005 | — |
| tg s31 | — | 0.439 | 0.502 | +0.008 | — |

s32's main loss every 4k:

| Step | 4k | 8k | 12k | 16k | 20k | 24k | 28k | 32k | 36k | 40k | 44k | 48k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Main loss | 1.090 | 1.116 | 1.055 | 1.132 | 1.047 | 1.092 | 0.861 | 0.728 | 0.555 | 0.607 | 0.220 | 0.048 |

**By the card's wording rule, s32 is "still improving at 48k".**
- s32 sat on a plateau (≈ 1.1) up to 24k, began to descend after 24k, and was still falling steeply at the end.
- The passing seeds reached ≤ 0.10 at 11k–25k.

**Disclosure.** The rule's reference, the median absolute slope of the passing seeds, is ≈ 3e-9, because those seeds are at zero loss. The rule therefore reduces to "negative slope". s32's slope (−0.078 / 1k) is large in any case.

**Reading (exploratory).** s32 fits a late onset that was cut off by the 48k budget. The final training-batch loss (0.048) is low, while the evaluation far min_q C_m is 0.46. Training batches mix near and far items, and evaluation counts all 6 permutations and 3 queries. A budget explanation is plausible but **not tested**: that needs a training card, either longer training or a perturbed repeat.

## D2. What separates the 2 groups of far contexts

**Groups (s32):**
- band definition: group I 245 / 960, with 40 excluded;
- `ident_H_P2`: 176 / 1,000.

**Factors associated under both definitions (Bonferroni α / 20 and V ≥ 0.10):**

| Factor | Band definition, V | ident definition, V |
|---|---|---|
| F1 distance of the H row | 0.36 | 0.24 |
| F2 distance of the P2 row | 0.32 | 0.30 |
| F4 slot gap H–P2 | 0.24 | 0.24 |

**No association detected:**
- F3 order;
- F5 / F6 distractors sharing a letter;
- F7 in-band row sharing a letter;
- F8 verb;
- F9 letter identity (V 0.12, p 0.52);
- F10 letter 1 as an actor in the band.

**Shape.** The bins map to slots: distance = 182 − 6 × slot, with D3 far slots 10–14 at distances 122 / 116 / 110 / 104 / 98.

| Distance bin (slots) | Share of group I for the H row |
|---|---|
| 96–103 (slot 14) | 0.46 |
| 104–111 (slots 12–13) | 0.20 |
| 112–119 (slot 11) | 0.40 |
| 120–127 (slot 10) | 0.02 |

The P2 row shows the same pattern, and gap 3 (pairs 10–13 and 11–14) is the highest (0.44).

**Reading (exploratory).** The indifferent contexts concentrate on **specific slots** (11 and 14, little at 10). They do not depend on letters or distractors. s32's far letter-1 use is therefore **position-specific**: present for some band slots and missing for others. This is consistent with an incomplete late-learning state (D1). It is not a mechanism claim.

**Not done.** A per-slot table: the card fixed 8-wide distance bins, so slots 12 and 13 share a bin.

**s33 (reference).** Group I has 5 / 998 contexts and ident 1 / 1,000. No factor is associated.

## D3. Zeroing the shift at inference (confirmation items)

| Model | Condition | Far min_q | Far disc H/P1 / H/P2 | Far ident | Near min_q | Wording |
|---|---|---|---|---|---|---|
| s32 | none | 0.460 | 0.885 / 0.788 | 0.176 | 0.926 | — |
| s32 | zero l0 | −0.045 | 0.506 / 0.504 | 0.706 | −0.141 | **required** |
| s32 | zero l1 | 0.194 | 0.865 / 0.622 | 0.417 | 0.657 | not required at this level (drop 0.27 < 0.30) |
| s32 | zero both | −0.077 | 0.495 / 0.500 | 0.957 | −0.105 | **required** |
| s33 | none | 0.977 | 0.994 / 0.998 | 0.001 | 0.990 | — |
| s33 | zero l0 | −0.184 | 0.503 / 0.508 | 0.481 | −0.114 | **required** |
| s33 | zero l1 | −0.017 | 0.864 / **0.503** | 0.728 | −0.007 | **required** |
| s33 | zero both | −0.026 | 0.501 / 0.501 | 0.929 | −0.153 | **required** |

**Reading (exploratory):**
- **In both models, the layer-0 shift is needed for any matching.** Zeroing it collapses both disc values to 0.5, far and near.
- **In s33, removing the layer-1 shift removes letter 1 specifically.** disc H/P2 goes to 0.503 while disc H/P1 stays at 0.864, which is the TG pattern.
- **s32 depends on the layer-1 shift less.** Its far result drops 0.27 and its near result drops 0.27. So the passing seed and the late seed use the components differently.

Together with D1 and D2, s32 looks like a model whose letter-1 route through the layer-1 shift was not yet fully formed at 48k. This is descriptive only.

## Status

- Exploratory only. No change to RL-051 or RL-053.
- Training follow-ups are owner decisions: longer training for s32, perturbed repeats, crossing data / order / init.
