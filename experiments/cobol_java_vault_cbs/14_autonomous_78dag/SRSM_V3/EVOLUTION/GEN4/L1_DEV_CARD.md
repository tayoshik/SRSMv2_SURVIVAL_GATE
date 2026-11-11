# L1 development card: PC-SHIFT1 positive-control development on 2L D3 (FROZEN before any L1 training)

## Approval and basis

**Approval.** The owner approved items 2, 5, 6 and 8 of the integrated conclusion on the recommendation, with "この程度の判断は、自律的に進めてよい" (2026-11-11):
- the stage-0 budget;
- the PC-SHIFT1 branch;
- the development stage (≈ 5 h normal, ≈ 7 h absolute).

**Basis.**
- Discussion: `SF2_next_series_direction_discussion.md`.
- Audit: `STAGE0_AUDIT.md` §1–5.
- Draft: `L1_CARD_DRAFT.md`, superseded by this card where they differ.

**Level.** L1: the task and generator are unchanged; only the architecture changes.

**Status.** Development stage. It selects a candidate for a confirmation card; **no success claim can come from this card.**

## 1. Arms (all on TG, `mt_subj.Net("TG")`, built and seeded exactly as `ld_h68`)

| Arm | Change from TG |
|---|---|
| `shiftq` | Every attention layer gets q_t += W_prev · x_{t−1} (x = LN-ed attention input, x_{−1} = 0) |
| `shiftqkv` | Every attention layer computes q, k, v from x_t + W_prev · x_{t−1} |
| `tg` | None (concurrent control) |

**W_prev details.** W_prev is a bias-free 64×64 matrix, set to 0 after the model and the aux head are built. At step 0 the arm is therefore identical to TG; this was tested. The code is `l1_model.py`, on instances only.

**Why two variants.** Stage-0 row probes showed that TG's row key lacks the row's first ID letter (C at chance). A query-only shift might not be enough. Both variants are the same single structural prior, a causal one-token shift, at two reach points.

## 2. Recipe and runs

**Recipe.** The H85 / H86 recipe:
- 2L generator, D3;
- data `MTv3d2l-train-D3-d<seed>`, order `MTv3d-order-D3-<seed>`;
- λ = 1 aux (queried slot);
- AdamW 3e-4 (0.9, 0.95), wd 0, bs 16, clip 1.0.

**Length: 48,000 updates.**

**Runs, in this order:** shiftq s20 → shiftqkv s20 → tg s20 → shiftqkv s21 → shiftq s21. Seeds 20 and 21 are new.

**Only the 48k checkpoint is judged.** A 24k copy is kept but not evaluated.

## 3. Operations (as Stage 1)

- **Resume test first:** shiftqkv, seed 99, 1,000 updates, continuous vs stopped at 500 and resumed; bit-identical state hash required.
- Atomic checkpoints every 1k, with optimizer, order and RNG state.
- **Interrupted runs:**
  - resume only after RESUME_OK;
  - otherwise one restart from scratch;
  - a second restart stops the chain.
- Losses and ‖W_prev‖ go to `sealed/`; `run.log` holds validity items only.
- Evaluation starts after all 5 runs are valid.
- A common defect stops everything.
- Watcher stop rule: 2 VM restarts in one day or 3 in total.

## 4. Evaluation (`l1_eval.py`, natural condition only)

**Items.** 1,000 fresh far and 500 near contexts (`MTv3d2l-L1-dev-eval`).

**Harness (`l1_harness.py`).** 3 queries × 6 verb permutations on the same rows. Measures:
- min_q C_m (context bootstrap, 2,000 resamples, min taken inside each resample);
- C_m by query;
- triple over all 6 permutations;
- single-eval triple;
- L1 and L2 pairs;
- disc_H_P1 / disc_H_P2;
- same-answer rate.

**Development label per shift run.** `PROMISING` iff all of the following hold; otherwise `NOT_PROMISING`:
- far min_q C_m LB > 0;
- disc_H_P1 > 0.60;
- disc_H_P2 > 0.60.

On the 0.60 bar: one-letter policies give 0.50; the stage-0 random-tie policy gave 0.503.

**Outcome.**
- `D1_PROMISING`: at least one shift run is PROMISING.
- `D0_NOT_PROMISING`: otherwise.

The near metrics and the TG control are reported alongside. Near enters no rule at this stage.

## 5. Branches

| Outcome | Next |
|---|---|
| D1 | Write a confirmation card for the best PROMISING variant. The variant is picked by far min_q C_m, ties broken by triple over permutations. The card uses new seeds (candidate 4, TG 1–2) and freezes δ_new, the near margin and the success level before running. Its budget is the owner's decision. |
| D0 | No automatic change. Report and re-examine with the owner. The options include L3 (query also stated first; a task change, owner), L2 (M1), and (d) leaving this line. |

## 6. Claims

**Positive at development level:** "a causal one-token shift made far two-letter discrimination appear in at least one development run". It is not a success claim. A positive confirmation would be limited to: a structural prior that mixes the previous token makes the task learnable in a 2-layer model. It says nothing about plain TG, SF2, or the SF2 selector / gate.

**Negative:** limited to the two variants, 48k, and seeds 20 and 21. Not "impossible".

## 7. Budget

**Measured:** about 0.05 s per update, so about 0.7 h per 48k run.

| Item | Estimate |
|---|---|
| Resume test | 0.05 h |
| 5 runs | ≈ 3.5 h |
| Evaluation | ≈ 0.3 h |
| **Normal cap** | **5.0 h** |
| **Absolute cap** | **7.0 h** (one rerun of a run judged invalid before opening, plus slack) |

If the wall clock passes 5 h before evaluation, it is recorded as a deviation. The chain is not cut once runs have started.

**Stage 0 used:** 517 s + 693 s + a 1-minute smoke check, inside the 2.0 h stage-0 cap.
