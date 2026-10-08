# ARH — Receptive-Field Baseline (control record, written before any ARH model exists)

**Source:** the frozen SRSM-NICHE N00 Receptive-Field Audit (`../NICHE/N00_RECEPTIVE_FIELD_AUDIT.md`, commit `cb57be6`). It covers the frozen H-DOM22 champions on validation inputs, with no labels read. **Unit:** model positions. The character tokenizer gives 1 char = 1 position, and ARH stores distance in model positions.

| Model | What can reach the decision position | Measured |
|---|---|---|
| **T_local** (window 16 × 4 layers) | only the last ≈ 60 positions | edits at ≥ 60 changed 0/12 decisions |
| **S\*** | a local path of ≈ 55 positions **plus** a sparse renewal-mediated path reaching hundreds of positions | edits in the layer-0 event region (≈ 800 back) changed 12/12 decisions; edits at 55–500 changed 0/12 |
| **T_global** (full causal attention) | the whole input | verified in the NICHE smoke test (evidence at distance 1003 affects the decision) |

## Consequences fixed for ARH

1. **T_local alone is not a sufficient control.** Every ARH task whose decisive evidence can lie more than 60 positions from the decision includes **T_global**.
2. **Q1 and Q2 are kept separate.**
   - Q1 (S\* vs T_local) asks about *sparse reach*.
   - Q2 (S\* vs T_global) asks about *integration / reasoning when both can access the evidence*.
   - An access difference is never reported as a reasoning difference.
3. **The renewal path is content-independent.** Whether a position becomes a renewal event is decided by the RegularityMonitor threshold, not by the task. ARH therefore stratifies S\* results by a label-blind reachability probe: does replacing the decisive event word change S\*'s logits? That gives ON- and OFF-renewal strata. An advantage confined to the reachable stratum is labelled PROMISING_SPARSE_ACCESS, and no semantic long-range selection is claimed for it.
   - The ON/OFF factor is **measured on the trained S\*, not manipulated a priori**. The event map is produced by the trained model on each input, so it cannot be fixed before training.
4. **Compute is not claimed to be matched.** T_global is not budget-matched to T_local. Capability and cost (latency, peak RSS) are reported separately.
