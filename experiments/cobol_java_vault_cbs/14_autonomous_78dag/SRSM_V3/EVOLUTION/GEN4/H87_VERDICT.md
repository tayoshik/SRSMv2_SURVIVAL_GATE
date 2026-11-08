# H87 IPER diagnostic of the one-letter collision on MT-SUBJ-v3-DIST-2L: frozen verdict

**Date:** 2026-11-08.

**Provenance:**
- card `4a28404`; code and driver `512834d` (check on non-primary H85 D3 s6 before any primary run);
- inference only on the H85 (24,000) and H86 (48,000) checkpoints; no training, no model, generator, S\* or SF2 change;
- results `GEN4/RESULTS_H87/H87_ANALYSIS.json`; 20 / 20 checkpoints measured; run 19:56–20:33 (37 min, 1 lane).

## Verdict

**Branch: C1, `STATE_COLLISION_SIGNAL`.** k_col = 6 of 6 primary runs (H85 D3 s7, s8, s9; D5 s7, s8, s9).

Under the card's claim limits, this means: **query letter 1 is not linearly decodable from the last-position state z** in every primary learner. It does **not** mean letter 1 is information-theoretically absent. n_exact = 0 in every run, so z_H and z_P2 are never equal within float32 resolution.

## Runs

Held-out probe accuracy on far DIAG items (chance 1/16 = 0.0625); fit accuracy on the 20,000 probe-fit items in brackets. ρ = w1 / w2. Gram determinant and cosines on centred, unit-normalized z under the H, P1, P2 queries (medians).

| Run | class (far) | acc_q1 [fit] | acc_q2 | ρ | det Gram median | cos(H, P2) | cos(H, P1) | n_exact | H87 class |
|---|---|---|---|---|---|---|---|---|---|
| H85 D3 s7 | L | 0.072 [0.096] | 1.000 | 6.2e-5 | 9.7e-6 | 0.999992 | −0.435 | 0 | STATE_COLLISION |
| H85 D3 s8 | L | 0.071 [0.096] | 1.000 | 1.9e-5 | 1.9e-5 | 0.999989 | −0.097 | 0 | STATE_COLLISION |
| H85 D3 s9 | L | 0.072 [0.092] | 1.000 | 6.9e-6 | 4.2e-6 | 0.999998 | −0.076 | 0 | STATE_COLLISION |
| H85 D5 s7 | L | 0.067 [0.089] | 1.000 | 4.7e-6 | 1.7e-6 | 0.999999 | −0.072 | 0 | STATE_COLLISION |
| H85 D5 s8 | L | 0.070 [0.097] | 1.000 | 3.2e-4 | 1.8e-5 | 0.999988 | −0.362 | 0 | STATE_COLLISION |
| H85 D5 s9 | L | 0.069 [0.094] | 1.000 | 2.1e-5 | 1.0e-5 | 0.999994 | −0.125 | 0 | STATE_COLLISION |

**Not primary (descriptive):**
- **H85 non-learners** (D3 s6, s10; D5 s6, s10): all STATE_COLLISION. acc_q1 0.066–0.076, ρ ≤ 1.4e-4.
- **H86 at 48,000** (10 runs): all STATE_COLLISION. acc_q1 0.063–0.086, acc_q2 1.000, cos(H, P2) ≥ 0.99996, n_exact 0.
- **Two exceptions on influence:** H86 D3 s7 and D5 s8, the two runs with partial letter-1 use in H86, have ρ = 0.138 and 0.201 (w1 = 23 and 32, against at most 0.05 elsewhere). In these runs, replacing letter 1 with a **free letter** (one not in any centre id) moves z substantially. Yet letter 1's identity is still not linearly decodable (acc_q1 0.086, 0.077), and switching the query from H to P2 (letter 1 changes between two **centre** letters) leaves z almost unchanged (cos 0.99996, 0.99999).

## Reading (description; the branch is the frozen rule)

1. **The one-letter limit sits in the state, as a near collision.** In every learner at 24,000, z carries letter 2 perfectly (acc_q2 = 1.000) and letter 1 at chance. Swapping letter 1 changes z by about 1e-5 of the change from swapping letter 2. The H and P2 queries, which differ only in letter 1, give z vectors with cosine 0.99999 after centring. In IPER terms, H and P2 lie on almost one fibre of the map query → z. A readout of z can only separate them through a difference about 1e-5 the size of the letter-2 signal.
2. **The collision is approximate, not exact (R layer).** n_exact = 0 everywhere, and the Gram determinant median is small but positive (1e-7 to 5e-5). There is no known gap between "collided" and "separated", so the frozen thresholds are tolerances, not certificates. Several runs have a negative Gram-determinant q10 (down to −1e-8), which is float rounding of a true value ≥ 0 (H85 D3 s6, D5 s6; H86 D3 s6, D5 s6, s7).
3. **In the two runs that begin to use letter 1, the new influence is not letter identity.** Point "Two exceptions" above: z reacts to a non-centre letter 1 but hardly to which centre letter it is. This is described, not explained. It is also not reconciled with their acc_H of 0.68–0.69 given cos(H, P2) ≈ 0.99996 (a readout could amplify a small difference). No mechanism claim.

## What this shows and does not show

**Shows, in this design:** in T_GLOBAL trained with H60 ON on MT-SUBJ-v3-DIST-2L, the last-position state z of every learner (and non-learner) at 24,000 and 48,000 carries the second query letter linearly and perfectly, and the first query letter not linearly, with near-identical states for queries that differ only in letter 1. The one-letter behaviour of H85 and H86 matches a near collision in z, not only a readout that ignores available information.

**Does not show:**
- That letter 1 is absent from z (non-linear decodability is not tested), or absent from earlier layers or positions (only the last-position state is measured).
- Why the collision forms (no mechanism claim); anything about S\*, SF2, distance, H52 or SRx.
- That an IPER-designed engine would avoid it (CAND-IPER-1..3 are not tested).

## Disclosures

1. **Compute.** 37 min in 1 lane (card estimate 40 min; my earlier report estimate of about 1.5 h was too high). No OOM.
2. **The check run** (H85 D3 s6, non-primary) was done before the primary run and gave the same class, ρ (3.7e-5) and det Gram median (1.5e-7). In my interim report to the owner I quoted acc_q1 0.086 for it. The full run gives held-out acc_q1 0.069 and fit accuracy 0.086 for that checkpoint. The quoted 0.086 matches the fit accuracy, and the check printout is no longer available to confirm which was printed. The class is unchanged either way.
3. **The probe is on letter identity** (16 classes). A feature like "letter 1 matches a centre" would not show up in acc_q1. That is relevant to the Exceptions above.

## Next

Report (card §4). The next step is chosen on the recommendation under the standing permission, unless it is owner-reserved.
