# H90 verdict: `SF2_NEAR_BOTH_LETTERS` (4 / 4); exploratory

**Registration.**
- Card `GEN4/H90_NEAR_PAIR_CARD.md` and code `h90_near_pair.py`: `3d5f356`, frozen before the run.
- Results: `GEN4/RESULTS_H90/H90_ANALYSIS.json`.
- Forward pass only on existing checkpoints: 253 s, about 1.4 GB, one lane, 2 threads. No training.
- The thresholds were set after the addendum-1 observation, so this is exploratory confirmation.

## Primary (1,000 fresh near D3 contexts; three valid queries per context)

- **L1 pair:** correct on both H (`ab`) and P2 (`cb`), which differ only in letter 1.
- **L2 pair:** correct on both H (`ab`) and P1 (`ad`), which differ only in letter 2.
- A model that ignores the differing letter scores about 0 on that pair. A random guesser scores 1/9.

| Run | L1 pair [boot LB] | L2 pair [boot LB] | acc H / P1 / P2 | H+P2 | H+P1 | all 3 | success |
|---|---|---|---|---|---|---|---|
| SF2 H88 s6 | 0.520 [0.489] | 0.523 [0.492] | 0.729 / 0.739 / 0.749 | 1.48 | 1.47 | 0.361 | yes |
| SF2 H88 s7 | 0.509 [0.480] | 0.501 [0.470] | 0.716 / 0.723 / 0.732 | 1.45 | 1.44 | 0.340 | yes |
| SF2 H88 s8 | 0.498 [0.468] | 0.512 [0.481] | 0.705 / 0.746 / 0.741 | 1.45 | 1.45 | 0.351 | yes |
| SF2 H88 s9 | 0.516 [0.486] | 0.521 [0.490] | 0.710 / 0.737 / 0.742 | 1.45 | 1.45 | 0.381 | yes |
| TG H86 s6 (ref) | 0.001 | 0.367 | 0.465 / 0.769 / 0.496 | 0.96 | 1.23 | 0.001 | — |
| TG H86 s7 (ref) | 0.007 | 0.488 | 0.505 / 0.967 / 0.493 | 1.00 | 1.47 | 0.007 | — |
| TG H86 s8 (ref) | 0.002 | 0.470 | 0.484 / 0.974 / 0.507 | 0.99 | 1.46 | 0.002 | — |
| TG H86 s9 (ref) | 0.000 | 0.448 | 0.467 / 0.948 / 0.524 | 0.99 | 1.42 | 0.000 | — |
| TG H86 s10 (ref) | 0.001 | 0.085 | 0.319 / 0.342 / 0.343 | 0.66 | 0.66 | 0.000 | — |

**Label: `SF2_NEAR_BOTH_LETTERS`, 4 of 4 runs.** `TG_L1_NOT_NULL` is not raised: the highest TG L1-pair rate is 0.007.

The TG reference matches the null prediction exactly:
- the L1-pair rate is about 0;
- H + P2 ≈ 1.00, the one-letter (letter-2) bound;
- the L2 pair is free.

This supports the pair test as a valid detector of letter use.

## Secondary (descriptive)

- **Split by the farthest centre's distance** (near band, distance 8–32):

  | Farthest centre | L1 pair | L2 pair | n |
  |---|---|---|---|
  | ≤ 26 | 0.61–0.66 | 0.61–0.66 | 404 |
  | 32 (slot 25) | 0.39–0.43 | 0.42–0.45 | 596 |

  Both groups are well above 0 and 1/9. The drop at 32 is consistent with a local receptive-field limit near 31 positions (2 layers × window 16). It is not measured as a mechanism.
- **The original 1,001 near dev items reproduce addendum 1:** SF2 L1 / L2 pairs 0.50–0.54, roles 0.70–0.74. TG L1 pair ≤ 0.003.

## Claims

**Allowed.**
- The saved frozen-SF2 checkpoints (H88, D3, 24,000) depend on **both** query letters for near-band items, on valid inputs.
- The answer row is located by content, because the role slots are random per item (generator audit, card §1).
- TG (H86, 48,000) shows no letter-1 dependence on the same contexts.

**Not allowed.**
- An ordered or non-additive binding: additive letter matching suffices on this generator.
- TWO_LETTER: acc_H is 0.71–0.73, below 0.80, and these are near items, not the frozen far endpoint.
- Any far-path ability.
- A mechanism (local attention, state channel or residual).
- That TG cannot.
- Any change to H88 S3, to the H89 record, or to SF2 public claims.

## Consequence for planning

The 2L task now has a **partial positive control inside the task itself**. The near band shows two-letter dependence by frozen SF2. TG, the arm that retrieves far evidence, does not bind letter 1 at any distance.

The open problem is therefore split:
- **TG:** letter-1 use; query- or key-side encoding (H87).
- **SF2:** the far path. Selection learning (W30) and the closed far gate are the candidates; the capacity argument of W17 does not apply on D3 (H89 addendum 1).

Every training follow-up is a new numbered experiment and needs the owner's approval. Candidates named in the forwarded review:
- a symmetric fixed-band ("oracle") selection screen for SF2;
- a far-gate change;
- a TG query-side single-factor change.

The forward-only selection-recall read of the H88 checkpoints (top-k indices at the decision position) is the next cheap step. It also needs no training.
