# L1 card (DRAFT, not frozen): positive control for far two-letter matching on 2L D3 — PC-SHIFT1 development stage

**Status.** Draft for owner approval. It is not frozen, and nothing has been run.
- Basis: the integrated conclusion of `SF2_next_series_direction_discussion.md` and `STAGE0_AUDIT.md`.
- Owner decisions open: items 3–9 of the integrated conclusion. This includes the branch, the PC-SHIFT1 model configuration, the stage-0 and development budgets, and the near margin.

## 1. Question and level

**Question.** With the generator and task unchanged, does adding a causal one-token shift to TG let it learn far (distance 98–122) two-letter matching in the natural condition?

**Level L1** (architecture changed, task unchanged). Per `SF2_next_series_direction_discussion.md`:
- L2: same architecture, easier information route;
- L3: easier task.

**Why PC-SHIFT1 (from STAGE0_AUDIT):**
- TG uses only letter 2 on far items and also on near items. Its gap is on the query side, not distance-specific.
- The rule's other branch, TG extended to 48k, was already run (H86) and stayed one-letter.

## 2. Arms

**PC-SHIFT1.** TG (`mt_subj.Net("TG")`, unchanged recipe) plus, in every attention layer:

  q_t = q_t^base + W_prev · LN(h)_{t−1}

- The shift takes the same normalised input that feeds q, from position t−1 only. Position 0 gets zeros.
- W_prev ∈ R^{d×d}, d = 64, is **initialised to 0**, so the arm starts identical to TG.
- The shift is the only difference from TG: same data, order, init seed and recipe.
- It is implemented on module instances; frozen files stay unchanged.

**TG concurrent control.** Same seed, same data and order, no shift. It reproduces the TG baseline under the same build.

**Development seeds.** 20 (PC-SHIFT1 and TG) and 21 (PC-SHIFT1 only, if the budget allows). These are new seeds; seeds 10 and 11 are not reused.

**Recipe.** As H85: 2L generator, D3, `MTv3d2l-train-D3-d<seed>`, λ = 1 aux (queried slot), AdamW 3e-4 (0.9, 0.95), wd 0, bs 16, clip 1.0. **24,000 updates.**

**Risk, disclosed.** The TG one-letter onset came at 8k–24k (H86). PC-SHIFT1 may also need more than 24k. If so, that is decided in the confirmation card and is not extended inside this one.

## 3. Operations (carried over from Stage 1)

- 1k operational check; atomic checkpoints with RNG state; resume only if bit-exact; ABBA run order where pairs exist.
- Sealed performance logs, opened only after all runs are valid.
- Intermediate checkpoints are not evaluated.
- A common defect stops the whole stage.
- Environment record.

## 4. Evaluation (natural condition only; no forcing)

- **Items.** 1,000 fresh far and 500 near contexts from a new RNG name. A counterfactual harness puts the same 30 rows under the H, P1 and P2 queries.
- **Primary.** Far **min_q C_m** (verb-permutation diagnostic, 3 queries × 6 permutations). min_q is computed inside each resample of a context bootstrap stratified by query type.
- **Second primary candidate.** Far triple over all 6 permutations. Every shortcut policy scores ≈ 0 on it.
- **Required checks, reported together:**
  - discrimination in one-letter competitions: H vs P1 (shared letter 1) and H vs P2 (shared letter 2), reported separately;
  - L1 and L2 pairs;
  - near min_q C_m and near triple vs the concurrent TG.
- **Development rule (descriptive, picks the candidate for confirmation).**
  - "Promising": far min_q C_m LB > 0 in at least one PC-SHIFT1 seed, together with a one-letter competition rate above 0.5 in both competition types.
  - Development cannot produce a claim of success.
- **Confirmation (separate card).**
  - New seeds: candidate 4, TG 1–2.
  - δ_new, the near margin and the success level for "two-letter matching achieved" are frozen before running.

## 5. Shortcut table (registered expectation)

From `STAGE0_AUDIT.md` §3:
- one-letter, query-ignoring and fixed-label policies give min_q C_m ≤ 0.003 and triple over permutations ≤ 0.001;
- a perfect matcher gives 1.0 on both.

A primary measure passes only if every listed shortcut fails it.

## 6. Closing text templates (frozen with the confirmation card)

- **Positive (L1):** "On 2L D3 with the task unchanged, TG with a causal one-token query shift learned far two-letter matching in the natural condition. The claim is limited to the statement that a structural prior mixing the previous token makes the task learnable in a 2-layer model. It does not say that plain TG, SF2, or the SF2 selector / gate can do this."
- **Negative:** "At 24k, PC-SHIFT1 did not learn far two-letter matching in the natural condition. This is not 'impossible'. Budget and seed limits are stated, and no change is added automatically."

## 7. Budget (development stage)

| Item | CPU wall clock |
|---|---|
| PC-SHIFT1 s20, TG s20, PC-SHIFT1 s21 (each ≈ 1.6–2.0 h, to be confirmed by profiling) | ≈ 6.0 h, or 4.0 h with two runs |
| Evaluation and spare | 1.0 h |
| **Normal cap** | **≈ 5 h with two runs** (conclusion item 8), ≈ 7 h with three |
| One rerun of a run judged invalid before opening | +2 h |
| **Absolute cap** | **≈ 7 h** (two-run version) |

Stage-0 forward work (E2 query switch, harness, PC-SHIFT1 unit tests, row-side probes, profiling) comes first, under its own budget: 2.0 h normal, 2.5 h absolute.

## 8. Not in this card

M1, A2 and B2 (see `NEXT_SERIES_MEMO.md`), SF2 changes, and generator changes.
