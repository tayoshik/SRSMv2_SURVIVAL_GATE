# SF2 development log → v1 frozen

**Data:** all development used **ARH train data only**, with a fixed internal 20% validation slice selected by scenario hash; E04 is split by base_item. No ARH or NICHE test split was read. **Protocol:** NICHE-D2 (lr 1e-4, 5 epochs, seed 20261008).

## v0, all mechanisms on (`DEV/dev_v0_E02_E06_E01.log`)

| Task | Internal validation accuracy |
|---|---|
| E06 | 1.00 at all levels |
| E01 | 0.85–1.00 at every distance, including 1000 |
| E02 | 0.50, not learned |

**Task sanity check.** T_LOCAL learns E02 on the same slice, at 0.90–1.00. The failure is therefore SF2-specific.

## Single-mechanism diagnosis on E02 (`DEV/diag_v0_single_mechanism_E02.log`)

| Configuration | Accuracy |
|---|---|
| F only | 1.00 |
| peak cap only | 1.00 (identical to F only, as expected: the laminar gate is used only by C and G, and the cap rarely binds) |
| G only | 0.99 |
| **C only** | 0.68 |
| **E only** | 0.53 |
| all | 0.50 |

**Cause: initial states, not the mechanisms.**
- **E** started with a 50% signed share. Signed L1 weights largely cancel, so the gradient signal was weak.
- **C** started with 16 random far keys at full mass plus random salience biases, which diluted the local evidence.

## v1 fix (initialization only; mechanisms unchanged)

- The signed share starts at sigmoid(−3) ≈ 5%.
- Far-key mass is multiplied by a learned sigmoid(far_gate), with far_gate initialized at −4 (≈ 2%).
- The salience weight is initialized with std 0.01.
- Causality tests pass (`test_sf2_causality.py`).

## v1 recheck on E02 (`DEV/diag_v1_E02.log`)

| Configuration | v0 | v1 |
|---|---|---|
| C only | 0.68 | 1.00 |
| E only | 0.53 | 0.97 |
| all | 0.50 | **0.77**, still learning at epoch 5 (loss 0.82 → 0.71) |

## Freeze decision

SF2 is frozen at v1. No further iteration on development data, to avoid design overfitting.

**Disclosed limitation:** with all mechanisms on, v1 learns ARH-E02 more slowly than any single mechanism does. A weak SF2 result on E02 may therefore reflect slow combined optimization, not the absence of an E-type capability. The single-mechanism variants are candidates for Track M (`HYPOTHESIS_BACKLOG` W2-H71/72).
