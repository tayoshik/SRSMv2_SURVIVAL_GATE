# SRSM-NICHE — Structural Niche Advantage Program · Ledger

SRSM-NICHE is a **new program started after H-DOM22 and the Survival Gate SG07–SG09 found no SRSM capability advantage**. It looks for the conditions under which SRSM-specific mechanisms should help. H-DOM22 R2 (nS 0, nT 2, nE 0, nI 14, nB 6) and the Survival Gate state (SURVIVAL_GATE_PENDING_ABLATION) are unchanged by anything here.

**Owner decisions (2026-10-08):**
- **Scope (c), two tracks:**
  - Track A: frozen DOE-3R S\* (SRSM attention).
  - Track B: X22 mechanisms (X07 signed, X08 dual, X09 centered, X10 near/far, X12 top-k) as normalization swaps inside the same Transformer skeleton. Track B is mechanism ablation, i.e. PIVOT evidence.
- **Stages:** Stage A (discovery: PROMISING / NEUTRAL / CONTRADICTED) is separate from Stage B (confirmation: new data, untouched test, 3 seeds; only Stage B can yield NICHE_SRSM_WIN).
- **Context:** MAX_LEN 1500, with Stage A sized to it (assumed default).

## N00 — effective receptive field of the frozen champions · SUPPORTED (mechanistic finding)

**Evidence:** `N00_RECEPTIVE_FIELD.json`, `N00B_FAR_CHANNEL.json`, `n00c_trace.py`. The probes are validation inputs; no labels were read.

- **T\* (fixed window 16, 4 layers):** the decision depends only on the last ~60 characters. Editing a character at distance ≥ 60 from the decision changed 0/12 decisions; at ≤ 40 it changed 12/12. This matches the theoretical 4 × 15.
- **S\*: the decision depends on two channels.**
  1. **Local:** the last ~55 characters.
  2. **Event channel:** a sparse, data-dependent, long-range path through layer-0 renewal events. Renewal lets each query attend to its last k = 16 *laminar* positions. In layer 0 the laminar (event) positions concentrate early in long inputs, so late queries, including the decision, attend to event tokens hundreds of characters back.
     - Edits at distance ≈ 800 (inside the event region) changed 12/12 decisions.
     - Edits at distance 55–500 (outside it) changed 0/12.
     - **Single-edit trace:** flipping the laminar state of one layer-0 position (743) changed the renewal mask of all 520 later rows (743–1262) and reached the decision (Δlogit 0.43).
  3. **What is exposed:** which positions become events is decided by the RegularityMonitor Q(t) ≤ ε\*, not by the task. The channel is therefore real but **not content-directed by design**.
- **Consequences for NICHE design:**
  - (i) Any evidence placed more than ~60 characters before the decision is invisible to T\* by construction. Far-evidence tasks against this control are partly decided by the control's window, not by learned capability. A claim from such tasks must be phrased as "renewal event selection extends reach under the matched budget k = 16", **not** as "SRSM beats Transformers".
  - (ii) A fair long-range test needs an additional control with full causal attention (an unmatched budget) to separate "reach" from "reasoning".
  - (iii) The H-DOM22 / SG07–SG08 tasks place the decisive `<CANDIDATE>` line inside the last ~60 characters, which is why both models could compete there.
