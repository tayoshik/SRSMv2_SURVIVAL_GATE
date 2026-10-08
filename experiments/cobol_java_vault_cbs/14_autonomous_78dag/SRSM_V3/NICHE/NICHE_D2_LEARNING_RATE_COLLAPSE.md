# NICHE-D2 — 2026-10-08 — DOE-3R learning rate collapses the skeleton: diagnose, amend, clean rerun

## Finding

After NICHE-D1 was fixed (train shuffled), the rerun T_LOCAL on N02 was **still at chance** on the trivial levels. Its predictions were constant: score_not_safe = 0.832 ± 0.002 for every input. The model ignores its input.

## Diagnostic (`nd1_protocol_diagnostic.py`, `ND2_PROTOCOL_DIAGNOSTIC_log.txt`; not a Stage A result)

T_LOCAL was trained on N02 train and evaluated on the d = 0 and d = 4 levels of the **v1** N02 test split. Only the learning rate and epochs vary.

| Protocol | Accuracy (d ≤ 4) | Score SD |
|---|---|---|
| lr 1e-3, 5 epochs (DOE-3R as frozen) | 0.49 | 0.002 (collapsed) |
| lr 3e-4, 5 epochs | 0.79 | 0.46 |
| **lr 1e-4, 5 epochs** | **0.83** | 0.45 |
| lr 1e-3, 15 epochs | 0.81 | 0.47 |

## Amendment (applies identically to every arm; made before any valid Stage A result)

- **Learning rate:** 1e-3 → **1e-4**. Epochs (5), train size (686), optimizer factory, betas, weight decay, GRAD_CLIP, seed and arms are unchanged.
- **Fresh test split:** each test split is regenerated with seed suffix `-v2`, because the diagnostic looked at v1 test levels of N02. The train splits are byte-identical, as the manifest shows.
- **Unchanged:** tasks, factors, levels, metrics, criteria and patterns.
- **Invalid results kept:** the partial run under lr 1e-3 is kept in `RESULTS_INVALID_D2/` and excluded.

## Implication for earlier programs (recorded, not acted on)

The H-DOM22 champions S\* and T\* were trained with this same lr 1e-3 protocol. S\*'s validation balanced accuracy was 0.488, which is near chance. That is consistent with the same input-insensitive collapse. H-DOM22's "no SRSM advantage" may therefore partly reflect comparing undertrained models.

H-DOM22 R2 and the Survival Gate results are **not** changed. This is a hostile-review item and a candidate for a separately preregistered re-training study.
