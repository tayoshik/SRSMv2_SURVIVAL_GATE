# H88 verdict (run as H88b): S3 `NO_BREAKTHROUGH_AT_24000`

**Registration.**
- Card: `GEN4/H88_SF2_TWO_LETTER_CARD.md` (`dd44629`), code `774bf09`.
- Speed trial `NOT_STARTED` (`5918770`).
- Budget addendum `GEN4/H88B_BUDGET_ADDENDUM.md` (`c9a2f7e`), frozen before any main run: 480-min cap and RSS guard 1,800 MB; design unchanged.
- Results: `GEN4/RESULTS_H88/H88_ANALYSIS.json`.

**Run.**
- Frozen SF2, H60 ON (λ = 1.0), 24,000 updates on MT-SUBJ-v3-DIST-2L D3, seeds 6–9, 2 threads, serial, 1 lane.
- 2026-11-08 23:08 to 2026-11-09 05:59: 411 min in total, inside the 480-min cap.
- All runs exit 0; analysis exit 0.
- Training time per run: 96, 85, 85 and 85 min.
- Max RSS 1,406–1,447 MB. The old 1,400-MB guard would have stopped every run; the 1,800-MB guard did not trigger.

## Primary

**K = 0 of 4 TWO_LETTER. Branch S3, `NO_BREAKTHROUGH_AT_24000`.**

`INVALID_ROUTE` is not triggered: the highest `NONE` is 0.334, below 0.40. There was no `INCOMPLETE`.

| seed | far AUC [95% CI] | max far AUC over checkpoints | max share | class | full | acc_H | acc_P1 | acc_P2 | KEEP_1 | KEEP_2 | NONE | TWO_LETTER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 0.500 [0.475, 0.527] | 0.526 | 0.557 | NOT_LEARNABLE | 0.329 | 0.317 | 0.339 | 0.331 | 0.328 | 0.331 | 0.331 | no |
| 7 | 0.490 [0.462, 0.516] | 0.532 | 0.854 | NOT_LEARNABLE | 0.331 | 0.337 | 0.326 | 0.329 | 0.332 | 0.331 | 0.334 | no |
| 8 | 0.487 [0.461, 0.513] | 0.536 | 0.735 | NOT_LEARNABLE | 0.334 | 0.333 | 0.334 | 0.335 | 0.331 | 0.334 | 0.331 | no |
| 9 | 0.492 [0.466, 0.519] | 0.524 | 0.461 | NOT_LEARNABLE | 0.330 | 0.332 | 0.330 | 0.328 | 0.330 | 0.328 | 0.332 | no |

What the table shows:
- None of the four SF2 runs reaches even LEARNABLE.
- The far AUC stays at chance at every checkpoint.
- Accuracy is about 1/3 for every role and every ablation, so the model makes no use of the far evidence.
- Local processing works: near AUC is 0.91–0.93 in every run.
- Localization is `UNLOCALIZED` in all four runs.

## Control (H85 TG, D3, same data; existing results, not re-run)

| seed | TG class | TG far AUC | TG full | TG acc_H | TG TWO_LETTER | SF2 class |
|---|---|---|---|---|---|---|
| 6 | NOT_LEARNABLE | 0.546 | 0.381 | 0.374 | no | NOT_LEARNABLE |
| 7 | LEARNABLE | 0.880 | 0.651 | 0.497 | no | NOT_LEARNABLE |
| 8 | LEARNABLE | 0.721 | 0.506 | 0.423 | no | NOT_LEARNABLE |
| 9 | LEARNABLE | 0.873 | 0.664 | 0.506 | no | NOT_LEARNABLE |
| 10 (supplementary) | NOT_LEARNABLE | 0.504 | 0.329 | 0.330 | no | not run |

Both arms reach TWO_LETTER in 0 of 4 runs, so the primary endpoint does not separate them.

Secondary observation: on the same seeds and data, TG is LEARNABLE in 3 of 4 runs (one-letter pattern, H85) and SF2 in 0 of 4. With 4 pairs this is descriptive only, not a test.

## Audit

- **Training data:** the training fingerprints for seeds 6–9 equal the H85 TG sidecars. Each has 131,072 unique items, with 0 overlap with dev, test or DIAG.
- **Environment:** Python 3.12.3, torch 2.14.0+cpu, 2 threads.
- **Recorded differences from TG** (card §3):
  - attention module;
  - parameter count: SF2 144,979, TG 128,323;
  - aux-head initial weights.
- **H87 secondary measures:** not run (addendum).

## Post-hoc descriptive observation (not registered; does not change the branch; no attribution)

I read the SF2 far-gate and mix parameters from the four checkpoints. This took a few seconds and needed no data.

| Parameter | Initial value | At 24,000 | sigmoid at 24,000 |
|---|---|---|---|
| `far_gate`, both layers | −4 | −4.32 to −3.87 | 0.013–0.020 |
| `mix`, layer 1 | −3 | −3.04 to −2.90 | — |
| `mix`, layer 0 | −3 | −2.89 to −1.85 | — |

The global far gate barely moved from its initial value. This is consistent with the absent far signal, but it does not show a cause: the state channel and top-k selection were not measured. Under card §4, no attribution to shifted-L1, top-k or the state channel is made.

## Claims

**Allowed:**
- Frozen SF2 with H60 ON does not reach TWO_LETTER on 2L D3 at 24,000 (0 / 4).
- In these runs it also shows no far learning.

**Not allowed (card §4):**
- "SF2 cannot". K = 0 means "not at 24,000".
- Any generalization to D5, to 48,000, or to real data.
- Any statement that TG beats SF2 in general.
- Any S\*, public SF2, SF3 or SF4 change.

## Disclosures

1. The owner approved this design as "H52 entry". H52 in the backlog is STATE-READOUT, so it was registered as H88; H52 itself was not run.
2. The pre-registration speed estimate (72 min per run) was low, so the H88 trial gave `NOT_STARTED`. The main runs ran under the H88b addendum (owner delegation 2026-11-08). No trial-model accuracy was read before the addendum was frozen.
3. Peak RSS (up to 1,447 MB) exceeded the original 1,400-MB guard in every run. It stayed under the 1,800-MB guard and inside `ulimit -v` 6 GB.
4. The gate read-out above was done after the result was known. It is labelled post hoc.

## Next

Under S3 the card's next step is "48,000 updates first".

For SF2 that is 4 × about 172 min of training plus about 62 min of analysis, about 12.5 h in total. That is beyond the delegated compute of about 8 h, so it goes to the owner.

A QSAL comparison is a new arm and is owner-reserved. Nothing further is started.
