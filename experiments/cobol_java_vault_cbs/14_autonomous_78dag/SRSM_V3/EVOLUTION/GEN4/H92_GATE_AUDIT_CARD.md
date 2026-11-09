# H92 far-gate implementation audit and forward gate sweep on H88 checkpoints: card (FROZEN before any H92 code or run)

**Type.**
- Exploratory diagnostic: code read and forward pass only, on existing H88 SF2 checkpoints. No training, no backward pass.
- Cap 60 min.
- It changes no verdict.

**Authority.** The owner forwarded a review of H91 (2026-11-09) and said "続き". The review's integrated conclusion has three parts:
1. An implementation audit of the far gate is a precondition of the gate-initialization experiment (proposal 1).
2. Forced-gate and gradient diagnostics are interpretation aids, not preconditions.
3. Two items H91 omitted should be measured as baseline: far-zero logit and margin change, and gate-on / off contributions.

## 1. Code audit (done before this card; `SF2/srsm_sf2_attention.py`, `GEN3/mt_subj.py`, `GEN4/ld_h68.py`)

| Point | Finding |
|---|---|
| Gate parameter | `far_gate = nn.Parameter(torch.tensor(-4.0))`, one scalar per SF2 layer; `requires_grad` default True. Its init consumes **no** torch RNG |
| Optimizer | AdamW over `model.parameters()` and the aux head; lr 3e-4, betas (0.9, 0.95), **weight decay 0**; global gradient clip 1.0. No clamp, detach or `.item()` on the gate path |
| Where the gate acts | **Inside the attention normalization**. In `normalize`, the shifted-L1 positive mass of far keys is multiplied by sigmoid(far_gate) **before** row renormalization. The signed channel's raw far scores are scaled the same way. So the far share of attention weight is directly set by the gate: with 16 local and 16 far keys of equal mass, sigmoid(−4) ≈ 0.018 gives about 1.8 % far share. H91 measured 2–4 % |
| Shared parameters | q, k, v and o projections are **shared** by local and far keys. The only far-specific parameters are `salience` and `far_gate` |
| Selector gradient | Hard top-k: the salience gets gradient only through its additive bias on selected keys (W30) |
| Position | absolute position embedding `pos` added to the token embedding, so h_j carries absolute position |
| Determinism | dropout 0; no torch RNG after init; dev evaluation runs in eval mode without RNG. Data order comes from named `random.Random` streams |
| Learned or not | H88 gate logits ended at −4.32 to −3.87, so the gate moved. Under Adam, a consistent sign over 24,000 steps at lr 3e-4 could move it by up to about 7. A net move of ≤ 0.4 means the gate gradient had no consistent sign |

**Consequence.** The gate is learned, and it acts on attention weight directly. q, k and v are trained by the local path, so opening the gate at inference routes **trained** query-key scoring onto the selected far keys. A forced-open test is therefore interpretable, with the caveats below.

## 2. Forward sweep (H88 s6–9, layers 0 and 1 together)

**Items.** Fresh D3 items from `random.Random("MTv3d2l-H92-D3")`: 500 far and 500 near, original queries. For the pair measures, the three valid queries H, P1 and P2 per context, as in H90.

**Gate settings.**
- `actual` (the trained value);
- `zero` (logit −30, which removes far mass);
- sigmoid 0.1, 0.25 and 0.5.

**Control.** At sigmoid 0.25 and 0.5 the selection is replaced by a random far top-16: uniform, per item, `torch.Generator` seed 92. This keeps the scale and removes the learned selection.

**Measures per setting.**
- far: role-balanced accuracy; L1-pair and L2-pair rates (valid counterfactual, H90 definition); mean margin of the correct label;
- near: role-balanced accuracy.

**Reading (descriptive, per seed).**
- **far-zero vs actual:** the current far contribution to the output.
- **open vs actual:** whether trained q, k and v plus the learned selection can use far evidence when the gate is opened.

  Improvement counts as positive evidence only if it exceeds the random-selection control at the same gate value, and near accuracy does not collapse (drop > 0.10).

  A null result means only that opening the gate at inference does not expose usable far information. It is **not** a criterion against proposal 1.

Seed expectations (written before the run):
- s6 and s8 select away from the band, so no gain is expected.
- s7 is near chance, so at most a weak gain.
- s9 is the only seed where a gain is plausible.
