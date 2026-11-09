# H94 verdict: SF2 with far_gate initialised at 0 on D3 (training screen)

**Registration.**
- Card `GEN4/H94_GATE_INIT_CARD.md` with `ld_h94.py`, `h94_analysis.py`, `run_h94.sh`: `e631202`, frozen before any H94 training.
- Results: `GEN4/RESULTS_H94/H94_ANALYSIS.json`, `run.log`, per-seed logs. Checkpoints (`.pt`) are kept locally, not committed.

## Label

**`IMPROVEMENT_NOT_DETECTED`** (0 of 4 seeds have a far-pair lower bound > δ = 0.05).

## Run record and deviations

- Smoke test (gate −4, 500 updates, s6) reproduced H88 s6 step 500 in every logged metric (`SMOKE_MATCH`).
- Seeds 6–9 all trained to 24,000 updates, exit 0, no safety stop. Training ended 18:02, inside the 420-min cap.
- **Deviation 1 (analysis).** The WSL VM restarted at about 18:07, during the analysis, after seed 6 had been analysed. The restart was not operator-initiated (WSL uptime 0 min at 18:08). The interrupted log is kept as `RESULTS_H94/analysis_interrupted_1.log`. The analysis (forward only, deterministic, fixed item RNG and bootstrap seeds) was re-run once, 18:08–18:22. Its seed-6 values equal the interrupted run's. This ends about 6 min past the cap, which included the analysis; recorded in `run.log`.
- **Deviation 2 (interim viewing).** Before the analysis, I had read the training logs of seeds 6–8 (gate, far AUC, near accuracy) and shared them with the owner and two external AI reviews. No criterion, item set or code was changed after that. The frozen analysis was run unchanged.

## Primary: far pair rate, H94 − H88 on the same 1,000 fresh far items

| Seed | H94 | H88 | Diff | 95 % CI | Success (LB > 0.05) | Inside ±0.05 |
|---|---|---|---|---|---|---|
| 6 | 0.028 | 0.019 | +0.009 | [0.001, 0.018] | no | yes |
| 7 | 0.040 | 0.009 | +0.030 | [0.021, 0.040] | no | yes |
| 8 | 0.035 | 0.018 | +0.017 | [0.007, 0.026] | no | yes |
| 9 | 0.035 | 0.041 | −0.006 | [−0.018, 0.006] | no | yes |

- All 4 intervals lie inside ± δ. Under the card's equivalence clause, the change of initial gate had **no effect of relevant size (≥ 0.05)** on the far pair rate in each seed, at D3, 24,000 updates.
- In s6–s8 the interval excludes 0 on the positive side. The differences are 0.009–0.030, below δ. This is recorded, not promoted.
- Both arms' pair rates (0.009–0.041) are below the random-guess rate 1/9.

## Secondary (descriptive)

**Far role-balanced accuracy.** H94 0.331–0.339 vs H88 0.328–0.332; all paired intervals contain 0. Chance is 1/3.

**Near role-balanced accuracy.** Non-inferiority margin 0.05 (LB > −0.05):

| Seed | H94 | H88 | Diff | 95 % CI | Non-inferior |
|---|---|---|---|---|---|
| 6 | 0.549 | 0.732 | −0.183 | [−0.205, −0.161] | no |
| 7 | 0.718 | 0.724 | −0.006 | [−0.023, 0.011] | yes |
| 8 | 0.383 | 0.731 | −0.349 | [−0.374, −0.322] | no |
| 9 | 0.623 | 0.746 | −0.123 | [−0.147, −0.099] | no |

- Near non-inferiority holds in 1 / 4. Per the card this is a local–far trade-off record; it does not void the far observations.
- The far and near judgements are reported separately. The card does not combine them.
- s8 near accuracy is near chance, with a one-class bias in the training log (max prediction share 0.85–0.96 in the second half). Not a safety stop; included in all counts.

**Far-zero margin** (mean correct-label margin on far items; "far zero" = far gate logit −30, which also renormalises near mass):

| Seed | H94 | H94 far zero | Gap | H88 | H88 far zero | Gap |
|---|---|---|---|---|---|---|
| 6 | −0.091 | −0.186 | 0.095 | −0.145 | −0.219 | 0.074 |
| 7 | −0.151 | −0.241 | 0.090 | −0.179 | −0.181 | 0.002 |
| 8 | −0.065 | −0.074 | 0.009 | −0.171 | −0.237 | 0.066 |
| 9 | −0.102 | −0.334 | 0.232 | −0.102 | −0.103 | 0.001 |

- The far path's immediate contribution to the margin is larger in H94 than H88 in s7 and s9, similar in s6, smaller in s8. All margins stay negative, and accuracy does not change.
- Because this zeroing also renormalises near mass, the gap mixes far content with the loss of the near-mass dilution the model was trained under. It is not a pure far-content effect.

