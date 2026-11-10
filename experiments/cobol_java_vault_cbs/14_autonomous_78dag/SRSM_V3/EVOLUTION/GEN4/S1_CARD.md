# S1 card: Stage 1 mechanism pilot, Oq-m vs sham₃-m on D3 (FROZEN before any Stage-1 training)

**Approval.** The owner approved items 1–8 of the recommendation sheet ("1〜8 すべて推奨どおり承認", 2026-11-10). That sheet came from the integrated conclusion `Stage1_approval_judgment.md`.

**Preconditions.**
- H99 (`44d3d3c`).
- H100 (`96a987c`): inference Oq-m with gate bypass recovered 0 / 4 in H88 and 0 / 4 in H94, so Stage 1 is not reconsidered.

**Status.** A mechanism pilot, not a confirmatory test. Two seeds do not estimate a success rate. A positive result is not "selection was the bottleneck".

## 1. Arms and recipe

**Arms.**

| Arm | Forced far positions (training and own-arm evaluation) | Gate |
|---|---|---|
| Oq-m (`oq`) | the queried centre row's verb and two target letters | forced positions get scale 1 (bypass); other far keys get σ(gate) |
| sham₃-m (`sham`) | the same offsets of one in-band non-centre row: D3 band slots 10–14 for far items, NEAR slots for near items; 2 candidates per item. Chosen by sha256 of (context tokens **without verb positions** + role) | same bypass |

**Recipe** (`s1_train.py`):
- frozen SF2 with gate init −4;
- λ = 1.0, with the aux target = queried centre slot;
- AdamW lr 3e-4, betas (0.9, 0.95), wd 0; batch 16; clip 1.0;
- k = 16, with the forced positions inside k;
- 24,000 updates;
- per-seed data `MTv3d2l-train-D3-d<seed>` (N_TRAIN from `ld_ladder`); order `MTv3d-order-D3-<seed>`.

**Seeds and order.** Seeds 10 and 11. Run order: oq s10 → sham s10 → sham s11 → oq s11.

**Composite intervention.** The aux loss stays as specified. Oq-m therefore combines correct-content supply, gate bypass and an easier aux target.

**Equality with stock.** The forward with forcing off equals the stock model exactly (maximum difference 0.0, H99). The control is the concurrent sham, so no stock run is reproduced.

## 2. Operations

- **Checkpoints.** Every 1,000 updates, with model, head, optimizer, data-order and torch RNG state. Written atomically (temp file + `os.replace`) with a sha. Kept copies at 6k, 12k and 18k, plus the final 24k.
- **Resume.** Allowed only if the resume test passes bit-identity: seed 99, oq, 2,000 updates, continuous run vs a run stopped at 1,000 and resumed, compared by final state hash.
- **Restarts.** If the resume test fails, an interrupted run restarts from scratch, once (O0). Stop the stage after 2 restarts in one day or 3 in total.
- **Blinding.** Performance values (losses, gate) go only to `sealed/`. `run.log` carries validity items: step, finite, RSS, checkpoint sha. Nothing is evaluated until all 4 runs are valid.
- **Budget.**
  - Measured smoke speed: about 0.3 s per update, so about 2.0 h per run and 8 h for four.
  - Cumulative normal cap 19 h (used before Stage 1: about 9.6 h). Absolute cap 20.9 h, with the extra 1.9 h usable only for one O0 re-run decided before opening.
  - Wall clock counts in full.

## 3. Evaluation (`s1_eval.py`; opened only after all 4 runs are valid)

**Items.** 1,000 fresh far and 500 near contexts from `random.Random("MTv3d2l-S1-D3")`.

**Primary.** Far C_m from the verb-permutation diagnostic (3 queries × 6 permutations), with the **true Oq positions forced and bypassed in both arms**.
- D = paired context bootstrap (2,000) of C_m, Oq − sham.
- Q = Oq-m's own C_m (bootstrap of the mean).
- S = sham's own C_m.

**Descriptive:**
- natural condition (no forcing; expected ≈ 0 by construction, not counted as negative evidence);
- own-arm condition;
- far triple accuracy (secondary criterion A: paired difference LB > 0 and Oq triple LB > 1/6);
- F and Q measures;
- near role-balanced and triple accuracy (natural);
- near triple Oq − sham, flagged as a near loss if ≤ −0.05;
- H94 near accuracy as a reference.

## 4. Classification (applied in this order)

**Per seed:**

| Class | Condition |
|---|---|
| S1 | D LB > 0, D point > 0.10, Q LB > 0 |
| SΔ | D LB > 0, Q LB > 0 (D point ≤ 0.10) |
| SR | D upper < 0 |
| S1′ | Q LB > 0 and S LB > 0 |
| SQ | Q LB > 0 |
| S0 | otherwise |

**Overall:**

| Branch | Condition | Next |
|---|---|---|
| validity | all 4 runs valid; pairs complete | otherwise no judgment |
| O1 | both seeds S1 | apply for the A2 audit (letter-1 retention at 181, selector gradient route, gate / mass) |
| O2 | exactly one seed S1 | hold; an extension (1 pair = 3.8 h or 2 pairs = 7.6 h) needs separate approval, with a 4-run rule fixed before it runs |
| O3c | any SR | recorded as inconsistent |
| OΔ | any SΔ | recorded as a small specific difference, not negative |
| O1′ | any S1′ | recorded as a non-specific effect |
| O3b | any SQ | recorded as an Oq-only response |
| O3a | otherwise | recorded as negative |

All branches except O1 lead to a new card, not to A2. Only the 24k checkpoint is judged; borderline counts as negative; no checkpoint is picked from 6k / 12k / 18k. δ = 0.10 was chosen after viewing existing results and is uncalibrated.

## 5. Claims

- **Positive:** "supplying the correct row during training with gate bypass raised the reader's matching contrast over a distance-matched sham". It does **not** say that selection was the limiting factor.
- **Negative:** limited to λ = 1, gate −4 with bypass, k = 16, 24k, and seeds 10 and 11. The 95 % upper bound with 0 / 2 positive seeds is 0.78, a reference calculation under independence.
- **Closing layer 3:** written from the branch, scoped to "the current-specification SF2 improvement line".
