# A2 feasibility audit: result

**Records:**
- registration and code `8b5921b` (rules fixed before the run);
- results `RESULTS_A2/A2_AUDIT.json` and `RESULTS_A2/a2.log`;
- 2,822 s (47 min), forward passes plus one backward pass without an update.

**Code check.** It ran on small samples with all values suppressed, so nothing was seen before the registered run. No deviations.

**Outcome:**

| Item | Verdict |
|---|---|
| 1 | `PARTIAL` |
| 2 | `PASS` |
| 3 | `BYPASS_ESSENTIAL` |
| Check C | `COPY` |

Under the registered rule an A2 application needs items 1 and 2 both `PASS`. **No A2 application is recommended.** The next step goes to the owner.

## Item 1: query letters at the decision position 182 (linear probe; held-out, 2,000 contexts; chance 0.0625)

| Model | Letter 1, block-1 input @182 | Letter 2, block-1 input @182 | Letter 1, final z @182 | Letter 1, block-1 input @181 |
|---|---|---|---|---|
| H88 s6 | 0.990 | 1.000 | 0.622 | 1.000 |
| H88 s7 | **0.641** | 1.000 | 0.375 | 1.000 |
| H88 s8 | 0.942 | 1.000 | 0.623 | 1.000 |
| H88 s9 | 0.904 | 1.000 | 0.389 | 1.000 |
| S1 Oq s10 | **0.575** | 1.000 | 0.495 | 1.000 |
| S1 Oq s11 | **0.697** | 1.000 | 0.765 | 1.000 |
| S1 sham s10 | **0.660** | 1.000 | 0.477 | 1.000 |
| S1 sham s11 | **0.407** | 1.000 | 0.427 | 1.000 |

- Letter 1 reaches the 0.90 bar at 182 in 3 of 8 models (H88 s6, s8, s9). It is below the bar in H88 s7 and in all 4 S1 models. → **`PARTIAL`**.
- Letter 2 is 1.000 everywhere.
- At 181 itself, letter 1 is fully present (1.000). It is partly lost when moved to 182.

## Item 2: gradient route through hard top-k

**2a.** Autograd of the main loss on the per-key salience, with the selection fixed, on 16 contexts:
- every key selected at 182 has a non-zero gradient (share 1.0);
- every key selected by no query position has a gradient of exactly 0 (about 2,060–2,110 keys per model and layer).

This holds in init s10 and H88 s6, in both layers, as expected. It confirms W30: signal reaches a key only while it is selected.

**2b.** Reach rate: the share of 1,000 far contexts in which at least one of the queried row's 3 positions is in the far top-k at 182.

| Model | Layer 0 | Layer 1 |
|---|---|---|
| init s10 | 0.227 | **0.337** |
| init s11 | 0.317 | **0.297** |
| H88 s6 / s7 / s8 / s9 | 0.127 / 0.041 / 0.014 / 0.346 | 0.012 / 0.503 / 0.000 / 0.759 |
| S1 Oq s10 / s11 (natural) | 1.000 / 1.000 | 1.000 / 1.000 |
| S1 sham s10 / s11 (natural) | 1.000 / 0.973 | 0.784 / 0.685 |

- The random reference is 0.262. Init layer 1 is ≥ 0.20 in both seeds. → **`PASS`**.
- Descriptive: S1 training moved the salience so that the band is selected without forcing (Oq 1.0; sham 0.69–1.0). Stock H88 training drove it toward 0 in s6 and s8.

## Item 3: gate and mass without bypass (S1 Oq-m)

| Seed | σ(gate) L0 / L1 at 24k | Forced mass with bypass L0 / L1 | Without bypass L0 / L1 | Far C_m forced without bypass [95 %] |
|---|---|---|---|---|
| 10 | 0.010 / 0.009 | 0.50 / 0.62 | 0.011 / 0.011 | −0.002 [−0.004, −0.001] |
| 11 | 0.012 / 0.009 | 0.43 / 0.70 | 0.009 / 0.014 | −0.001 [−0.003, 0.000] |

- The gate stayed closed during S1 training (init σ(−4) = 0.018). It fell slightly.
- Without the bypass, the forced row gets about 1 % of the mass and the Oq-m reader is at chance (follow 0.333). → **`BYPASS_ESSENTIAL`**.
- The S1 positive result depends entirely on the bypass.

## Check C: copy vs match (500 far contexts, 3 queries × 6 verb permutations)

| Model | E0 follow_q | E1 follow_alt (only a non-queried centre row forced) | E2 follow_q / follow_alt (both forced) |
|---|---|---|---|
| Oq s10 | 1.000 | **0.998** | 0.504 / 0.496 |
| Oq s11 | 1.000 | **1.000** | 0.495 / 0.505 |
| sham s10 | 0.320 | 0.322 | 0.334 / 0.334 |
| sham s11 | 0.265 | 0.258 | 0.312 / 0.308 |

- The Oq-m reader follows whichever centre row is forced, whatever the query.
- With both the queried row and another centre row forced, it splits about 50 / 50, so it does not use the query to choose between them. → **`COPY`**.
- The sham readers do not follow forced content (about 1/3 in all conditions).

## Reading

1. **The S1 positive result is a copy of the supplied row through the bypass.** It contains no query matching (C = COPY, E2 at 0.50). It also does not survive without the bypass (item 3).
2. **For A2, the selector would have to do all the matching.** It would have to:
   - pick the queried row among three centre rows that share letters (letter 1 or letter 2, by the generator's design);
   - deliver that row with enough mass. The gate stays closed under the current recipe, so the mass needs a bypass-like route or a gate change.
3. **Item 1 is the blocking item.** A selector reading the decision position 182 after layer 0 sees letter 1 reliably in only 3 / 8 models. Letter 1 is fully present at 181.
   - A selector that reads 181 and 182 together would avoid this.
   - That is a design change for an A2 card, an owner decision. It is not a rescue of item 1, which stays `PARTIAL`.
4. **The gradient route exists, but it is sparse.**
   - At init the correct row is in the top-k in about 0.30 of contexts. This is about the random rate.
   - Stock training can push it to 0 (H88 s6, s8). So a query-conditioned selector would start from chance and get signal only on the rows it happens to select.

## Records unchanged

S1_VERDICT (O1) stands. This audit narrows what O1 means; it does not change the branch.
