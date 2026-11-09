# H91 forward-only diagnostics of SF2 far selection and TG letter-1 reading: card (FROZEN before any H91 code or run)

**Type.** Exploratory diagnostic.
- Forward pass only on existing checkpoints, and on seed-reconstructed initial models. No training, no backward pass, no probe fitting.
- Cap 60 min.
- It changes no verdict.

**Authority.** The owner said on 2026-11-09: "判断が必要な個所まで、自律的に進める". The H90 verdict named this read as the next cheap step. Training follow-ups stay with the owner.

**Items.** Fresh D3 items, `random.Random("MTv3d2l-H91-D3")`: the first 500 far items and the first 500 near items. The query is the generated one.

## Measures

### A. SF2 selection at the decision position (position 182, both layers)

Measured on H88 s6–9 at 24,000, and on the initial model of the same seed.

The initial model is rebuilt as in `ld_h68`: `torch.manual_seed(seed)`, then `mt_subj.Net("SF2")` with the 2L vocabulary. The parameter hash is recorded.

On far items, the D3 band is slots 10–14 (positions 60–89). Measures:
- **band share:** the fraction of the 16 selected far keys that fall in positions 60–89. Uniform chance is 30 / 167 = 0.180.
- **target coverage:** the fraction of the 3 centre rows whose **both** target letters are selected.
- **queried-row coverage:** the same for the queried row only.

Reading, per run, on layer 1, which sees layer-0 local summaries (descriptive):
- `SELECTION_LEARNED` if band share ≥ 0.5;
- `SELECTION_NOT_LEARNED` if band share ≤ 0.36 (2 × chance) and within ± 0.05 of the initial model;
- otherwise `PARTIAL`.

### B. SF2 effective far weight at position 182 (both layers, mean over heads)

Measured on H88 s6–9, far items. The attention weights are recomputed with the module's own `laminar`, `allowed_mask`, `normalize` and `cap` on the captured block input.

Measures:
- the far share of the absolute weight mass, Σ|w| over far keys ÷ Σ|w|;
- the band share of that far mass.

### C. TG reading of the query letters at position 182

Measured on H86 D3 s6–10. The softmax weights are recomputed from the captured block input.

Measures, per layer and head: the weight from position 182 to
- 181 (letter 1),
- 182 (letter 2),
- 180 (`?`),
- the queried row's target letters,
- the other centres' target letters.

Measured separately on far and near items.

Reading (descriptive):
- `Q1_NOT_READ` if no head in either layer puts a mean weight ≥ 0.05 on position 181;
- `Q1_READ` if some head puts a mean weight ≥ 0.30 on it;
- otherwise `WEAK`.

Attention weight is not causal use. These readings only localise where to intervene.

## Claims

All measures are descriptive. They do not attribute a mechanism.

The next steps are training changes, and each goes to the owner under a new number:
- a fixed-band selection screen or a gate change for SF2;
- a query-side change for TG.
