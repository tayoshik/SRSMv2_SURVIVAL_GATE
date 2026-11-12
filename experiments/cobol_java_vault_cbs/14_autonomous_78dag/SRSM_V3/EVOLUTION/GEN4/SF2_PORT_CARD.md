# SF2 port card, development stage (FROZEN before any port training run)

**Approval.** The owner approved the 6 recommendations, 「推奨どおり」, on 2026-11-12. History, estimand and the reasoning for the candidates are in `SF2_PORT_CARD_DRAFT.md` §0–§1, carried over unchanged. This file fixes everything that the draft left as [freeze].

**Code (frozen with this card):**
- `SF2/srsm_sf2_port.py` holds the variants. The frozen `SF2/srsm_sf2_attention.py` is unchanged.
- `sf2p_train.py`, `sf2p_eval.py`, `sf2p_chain.sh`;
- `sf2p_checks.py` with its result `RESULTS_SF2P/IMPL_CHECKS.json`.

## 1. Decisions (owner, 2026-11-12)

| # | Item | Fixed value |
|---|---|---|
| 1 | Updates | **48,000** |
| 2 | (a+b) | **Not included.** The interaction of (a) and (b) is **untested** |
| 3 | Mass route of (a) | **Separate normalisation of the selected far keys:** local and far keys are normalised separately (positive and signed channels) and mixed as (1 − ρ) local + ρ far, with ρ = sigmoid(far_gate) (the frozen parameter, init −4) |
| 4 | Salience in (b) | Reads the **unshifted** h. Only q, k and v see h_t + W·h_{t−1} |
| 5 | Selection if both pass | **(a)**, a fixed priority independent of the scores |
| 6 | Seeds and caps | Development seeds **40 and 41** (new); normal cap **20 h**, absolute cap **24 h**. The confirmation stage needs a separate approval |

## 2. Conditions

- **B:** frozen SF2 (`mt_subj.Net("SF2")`, as H88).
- **(a):** SF2 with a query-conditioned selector and separate far normalisation, `SF2QSel`:
  - far score s(t, j) = frozen salience term + ⟨U·[h_t; h_{t−1}], V·h_j⟩ / √16;
  - U is zero-initialised and V ~ N(0, 0.02), drawn from a separate generator seeded by the seed;
  - the selected keys get s(t, j) as their additive bias.
- **(b):** SF2 with a zero-initialised one-token shift on q, k and v in both layers, `SF2Shift`.

**Shared by all three conditions:**
- the recipe of H85 / H88 / L1: λ 1.0, AdamW 3e-4 with betas (0.9, 0.95), wd 0, batch 16, clip 1.0, 2 threads;
- data `MTv3d2l-train-D3-d<seed>` and order `MTv3d-order-D3-<seed>`;
- the same seed gives the same data, order and frozen-parameter initialisation in all three conditions;
- an RSS guard of 1,800 MB, set in memory as in H88b.

**Order:** B40 → a40 → b40 → B41 → a41 → b41.

## 3. Primary criteria (per run)

The L1 addendum-A statistics on a **new** development set, RNG `MTv3d2l-SF2P-dev-eval` (1,000 far and 500 near contexts). `FAR_PASS` iff:
- far min_q C_m LB ≥ 0.80;
- triple LB ≥ 0.80;
- disc H/P1 LB and disc H/P2 LB each ≥ 0.90.

Near is reported, with `NEAR_COLLAPSE` if near min_q C_m LB < 0.50. The final checkpoint (48k) is the only one judged.

## 4. Development label (k = FAR_PASS seeds of 2 per condition; `sf2p_eval.label`)

