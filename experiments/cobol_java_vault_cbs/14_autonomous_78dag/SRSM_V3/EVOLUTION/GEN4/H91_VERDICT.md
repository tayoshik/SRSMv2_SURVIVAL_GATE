# H91 verdict: forward-only diagnostics (exploratory, descriptive)

**Registration.**
- Card `GEN4/H91_FORWARD_DIAG_CARD.md` and code `h91_forward_diag.py`: `fcc7928`, frozen before the run.
- Results: `GEN4/RESULTS_H91/H91_ANALYSIS.json`.
- 75 s, forward pass only. 500 fresh far and 500 fresh near D3 items.
- The initial SF2 models were rebuilt from the seed as in `ld_h68`. Parameter hashes are recorded. Training-time equality of these rebuilt models is assumed from the code; it was not checked against a saved initial state, because none exists.

## A. SF2 far selection at the decision position (layer 1; chance band share 0.180)

| Seed | Band share, init → 24,000 | Target coverage at 24,000 (3 centres / queried) | Card reading |
|---|---|---|---|
| 6 | 0.135 → **0.019** | 0.000 / 0.000 | PARTIAL |
| 7 | 0.173 → 0.249 | 0.006 / 0.006 | PARTIAL |
| 8 | 0.161 → **0.006** | 0.000 / 0.000 | PARTIAL |
| 9 | 0.174 → **0.384** | 0.168 / 0.154 | PARTIAL |

The card rules give `PARTIAL` in all four runs. The rule did not foresee selection moving **away** from the band, so the label hides what happened:
- **s6 and s8:** the selection moved away from the band, far below chance.
- **s7:** near chance.
- **s9:** moved toward the band, with 17 % of centre rows fully selected.

**Selection does change during training (W30 does not freeze it), but not consistently toward the evidence.**

Layer 0 is similar: band share 0.02–0.18 at 24,000, against 0.14–0.26 at init.

## B. SF2 effective far weight at the decision position

The far keys' share of the absolute attention mass, mean over heads:

| Layer | Init | 24,000 |
|---|---|---|
| 1 | 0.021–0.024 | **0.023–0.037** |
| 0 | — | 0.032–0.096 |

**In s9 too**, where selection reaches part of the band, the far weight stays at 2.6 %. Far keys carry almost no weight in any run, whatever they select. This matches the closed far gate (sigmoid 0.013–0.020, H88).

Descriptive, not a measured cause.

## C. TG reading at the decision position (H86, 48,000)

**Letter 1 (position 181).**
- Highest mean weight any head puts on letter 1: s6 0.002, s7 **0.132** (far) / 0.039 (near), s8 0.012, s9 0.002, s10 0.010.
- Readings: `Q1_NOT_READ` in 4 / 5 runs, far and near. `WEAK` in s7 on far items; s7 is the run with partial letter-1 use at 48,000.

**Direct lookup heads.** In every learner one head at the decision position puts most of its weight directly on the centres' **target letters**:
- queried row's targets: 0.38–0.57;
- other centres' targets: 0.24–0.33.

The decision position itself is letter 2 of the query. So TG performs a direct lookup keyed by its own token (letter 2) and hardly attends to letter 1. This is consistent with H86 (letter-2 pattern) and H87 (letter 1 near-collapsed in z): **a query-side encoding gap**, not a retrieval gap.

Attention weight is not causal use.

## Reading for the next step (descriptive)

**SF2.**
- It uses both letters locally (H90).
- Its far path is nearly silent: far weight 2–4 % in all runs.
- Its selection drifts in a seed-dependent way, including away from the band.

The far gate is the factor shared by all four runs. Selection is not shared: s9's partial band selection did not raise the far weight. Remedies under consideration:
- a far-gate change (initial value, or fixed open);
- a fixed-band selection screen.

Both are mechanism changes.

**TG.**
- It retrieves far rows by a direct letter-2-keyed lookup.
- Letter 1 is not read by the decision position.

A remedy is a query-side change, for example making letter 1 available at the decision position. That is a model or task change.

All of these are training experiments with new numbers. **They are owner decisions.**
