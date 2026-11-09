# H97 result (exploratory; registration `GEN4/H97_REGISTRATION.md`, `eceaa6e`)

**Run.** `RESULTS_H97/H97_ANALYSIS.json`, 34 min (22:46–23:20). Existing checkpoints; no training. It enters no rule.

## 1. Verb-permutation diagnostic (300 contexts × 3 queries × 6 permutations)

**Classes.** consistent match / consistent misattribution / unstable. The analytic null for "consistent with a fixed row" is 1/243. Synthetic check: a perfect matcher scores 1 / 0 / 0, a letter-2 rule 0.67 / 0.33 / 0, a constant 0 / 0 / 1.

| Model | far | far with oracle | near | sham invariance far / near |
|---|---|---|---|---|
| SF2 H88 s6–9 | 0 / 0 / **1.00** | 0 / 0 / 1.00 | **0.49–0.51** / ≤ 0.002 / 0.49–0.51 | 0.90–0.97 / 0.97–0.99 |
| SF2 H94 s6–9 | 0 / ≤ 0.001 / **1.00** | 0 / ≤ 0.001 / 1.00 | 0.001–0.47 / ≤ 0.002 / 0.53–1.00 | 0.86–0.91 / 0.91–0.95 |
| TG s6, 8, 9 | 0.24–0.33 / 0–0.14 / 0.62–0.69 | — | 0.31–0.35 / 0–0.15 / 0.54–0.69 | — |
| TG s7 | **0.58** / 0.03 / 0.39 | — | 0.34 / 0.03 / 0.63 | — |
| TG s10 | 0 / 0 / 1.00 | — | 0 / 0 / 1.00 | — |

**Follow-margin** (logit of the permuted correct label minus the best other):
- SF2 far: −0.07 to −0.18 in every model, with or without the oracle;
- SF2 H88 near: +1.5 to +2.6.

**Role confusion** for SF2 far is uniform: about 600 in every cell of 1,800 per role. The far prediction tracks none of the three centre verbs.

**Readings.** The registered prediction was "if content does not reach the decision, SF2 far is mostly unstable, with or without the oracle". It holds in 8 / 8 SF2 models.
- At far, the centre-row verbs do not influence the decision in any consistent way, even when the oracle forces the centre positions into the selected set (where they receive 10–23 % of the attention).
- Misattribution is about 0, so the failure is not "content arrives but is matched to the wrong row". For the current far pathway, it is consistent with **content not reaching the decision in usable form**.
- The oracle result narrows this: selection alone is not the whole problem. Even selected centre keys do not transmit their verbs to the decision at these checkpoints. The value or readout path does not carry far content.
- Caveat: the oracle is an out-of-distribution insertion at inference, so this says nothing about a model trained with the oracle.
- SF2 far predictions are **more** sensitive to permuting three non-centre verbs (3–14 % change) than they are guided by the centre verbs. The far answer leans on distractor-row statistics, not on the evidence rows.
- Positive control: H88 near follows the permuted centre verb consistently in half of all (context, query) cases, with no misattribution.
- **TG (s6, 8, 9).**
  - P1 queries follow the P1 row 96–97 % of the time in s8 and s9, 65 % in s6.
  - H and P2 queries split between the H row and the P2 row about evenly. The letter-2 pattern holds: letter 2 cannot tell H from P2.
  - The split is often not consistent across permutations, so it counts as unstable rather than misattribution. The synthetic letter-2 rule uses a fixed tie-break, which TG does not.
- **TG s7 far:** H queries follow H 68 % and P2 queries follow P2 67 %. This is partial letter-1 use at far only. TG s10 has not learned.

## 2. Selection rate of the queried row's two target letters at the decision position (500 far items)

- Uniform baseline: 0.0087.

| | layer 0 observed / type-matched baseline | layer 1 observed / type-matched baseline |
|---|---|---|
| H94 s6 | 0.044 / 0.015 | 0.002 / 0.010 |
| H94 s7 | 0.062 / 0.006 | 0.002 / 0.011 |
| H94 s8 | 0.000 / 0.014 | 0.000 / 0.000 |
| H94 s9 | 0.000 / 0.011 | 0.002 / 0.009 |
| H88 s6 | 0.002 / 0.005 | 0.000 / 0.002 |
| H88 s7 | 0.000 / 0.002 | 0.008 / 0.013 |
| H88 s8 | 0.000 / 0.001 | 0.000 / 0.002 |
| H88 s9 | 0.004 / 0.005 | **0.162 / 0.021** |

Selection is above the type-matched random baseline in 3 of 16 layer-models: H94 s6 layer 0, H94 s7 layer 0, H88 s9 layer 1. Elsewhere it is at or below that baseline. The query-independent salience does not find the evidence row. Even where it does (H88 s9 layer 1, 16 %), the far triple is 0.005 and the permutation diagnostic is unstable.

## 3. Main vs aux gradient (gate and salience weights, 20 mixed batches of 16)

- The aux loss (predicting the evidence slot) gives the larger gradient on gate and salience in all 8 models: aux / main norm ratio about 1.2–14.
- The main–aux cosine is small, −0.3 to +0.5.
- So the far-access parameters are trained mainly by the aux objective, without strong agreement with the main loss.

## Code facts (item 1, 5, 6 of the registration)

- The decision position is 182 = query letter 2; letter 1 is at 181.
- Centre labels are a uniform permutation, drawn independently of the actors and targets.
- The salience gets gradient only through selected keys, including oracle-inserted ones.
- The no-oracle override equals the stock model (H95 check, maximum difference 0.0).
