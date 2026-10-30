# GEN3 MT-SUBJ — run log

## Run 1 (2026-10-30 12:3x–14:46Z) — INVALID: IMPLEMENTATION_BUG (no candidate verdict possible)

**B1 — degenerate evaluation sets.**
- **What happened.** `val` and `test` were built as `[example(random.Random(seed_string)) for _ in range(2000)]`. That creates a new, identically seeded RNG for every item, so each set was **one example repeated 2,000 times**.
- **Effect.** Every reported accuracy was exactly 0 or 1. The training data, built from a single RNG, was correct.

**B2 — memory guard too tight.**
- **What happened.** The guard was tightened to 900 MB after launch planning. The 5 SF2-family runs (SF2, QSAL, ASSOC, READOUT, SF2_QF) reached 0.92–1.18 GB and stopped themselves (rc = 1) at the first check after step 500.
- **Effect.** TG, TL and TG_QF completed, but on the degenerate evaluation sets.

**Handling.**
- All outputs are kept in `RESULTS/invalid_run1/`. They are not used for any verdict.
- **Fixes:**
  - B1: one RNG per evaluation set;
  - B2: guard 1.4 GB, with SF2-family runs in one lane, one at a time, beside DOE-L Stage 2.
- **Unchanged:** falsifiers, metrics, training budget (3,000 steps, batch 16, lr 3e-4), data seeds, model seed 1 and the arm set.
- **Rerun** of all 8 arms as run 2.

**Was anything seen?** Run 1 showed no informative metric, because the evaluation sets were degenerate. Its only information is runtime and memory.

## Run 2a (stopped after 5.5 min) → Run 2b

**Why it was stopped.**
- Run 2 started after fixes B1 / B2. About 5.5 minutes in, while only SF2 and TG were training and no evaluation output had been read, it was stopped for an **output-only change**.
- The change saves the best checkpoint and the per-item TEST logits. The owner's far-evidence-AUC metric for the stability audit needs them; run 2a saved neither.
- **Unchanged:** computation, data, budget, seeds, falsifiers and metrics.

**Handling.**
- The two partial `.out` files are kept unread in `RESULTS/stopped_run2a/`.
- Run 2b reruns all 8 arms from the start.

**Run 1 status.** INVALID_IMPLEMENTATION_RUN. Only its runtime and memory diagnostics may be used.

**Smoke test before run 2b.**
- The first version of the saving code had a syntax error. It was found by a smoke test and fixed.
- The smoke test ran TG with **seed 99**, which is not a protocol seed, for only 500 steps. Its outputs were deleted after the file-format check.
- It printed TG val / test accuracies (≈ 0.37 overall at 500 steps). These are disclosed here and used for nothing.
