# H96 post-hoc tabulations after H95, and corrections to the H95 verdict

**Status: POST HOC, descriptive.**
- Requested by the integrated conclusion of the third review round, which the owner forwarded (2026-11-09).
- None of these quantities was in a pre-fixed list. They enter no rule and change no verdict.
- Code `h96_posthoc.py`; results in `RESULTS_H96/H96_POSTHOC.json`; 13 min wall clock (19:49–20:03).
- Existing checkpoints and the H94 analysis items only: no training, no new intervention.

## Corrections to `H95_VERDICT.md` (the verdict text itself is not edited)

1. **Largest near loss.**
   - The verdict says "by up to 0.21". The largest loss is **B in s9: −0.223**, paired 95 % interval [−0.251, −0.197]. A in s9 is −0.206, interval [−0.233, −0.178].
   - Intervals for every seed, from `H95_C3.json`:
     - A − actual: s6 −0.059 [−0.078, −0.041]; s7 −0.123 [−0.145, −0.101]; s8 −0.009 [−0.030, 0.010]; s9 −0.206.
     - B − actual: s6 −0.037; s7 −0.047; s8 −0.011 [−0.029, 0.006]; s9 −0.223.
     - C − actual: s6 −0.005 [−0.015, 0.006]; s7 −0.025; s8 +0.007; s9 −0.055 [−0.077, −0.033].
   - s8, the collapsed seed, shows no effect under any mode.
2. **C has no discriminating power here.** At the decision position, the queried row's two target letters are both selected in only 0–6 % of far items (H94 analysis). C swaps mostly non-evidence far values, so a small C effect is expected whatever the content use. The verdict's reading "much of the far contribution used for near is not item-specific content" is withdrawn.
3. **H88 versus H94 is confounded with gate size.** H88's σ(g) ≈ 0.02 makes A, B and C nearly no-ops by construction. "H88 unchanged, H94 changed" is no evidence of co-adaptation as such.
4. **The forced-open condition barely opens H94.** The final σ is 0.33–0.41 in layer 0 and 0.41–0.58 in layer 1. Forcing σ to 0.5 changes it by at most +0.17, and by −0.08 in s7 layer 1.
5. **Review item ⑥ is vacuous for this task.** The fraction of far predictions that fall on the three centre labels is always 100 %: the model outputs only 3 labels, and they are exactly the three centre-row labels. It cannot separate access failure from matching failure.

## (a) Triple accuracy and within-pair prediction change

Triple accuracy means H, P1 and P2 are all correct in the same context. Under uniform independent guessing it would be 1/27 ≈ 0.037.

| Model | far triple | near triple | far change H–P2 / H–P1 | near change H–P2 / H–P1 |
|---|---|---|---|---|
| SF2 H88 s6–9 | 0.000–0.005 | **0.338–0.400** | 0.05–0.11 / 0.06–0.36 | 0.72–0.77 / 0.70–0.77 |
| SF2 H94 s6–9 | 0.002–0.005 | 0.006–0.332 | 0.11–0.17 / 0.17–0.31 | 0.43–0.73 / 0.50–0.73 |
| TG H86 s6, 8, 9, 10 | 0.000–0.001 | 0.000–0.002 | 0.001–0.008 / 0.64–0.98 | 0.000–0.008 / 0.56–0.98 |
| TG H86 s7 | **0.366** | 0.000 | 0.394 / 0.977 | 0.000 / 0.964 |

**Readings** (descriptive):
- **SF2 H88 near.** It answers all three queries correctly in the same context in 34–40 % of contexts, far above 1/27 and above 1/6. So near two-letter use is not only a pooled artefact of letter switching across contexts.
- **SF2 far, both arms.** Changing the query changes the prediction in only 5–17 % (H–P2) and 6–36 % (H–P1) of contexts, against 43–77 % at near. Far decisions are largely query-insensitive.
- **TG s6, 8, 9, 10 (far and near) and s7 near.** The H–P2 change rate is ≤ 0.008. Behaviourally, the prediction almost never depends on query letter 1.
  - Queries in the pair differ only in letter 1 (checked on all items).
  - Reruns are bit-identical.
  - The 1–2 correct L1 pairs per condition have logit margins of 0.000–0.004, i.e. near-ties.
- **TG s7 far** answers all three queries in 36.6 % of contexts. Two-letter use in the same context is behaviourally established for this seed at far, and absent at near.

## (b) Gate gradient by batch type (24k; batches of 16 = training batch size; main + aux loss)

- **Sign convention.** Finite differences agree with autograd in 16 / 16 layer-models, so dL/dg > 0 means descent closes the gate.

| | far batches | near batches | mixed (50 / 50) |
|---|---|---|---|
| layer 1, H94 | opens 4 / 4 | **closes 4 / 4** (mean +0.04 to +0.09) | opens in s6, s8 (2.6–2.9 SE); ≈ 0 in s7, s9 |
| layer 1, H88 | opens 4 / 4 | **closes 4 / 4** (+0.012 to +0.043) | \|mean\| ≤ 2.9 SE |
| layer 0 | mixed | mixed (H88 s6, s8: strongly closing) | mixed |

- **Reading.** At 24k, near batches push the layer-1 gate closed and far batches push it open. Mixed batches cancel to near zero in H88 and in H94 s7 / s9, and still lean open in H94 s6 / s8.
- **Consistency with Adam.** With constant lr 3e-4 (`ld_h6064.py` OPT BASE), Adam with a consistent gradient sign would move the gate by ≈ 0.3 per 1,000 updates. The observed late slopes are 0.005–0.031 per 1,000, i.e. ≤ 10 % of that. This fits a gradient sign that alternates batch to batch.
- This **reconciles** the H95 C2 far-only result (opening) with the slow drift. It is a local statement at 24k, not a reconstruction of 0–24k: there is no optimizer state and there are no intermediate checkpoints.

## (c) Near–far gradient cosine, decomposed (24k, batches of 50, 10 pairs)

| | all | without output / aux | \|g_n + g_f\| / (\|g_n\| + \|g_f\|) | noise far–far / near–near | salience + gate group, L0 / L1 |
|---|---|---|---|---|---|
| H88 s6 | −0.21 | −0.31 | 0.66 | 0.26 / 0.27 | −0.98 / −0.75 |
| H88 s7 | **−0.93** | −0.94 | **0.41** | 0.99 / 0.90 | −0.63 / −0.89 |
| H88 s8 | −0.44 | −0.47 | 0.65 | 0.49 / 0.68 | −0.99 / −0.98 |
| H88 s9 | −0.25 | −0.36 | 0.63 | 0.20 / 0.39 | −0.42 / −0.95 |
| H94 s6–9 | −0.23 to +0.23 | −0.28 to +0.22 | 0.69–0.76 | 0.25–1.00 / 0.14–0.56 | −0.42 to +0.01 / −0.92 to −0.28 |

- **H88 s7.** Its batch gradients are highly self-similar (0.99 and 0.90), and near and far are almost opposite. The summed gradient is much smaller than its parts (ratio 0.41). This matches the stationary-point reading (g_near ≈ −g_far near convergence); it is not evidence of interference as a cause.
- **The output layer does not drive the negative values.** Excluding it leaves them unchanged or more negative.
- **The salience + gate group is strongly opposed in every model** (layer 1: −0.28 to −0.98). It is the most opposed group in 6 of 8; in H94 s6 and H88 s7 another group is more opposed. This matches (b): near and far pull the far-access parameters in opposite directions at 24k.
- Descriptive only: no claim that this opposition caused the far failure. H94, with its weaker overall opposition, also fails at far.
