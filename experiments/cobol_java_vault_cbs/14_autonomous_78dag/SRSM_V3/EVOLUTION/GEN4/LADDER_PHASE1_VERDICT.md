# H61 × H63 positive-control ladder: phase 1 frozen verdict (PCL-07)

**Date:** 2026-10-31.

**Provenance:**
- amendment `425a117`; generator `2f9fdc9`; trainer `badba14`;
- gate ALL_PASS `9e5572a`;
- outputs `GEN4/RESULTS_LADDER/` (`.pt` sha256 in `PT_SHA256_phase1.json`).

**Recipe:** T_GLOBAL, seed 1. Fixed: 131,072 items, 12,000 steps, batch 16, AdamW 3e-4. Every cell ran once and exited 0. Training took about 9.5 min per cell, with RSS ≤ 1.12 GB.

## DOE outcome: **REPRESENTATION_SIMPLIFICATION_INSUFFICIENT** (0 / 8 LEARNABLE, 0 / 8 MARGINAL)

| Cell | N | Representation | final far AUC [95% CI] | near AUC | dev loss | far max pred share | best far AUC at any checkpoint | Class |
|---|---|---|---|---|---|---|---|---|
| L04C | 4 | CHAR | 0.485 [0.460, 0.511] | 0.508 | 1.099 | 0.85 | 0.520 | NOT_LEARNABLE |
| L04A | 4 | ATOM | 0.472 [0.447, 0.498] | 0.518 | 1.099 | 0.74 | 0.494 | NOT_LEARNABLE |
| L08C | 8 | CHAR | 0.487 [0.461, 0.511] | 0.529 | 1.098 | 0.80 | 0.525 | NOT_LEARNABLE |
| L08A | 8 | ATOM | 0.503 [0.477, 0.531] | 0.500 | 1.103 | 0.79 | 0.524 | NOT_LEARNABLE |
| L16C | 16 | CHAR | 0.495 [0.467, 0.523] | 0.509 | 1.102 | 1.00 | 0.511 | NOT_LEARNABLE |
| L16A | 16 | ATOM | 0.515 [0.488, 0.541] | 0.526 | 1.098 | 0.40 | 0.518 | NOT_LEARNABLE |
| L30C | 30 | CHAR | 0.506 [0.479, 0.532] | 0.517 | 1.098 | 1.00 | 0.525 | NOT_LEARNABLE |
| L30A | 30 | ATOM | 0.527 [0.501, 0.553] | 0.492 | 1.104 | 0.62 | 0.535 | NOT_LEARNABLE |

Dev loss stays at ≈ ln 3 = 1.0986 in every cell and at every checkpoint. Near items are not learned either.

## Hypothesis falsifiers (frozen in amendment §1, applied mechanically)

**H61 (candidate-row ladder): FALSIFIED at this budget.** Both frozen falsifiers fire:
- N = 4 is NOT_LEARNABLE for both representations;
- every cell lies within 0.05 far AUC of the others (range 0.472–0.527).

**H63 (atomic IDs): FALSIFIED at this budget.** Both representations are NOT_LEARNABLE everywhere.

**Boundary search (PCL-08) and replication (PCL-09):** not applicable, because no cell is LEARNABLE. No midpoint was run.

## Interpretation (bounded)

- Reducing the candidate rows to 4 and making IDs single tokens does **not** let T_GLOBAL leave the uniform predictor under the fixed recipe.
- The failure is therefore not explained by candidate count or by ID composition alone.
- This is **not** evidence that T_GLOBAL is incapable of the task. The model, optimiser and budget were held fixed by design.

## Pre-verdict sanity check (read-only; no output changed)

| Check | Result |
|---|---|
| Embedding table | 263 × 64 = the shared v3 vocabulary |
| T | T = 183 in both `mt_subj.py` and `mt_subj_v3.py` |
| Sample L04A item | the query token appears as target in exactly one row; label = that row's verb |
| Model | reads the final position, as in v1 / v2 |

**Structural note: this is a hypothesis, not a conclusion.**
- In every row the verb **precedes** the target ID.
- So a causal model needs a two-step circuit, even with atomic IDs:
  1. the target position must first gather its row's verb (a previous-token head);
  2. the decision position must then attend to the target that matches the query.
- A flat ln 3 plateau is the usual signature of such a circuit not yet having formed.
- This motivates H60 / H64 (owner §8) and the new hypotheses H65–H67.

## Next (owner sequence)

- PCL-10: design the H60 × H64 DOE as a separate card, frozen before any run (`GEN4/H60_H64_DOE_CARD.md`).
- H62 (capacity) stays last.
- H52 / SFx are not entered.
