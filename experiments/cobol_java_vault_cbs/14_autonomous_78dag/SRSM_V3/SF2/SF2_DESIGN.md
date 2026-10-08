# SRSM-SF2 — SoftmaxFree SRSM redesign for C / E / F / G (owner authorization, 2026-10-08)

**Authorization:** for SoftmaxFree models, modification and model-file changes are allowed in order to strengthen:
- C — sparse long-range access;
- E — retention of positive and negative (competing) evidence;
- F — regularity-preserving state stability;
- G — dynamic affective-state inference.

**Classification:** ARCHITECTURE_CHANGE. SF2 is a **new architecture**, not S\*.
- The frozen files (`attention.py`, `regularity_monitor.py`, `renewal_kernel.py`, `leray_hopf.py`, `k41_scaling.py`) are **not edited**. H-DOM22 S\* stays the reference arm and stays reproducible.
- SF2 lives in `SF2/srsm_sf2_attention.py`. It is a drop-in replacement for the block attention with the same skeleton, heads and FFN.

## Mechanisms (each an independent switch, for one-at-a-time attribution)

| Target | Mechanism | Change versus S\* |
|---|---|---|
| F | streaming causal regularity: Q_t = w_geom·\|Δh\|² + w_freq·\|h − EMA(h)\|², with a soft laminar gate; Leray-Hopf-style per-row peak cap | replaces the O(T² log T · D) prefix-FFT monitor (87.8% of S\*'s latency gap) with an O(T·D) causal statistic |
| C | content-directed sparse access: local window 16 plus the top-k = 16 most salient earlier keys (salience = learned ⟨a, h⟩ × laminar gate); the selected keys get the salience as a score bias, so the selector is trained | replaces S\*'s content-independent renewal events (N00) with learned selection |
| E | dual-channel normalization: (1 − m_h)·shifted-L1 positive channel + m_h·signed L1 (X07) channel, with m_h learned per head | allows negative evidence weights, i.e. subtraction of contradicting evidence |
| G | event-gated state channel m_t = (1 − g_t)·m_{t−1} + g_t·u_t, computed exactly in parallel | adds a persistent latent state across positions |

**Tests:** `test_sf2_causality.py` 3/3 pass in the WSL venv:
- every single-flag configuration and the full model are causal under future perturbation;
- the local-only configuration cannot see beyond its window;
- gradients reach every mechanism parameter.

## Development discipline (no tuning against any test set)

- **Data:** SF2 development and debugging use **only training data**: the NICHE and ARH train splits, with a fixed internal validation slice carved from train. No NICHE or ARH test split is evaluated with SF2 before SF2 is frozen by commit hash.
- **After freezing:** SF2 v1 enters later stages as an additional arm under its own preregistration. Whole-model SF2 vs S\* / T_local / T_global and one-flag-at-a-time ablations are run on fresh test splits.
- **Training protocol:** the NICHE-D2 protocol (lr 1e-4, 5 epochs, 686 train) for parity with the other arms.
- **No combinatorial search:** the mechanism list and the flag set above are fixed now.
