# H84 partial-route audit of D3 s6: frozen verdict

**Date:** 2026-11-07.

**Provenance:**
- card `99b963a`; analysis `b4b88d2`;
- inference only, on 6 stored checkpoints, each with sha256 checked;
- results in `GEN4/RESULTS_H84/H84_ANALYSIS.json`;
- 10,019 far items of DIAG `MTv3d-diag-D3`.

## Labels for D3 s6 at 36,000 (frozen rules)

**`SLOT_SUBSET`, `RANK_BIAS`, `ONE_LETTER_MATCH`.** `QUERY_FREE_COMPONENT` is **not** raised, so the card's integrity rule is not triggered.

Each label needs context:
- **`SLOT_SUBSET`** is the finding. D3 s6 solves evidence slot 10 completely and the other four target slots barely.
- **`RANK_BIAS`** follows from `SLOT_SUBSET`. Slot 10 is the lowest band slot, so when it is the evidence row it is always rank 0. Rank 0 accuracy (0.737) is a mix of slot-10 items (1.00) and others.
- **`ONE_LETTER_MATCH`** is **not specific to D3 s6.** All three fully learned runs show the same pattern (next section). It describes how every learned model uses the query, not the partial route.

## Per-slot main accuracy and aux slot accuracy a (chance 1/3 for main)

Distance of the evidence row from the query: slot 10 is 122, slot 14 is 98.

| Run | slot 10 | 11 | 12 | 13 | 14 | full |
|---|---|---|---|---|---|---|
| D3 s6, 36k: main | **1.000** | 0.387 | 0.417 | 0.452 | 0.427 | 0.540 |
| D3 s6, 36k: a | **0.994** | 0.214 | 0.405 | 0.462 | 0.318 | |
| D3 s6, 24k: main | **1.000** | 0.377 | 0.375 | 0.373 | 0.344 | 0.498 |
| D3 s6, 24k: a | **0.978** | 0.706 | 0.092 | 0.272 | 0.256 | |
| D3 s7 (learned): main | 0.958 | 0.956 | 0.927 | 0.966 | 0.974 | 0.956 |
| D3 s9 (learned): main | 0.982 | 0.982 | 0.982 | 0.957 | 0.939 | 0.968 |
| D3 s10 (learned): main | 0.961 | 0.961 | 0.935 | 0.962 | 0.958 | 0.955 |
| D3 s8 (non-learner): main | 0.393 | 0.274 | 0.414 | 0.301 | 0.307 | 0.338 |

**Reading.**
- D3 s6 already retrieved slot 10 perfectly at 24,000 and still does at 36,000. Between the two checkpoints, the other slots moved only from about 0.37 to about 0.42.
- So its plateau is a **slot-restricted retrieval**: one band slot, the farthest one, is fully solved. It is not a uniform heuristic across the band.
- Fully learned runs are flat across the five slots (0.93–0.98).

By label, D3 s6 is uneven at 36,000 (0.44 / 0.77 / 0.42), and this pattern is not stable between checkpoints (24k: 0.50 / 0.41 / 0.58). Learned runs are flat by label.

## Query-letter ablation (main accuracy against the original label)

| Run | Full query | `KEEP_1` (first letter only) | `KEEP_2` (second letter only) | `NONE` |
|---|---|---|---|---|
| D3 s6, 36k | 0.540 | 0.330 | **0.540** | 0.330 |
| D3 s6, 24k | 0.498 | 0.322 | **0.498** | 0.322 |
| D3 s7 | 0.956 | 0.332 | **0.957** | 0.332 |
| D3 s9 | 0.968 | 0.333 | **0.968** | 0.332 |
| D3 s10 | 0.955 | 0.331 | **0.955** | 0.331 |
| D3 s8 | 0.338 | 0.324 | 0.337 | 0.324 |

- **No query-free route.** With both letters replaced, every run is at chance (0.33). The partial route in D3 s6 depends on the query.
- **Every learned run uses only the second query letter.** Keeping the second letter alone gives the full accuracy. Keeping the first letter alone gives chance.

## Task-semantics finding (reported to the owner)

The generator draws the 3 centre ids so that they share no letters. One query letter therefore identifies the evidence row among the centres. All learned models use exactly one letter, the last token of the sequence. So in this task, **"retrieval" means matching one character at the final position against row ids up to 182 tokens back.** It does not mean matching a 2-letter id.

- **What does not change:** this is not a shortcut around retrieval. The evidence row still has to be found across the distance, and the gate shows that no tested probe reaches that information (largest AUC 0.51).
- **What changes:** what any later claim may say the models do, and the non-triviality condition for H52. H68–H82 results are not changed: they measure far evidence use, and they still do.
- **Why the second letter is used:** not established. The second letter is the final token, where z is read, but no mechanism is claimed.

## Disclosures

1. **One run.** The D3 s6 description covers that run only. The one-letter pattern covers 4 runs with learned components (D3 s6, s7, s9, s10) and one cell, D3.
2. **Compute.** About 9 min.
3. **The reading is descriptive.** No branch depends on it.

## Next

The integrity rule is not triggered, so H83 (H60 OFF control, card `c992d49`) proceeds under the owner's standing permission. The one-letter finding is reported to the owner as a task-semantics point for H52 non-triviality. Nothing about the generator or the oracle is changed.
