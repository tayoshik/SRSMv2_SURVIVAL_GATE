# SF2 C1 diagnosis card (descriptive only; frozen together with `SF2_C1_CARD.md`)

**Nothing in this card can change the C1 label.** The diagnostics run in `sf2c1_eval.py` after the primary label is fixed and written into the same result. They are computed for both seeds whether C1 passes or fails.

## 1. C1 runs: what is reported (items: the existing diagnosis items RNG `MTv3d2l-SF2P-diag`)

| Item | Definition | Purpose |
|---|---|---|
| Selection at 182 | `sf2_diag.selection`, unchanged. Per layer, over 300 far (and 300 near) contexts × 3 queries = 900: `sel_any` (either target token of the queried row in the 16 selected far keys), `sel_both`, `mass_on_row` (\|w\| summed over the row's 6 tokens, mean over heads) | Compare with the SF2 port table (RL-057). Which stage changed: candidate selection or mass |
| Total far mass at 182 | Per layer, \|w\| at 182 summed over the selected far keys, mean over heads, 300 contexts | Whether removing the gate let mass go far at all |
| Forced selection (oracle / sham) | Accuracy on the item's own query, 300 far items, with fixed positions forced into the far selection at every block. Oracle = verb and target tokens of the 3 centre rows (9 positions). Sham = the same tokens of 3 fixed non-centre event rows (`h95_diag` items). Plus the actual unforced accuracy. One fixed setting each; no values are tried and chosen | Descriptive only. A positive gap supports "downstream can use the far row when it is present". A negative or null result says nothing on its own |
| Sealed loss logs | Mean main loss over checkpoints 21–24k, 37–40k and 45–48k | Late onset ("still improving at 48k"). It does not change the label; any extension needs a new card |

## 2. SF2 port sealed logs (RL-057 runs): items fixed before opening

- **To be opened** after this freeze: `RESULTS_SF2P/sealed/SF2P_{B,a,shift}_s{40,41}.jsonl`.
- **Read only:**
  - the mean main loss over checkpoints 21–24k, 37–40k and 45–48k;
  - the gate values (sigmoid of far_gate per layer) at 24k and 48k;
  - for (a), the selector norms at 24k and 48k; for (b), the shift norms at 24k and 48k.
- **Descriptive.** `NONE` (RL-057) is not changed by any trend. An extension of those runs would need a new card.

## 3. Not done

- No threshold is derived from these numbers for the C1 label.
- No windowed split of near (exploratory, not registered).
- No new runs.
