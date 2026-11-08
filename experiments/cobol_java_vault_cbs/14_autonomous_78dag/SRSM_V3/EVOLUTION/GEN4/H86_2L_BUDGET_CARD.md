# H86 two-letter retrieval with a doubled budget on MT-SUBJ-v3-DIST-2L: card (FROZEN before any H86 code or run)

**Trigger.** H85 `ab874f8` gave Q3: 0 / 10 two-letter runs at 24,000 updates. All 6 learners match the second query letter only. Five of the six reached LEARNABLE only after 18,500, so 24,000 may truncate a later transition. **Owner decision (2026-11-08):** follow the recommendation (2L budget extension). Such follow-ups are delegated to Claude.

**Objective.** Determine whether, with the budget doubled to 48,000 updates, the H85 runs move from the one-letter plateau to two-letter retrieval.

**Freeze.** Committed before any H86 code or run. Not edited after results; dated addenda only.

## 1. Design

| Item | Value |
|---|---|
| Runs | 10: D3, D5 × seeds 6, 7, 8, 9, 10 (all H85 runs, learners and non-learners) |
| Only change from H85 | **48,000 updates** (H85: 24,000) |
| Generator, data, recipe | as H85: MT-SUBJ-v3-DIST-2L (gate `844e415`), the same training items, init seed and order RNG, H60 ON (λ = 1.0), T_GLOBAL, BASE |
| Trainer | `ld_h68.py` and `ld_h85.py` unchanged; `ld_h86.py` sets only `STEPS` and the results folder, and repeats the `ld_h85.py` gate assertion |

**Path pairing.** Training is deterministic: H82 repeated H81 paths with a difference of 0.0. So each H86 run should equal its H85 run up to 24,000. The analysis compares the first 48 dev checkpoints (all fields except wall time) with H85:
- If they differ, `PATH_MISMATCH` is reported for that run.
- The run's 48,000 result still counts. Only the "continuation of H85" reading is dropped for it.

**Run failure rule.** As H81. No further extension inside H86.

## 2. Measurements

As H85 §4, at 48,000. Per run:
- far AUC and class, near AUC;
- localization class and query switch;
- acc_H, acc_P1, acc_P2;
- `KEEP_1`, `KEEP_2`, `NONE`;
- TWO_LETTER, defined as LEARNABLE and acc_H ≥ 0.80.

The data audit is as H85, with the same items. The checkpoint curves to 48,000 are reported.

**Per-run transition** (H85 at 24,000 → H86 at 48,000), one of:
- `TO_TWO_LETTER`: not TWO_LETTER at 24,000, TWO_LETTER at 48,000;
- `ONE_LETTER_PERSISTS`: LEARNABLE but not TWO_LETTER at both;
- `NEW_ONE_LETTER`: NOT_LEARNABLE at 24,000, LEARNABLE but not TWO_LETTER at 48,000;
- `STILL_NONE`: NOT_LEARNABLE at both;
- `REGRESSED`: LEARNABLE at 24,000, NOT_LEARNABLE at 48,000.

## 3. Branch rules (mechanical; frozen before viewing)

Let k2_48(c) = number of TWO_LETTER runs of 5 in cell c at 48,000. **D3 is the primary cell.**

| Branch | Rule | Label |
|---|---|---|
| R1 | k2_48(D3) ≥ 4 | `TWO_LETTER_WITH_BUDGET_D3` |
| R2 | 2 ≤ k2_48(D3) ≤ 3 | `TWO_LETTER_PARTIAL_WITH_BUDGET_D3` |
| R3 | k2_48(D3) ≤ 1 | `ONE_LETTER_PERSISTS_D3` |

**Added flags:**

| Flag | Rule |
|---|---|
| `ONE_LETTER_PLATEAU` | a LEARNABLE run with acc_H < 0.80 at 48,000; run by run |
| `D5_2L_MAJORITY` / `D5_2L_NONE` | k2_48(D5) ≥ 4 / = 0 |
| `UNLOCALIZED_LEARNER` | a TWO_LETTER run not LOCALIZED or with query switch < 0.80; run by run |
| `QUERY_FREE_ROUTE` | `NONE` ≥ 0.40 in any run. **Integrity flag: stop and return to the owner** |
| `PATH_MISMATCH` | the first 48 checkpoints differ from H85; run by run |
| `DATA_OVERLAP` | as H85 (the same items, re-audited) |

**Claims not allowed:**
- R1 / R2 show two-letter retrieval at 48,000 in this variant, not "at any budget" and not on v3-DIST.
- R3 is "not at 48,000", not "impossible".
- A 24,000 vs 48,000 comparison is a within-run continuation only where there is no `PATH_MISMATCH`.
- Also not allowed: distance effect, H60 claims beyond H83, L30C, L04A, SF2 / SRx. **H52 stays closed.**

## 4. Next

Report. The next step is chosen on the recommendation under the standing permission, unless it is H52 entry, a new generator, oracle or task-semantics change, an integrity flag, or compute far above about 6 h.

## 5. Compute

| Stage | Estimate |
|---|---|
| Training: 10 runs × ≈ 64 min, 2 lanes | ≈ 5.3 h wall |
| Analysis: as H85, plus the path comparison | ≈ 30 min wall |