| Label | Condition | Reading / next |
|---|---|---|
| `B_PASSES` | B 2 / 2 | Frozen SF2 passes at 48k (a budget effect vs H88 at 24k). The modifications are not needed for the criteria. **Stop for the owner** |
| `BOTH_PASS` | (a) 2 / 2 and (b) 2 / 2 | Both suffice; **(a)** goes to confirmation |
| `A_ONLY` | (a) 2 / 2, (b) < 2 | Query-conditioned selection with separate far normalisation suffices; the in-attention shift alone does not, at 2 seeds |
| `B_SHIFT_ONLY` | (b) 2 / 2, (a) < 2 | The in-attention shift suffices despite query-blind selection |
| `SEED_DEPENDENT` | no 2 / 2, and (a) or (b) 1 / 2 | Seed-dependent. The condition at 1 / 2, with (a) preferred if both are, may go to confirmation (owner) |
| `NONE` | (a) 0 / 2 and (b) 0 / 2 (B not 2 / 2) | Neither modification reaches the criteria at 48k; the SF2 port is not supported. Any change needs a new card |

`flag_B_partial` is raised when B is 1 / 2; it is reported with whatever label applies.

**Not claimed in any case:**
- a ranking of (a) and (b);
- the mechanism;
- anything beyond 2L D3.

## 5. Opening rule

1. All 6 runs are valid: rc 0, a `done` line, the 48k steps completed.
2. The **SF2 diagnosis card** is frozen first: thresholds re-derived for SF2, a self-check with synthetic shortcut policies, context / query mixtures and a near-ceiling random-error policy, plus the complementarity check against the primary criteria. Its freeze creates the marker `RESULTS_SF2P/DIAG_FROZEN`. Without the marker, the chain stops at `TRAINING_DONE_WAIT_DIAG` and does not evaluate.

Sealed loss logs stay closed until evaluation.

## 6. Implementation checks (done before freezing; `RESULTS_SF2P/IMPL_CHECKS.json`, seed 40, inputs from RNG `SF2P-impl-check`)

**(a):**
- every frozen tensor and the aux head are bit-identical to B at init;
- with the switches off, the output and the top-k selection equal B exactly;
- with the selector on and separate normalisation off at init, they also equal B exactly;
- with everything on at init, the maximum logit difference to B is 0.017 (the separate normalisation changes the far share);
- gradient at init: `sel_u` 0.98e-3 and 0.80e-3; `sel_v` exactly 0 (U = 0 by design; V receives gradient once U moves);
- 153,073 parameters (+ 6,144), one optimizer group: lr 3e-4, wd 0, betas (0.9, 0.95);
- causal with non-zero added parameters (block 0).

**(b):**
- frozen tensors and the head are bit-identical to B at init;
- with the switches off, and at init with them on, the output and selection equal B exactly;
- gradient on the shift weights: 0.144 and 0.161;
- 155,121 parameters (+ 8,192), same optimizer group;
- causal.

**B:** 146,929 parameters.

**Timing (30 steps, 2 threads):**

| | B | (a) | (b) |
|---|---|---|---|
| s / step | 0.191 | 0.302 | 0.191 |
| 48k estimate | 2.55 h | 4.02 h | 2.55 h |
| RSS | 1,182 MB | 1,182 MB | 1,182 MB |

## 7. Operations and budget

- **Resume test (corrected design).** Condition (a), seed 99, 2,000 updates:
  - c1 and c2 run uninterrupted (determinism, reported as SAME / DIFF);
  - r is stopped at the 1,000 checkpoint and resumed;
  - PASS iff r equals c1 and exactly one resume happened.
- **On FAIL,** interrupted runs restart from scratch, once.
- **Watcher stop rule** as L1: 2 VM restarts in 24 h, or 3 in total.

**Budget:**

| Item | Estimate |
|---|---|
| Resume test | ≈ 0.5 h |
| 6 runs | ≈ 18.3 h |
| Evaluation | ≈ 0.4 h |
| **Normal cap** | **20 h** |
| **Absolute cap** | **24 h** (one rerun of an invalid run) |

## 8. Confirmation stage (not approved here)

Only the selected condition, on 4 new seeds, with an unopened confirmation set and the same criteria; 3 / 4 → 「SF2 移植 確認基準達成」. It needs a separate card and owner approval of its budget, ≈ 11–17 h depending on the condition.