**Gate trajectory** (logits; weight decay 0 for all parameters, `ld_h68.py:59`, so 0 is not a decay fixed point):
- All 4 seeds start at 0. Layer 0 drifts monotonically downward in all 4 and is still falling at 24,000: s6 −0.73, s7 −0.67, s8 −0.59, s9 −0.37.
- Layer 1: s6 −0.39, s8 −0.38, s9 −0.06, all falling or flat; s7 rises to +0.32.
- Final sigmoid 0.33–0.58. This is far above H88 (0.013–0.020); the gate did not return to H88's level within 24,000 updates.

**Selection and far weight** (decision position, first 500 far items; init = seed-rebuilt initial model):

| Seed | Layer | Band share init → 24k | Far weight share init → 24k | Target coverage 24k |
|---|---|---|---|---|
| 6 | 0 / 1 | 0.255 → 0.175 / 0.128 → 0.070 | 0.025 → 0.265 / 0.024 → 0.235 | 0.029 / 0.001 |
| 7 | 0 / 1 | 0.213 → 0.110 / 0.176 → 0.229 | 0.021 → 0.348 / 0.024 → 0.592 | 0.061 / 0.003 |
| 8 | 0 / 1 | 0.185 → 0.147 / 0.162 → 0.172 | 0.023 → 0.356 / 0.021 → 0.225 | 0.000 / 0.000 |
| 9 | 0 / 1 | 0.144 → 0.075 / 0.180 → 0.116 | 0.022 → 0.484 / 0.022 → 0.413 | 0.000 / 0.001 |

- Far keys now carry 22–59 % of the decision-position weight, against 2–4 % in H88.
- Band share fell against init in 6 of 8 layer-seeds. It rose in s7 layer 1 (+0.053) and s8 layer 1 (+0.010).
- The card asks for rise / no change / fall labels but defines no tolerance for "no change". I give the direction and the size, and I set no tolerance after the fact.
- The selected keys almost never include the queried row's target (coverage ≤ 0.06).

**Far AUC and class** (frozen H85 style, training log): final far AUC 0.495–0.503; class NOT_LEARNABLE in 4 / 4, as in H88.

## Pre-registered interpretation (card §4; each reads "consistent with")

The observed trajectory matches three rows of the table:
1. **The far contribution grows but the primary does not** (s7, s9; partly s6). Far information enters the output but is not used for two-letter matching.
2. **Band share falls against init** (6 / 8). To be read with the absolute-position audit: h_j carries absolute position.
3. **Near is inferior** (3 / 4). Initial interference or a trade-off, recorded; the far observations are reported separately.

The gate drifted slowly toward closing, but it did not close within 24,000 updates. So neither "the gate closes again before the far contribution grows" nor a clean "the gate stays open" row fits exactly. The far weight is large, but selection moved away from the evidence band rather than toward it.

## Claims

**Allowed.** At D3, seeds 6–9 and 24,000 updates, starting SF2's far gate at 0 instead of −4 did not raise the far pair rate by 0.05 or more over H88; in every seed the change lies within ±0.05. It moved far weight at the decision position from 2–4 % to 22–59 %. Near accuracy was lower than H88 in 3 of 4 seeds.

**Not claimed:**
- "the closed gate was / was not the cause";
- "an open gate cannot learn far retrieval";
- that the near loss was caused by the far mass (no intervention yet);
- that the selector, hard top-k or shared q/k/v is the cause;
- TWO_LETTER, generalisation to D5 or to other budgets, or any change to the public SF2 claims, S\*, SF3 or SF4.

Four training seeds make this a screen.

## Code audit done while waiting (read-only)

- **Far gate.** `pos_j = max(score_j − min_allowed, 0)`; far `pos_j` × σ(g); then division by the row sum (`srsm_sf2_attention.py:95-111`). So `p_far,j = σ(g)·pos_j / (Σ_near pos + σ(g)·Σ_far pos)`. The signed channel is scaled by the same σ(g), then the peak cap applies.
- **Top-k.** The selection indices are not differentiable. Selected far keys get the salience added as a score bias (`:84-92`), so the direct gradient reaches only selected positions. Salience is a shared linear map ⟨a, h_j⟩ × laminar_j, so unselected scores move only indirectly, through `a` and `h`.

## Next (owner decisions; none started)

- the series' total budget and stop rule;
- a far-removal intervention on the H94 checkpoints (the renormalised and the value-only variant) to separate near-mass dilution from far-content interference;
- the H93 gradient diagnostic;
- an oracle / fixed-band selection arm;
- a normalisation change (separate near and far softmax);
- letter-type split of the pair rate.
