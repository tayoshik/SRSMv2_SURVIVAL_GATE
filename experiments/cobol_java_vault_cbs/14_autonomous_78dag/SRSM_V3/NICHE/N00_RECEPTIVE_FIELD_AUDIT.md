# N00 — Receptive-Field Audit (frozen Stage A premise)

- **Evidence:** `N00_RECEPTIVE_FIELD.json`, `N00B_FAR_CHANNEL.json`, `n00c_trace.py` (commit `cb57be6`).
- **Models:** the frozen H-DOM22 champions at seed 20260927.
- **Inputs:** validation; no labels read.
- **Unit:** model positions (character tokenizer, so 1 char = 1 position).

| Model | Empirical decision horizon | Evidence |
|---|---|---|
| T_local (window 16 × 4 layers) | ≈ 60 positions | Edits at distance ≤ 40 changed 12/12 decisions; at 55, 7/12; at ≥ 60, 0/12. This matches 4 × 15. |
| S\* | local ≈ 55 positions **plus** a sparse renewal-mediated long-range path | Edits at 55–500 changed 0/12. Edits at ≈ 800, in the layer-0 event region, changed 12/12. One layer-0 laminar flip (position 743) changed 520 later renewal-mask rows and the decision (Δlogit 0.43). |

**The renewal path is content-independent.** Which positions are events (laminar, Q(t) ≤ ε\*) is decided by the RegularityMonitor threshold, not by the task. That S\* can see 800 positions back does **not** imply that it can select the needed evidence 800 positions back. Today it reaches only what happens to sit on a renewal anchor.
