# H92 verdict: far-gate audit and forward gate sweep (exploratory, descriptive)

**Registration.**
- Card `GEN4/H92_GATE_AUDIT_CARD.md` and code `h92_gate_sweep.py`: `bc3801b`, frozen before the run.
- Results: `GEN4/RESULTS_H92/H92_ANALYSIS.json`.
- 694 s, forward pass only. 500 fresh far and 500 fresh near D3 items.

## Audit (card §1)

**No implementation defect.**
- The gate is a learned scalar per layer, trained by AdamW with weight decay 0. Its gradient path is not cut.
- It acts **inside** the attention normalization on far-key mass, so the 2–4 % far weight of H91 follows from it directly.
- q, k, v and o are shared between local and far keys.
- Absolute positions are present.
- Training is deterministic.
- H88's net gate movement of ≤ 0.4 under Adam implies a gate gradient without consistent sign.

## Sweep (H88 s6–9; layers 0 and 1 set together)

| Setting | Far role-bal | Far L1 / L2 pair | Far margin | Near role-bal |
|---|---|---|---|---|
| actual (sigmoid 0.013–0.020) | 0.327–0.334 | 0.008–0.028 / 0.014–0.056 | −0.18 to −0.12 | 0.72–0.75 |
| zero (far removed) | 0.329–0.334 | about the same as actual | −0.24 to −0.12 | 0.72–0.75 |
| sigmoid 0.1 | 0.329–0.339 | ≤ 0.04 | −0.17 to −0.05 | 0.39–0.70 |
| sigmoid 0.25 | 0.335–0.344 | ≤ 0.04 | −0.16 to −0.06 | 0.33–0.48 |
| sigmoid 0.5 | 0.332–0.339 | ≤ 0.03 | −0.15 to −0.07 | 0.32–0.34 |
| sigmoid 0.5, random selection | 0.329–0.345 | ≤ 0.08 | −0.24 to −0.09 | 0.37–0.58 |

**Readings (per card).**

**Current far contribution.** Removing far mass changes neither far accuracy nor far pairs, and near is unchanged. The trained far path contributes nothing measurable to the output.

**Forced opening.**
- Far does not improve at any gate value, beyond the random-selection control or otherwise. All seeds stay at chance (about 1/3); pair rates are ≤ 0.08.
- **Near collapses** from 0.73 to about 0.33 at sigmoid 0.25–0.5. With learned selection it collapses harder than with random selection.
- So opening the gate at inference exposes **no** usable far information, and it injects mass that destroys the local computation.

**Per seed.** Seed 9, the only plausible case, shows no gain either. This matches the card's expectations for s6 to s8.

**Limit.** This is a null result for forced opening of a model trained with a closed gate. By the card it is **not** a criterion against training with an open initial gate (H94).

The near collapse does show something specific: an open gate at initialization will inject large far mass from the first update. Near non-inferiority is therefore a real risk for H94, and it is pre-registered there.
