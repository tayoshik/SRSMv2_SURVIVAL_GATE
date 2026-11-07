# H82 transition check on the two H81 flagged runs: frozen verdict

**Date:** 2026-11-07.

**Provenance:**
- card `5242cf9`; wrapper, analysis and driver `1d83660`; `ld_h68.py`, `ld_h81.py` and `h74_analysis.py` unchanged; 2 / 2 runs exit 0, none repeated;
- results `GEN4/RESULTS_H82/H82_ANALYSIS.json`, checkpoints hashed in `RESULTS_H82/PT_SHA256.json`;
- training-item fingerprints equal the H81 ones (asserted);
- test splits fingerprinted, not evaluated.

**Pairing.** Both reruns repeat their H81 path exactly for the first 24,000 updates. The largest far-AUC difference over 48 checkpoints is 0.0.

## Verdict

**Branch: T2, `FLAG_MIXED`.** One flagged run resolves and one does not.

| Run | Outcome at 36,000 | Far AUC | Localization | a / b / s | Query switch | Near AUC |
|---|---|---|---|---|---|---|
| D5 s8 | **`RESOLVED`** | 0.994 | LOCALIZED | 0.913 / 0.193 / 0.913 | 0.922 | 0.996 |
| D3 s6 | **`PERSISTENT_PARTIAL`** | 0.787 | PARTIAL | 0.482 / 0.241 / 0.482 | 0.532 | 0.517 |

H81's counts at 24,000 are unchanged: C1, D3 4 / 5 LEARNABLE and 3 / 5 fully learned.

## Trajectories past 24,000 (secondary)

| Update | 24k | 26k | 28k | 30k | 32k | 34k | 36k |
|---|---|---|---|---|---|---|---|
| D5 s8 far AUC | 0.747 | 0.961 | 0.975 | 0.984 | 0.992 | 0.994 | 0.994 |
| D3 s6 far AUC | 0.744 | 0.757 | 0.786 | 0.789 | 0.780 | 0.789 | 0.787 |
| D3 s6 near AUC | 0.483 | 0.489 | 0.489 | 0.502 | 0.496 | 0.503 | 0.517 |
| D3 s6 train aux loss | 1.19 | 1.49 | 1.19 | 1.21 | 1.54 | 1.15 | 1.21 |

- **D5 s8 was mid-transition.** It completed by about 26,000, with near and far together and the aux loss going to about 0.
- **D3 s6 sits on a stable partial plateau.** Far AUC has been flat at about 0.79 from 28,000 to 36,000. The aux loss has not fallen and near stays at chance. The run reads the target band partly with the main head, and the aux head picks the evidence slot on about half of the target items (a = 0.48 against b = 0.24). It follows a switched query on 53 % of items (chance 33 %).

**Reading (post hoc).** D3 s6 is not a run caught mid-transition. It looks like a different, partial solution that has held for at least 8,000 updates. Whether it is a shortcut is open:
- The gate rules out the tested probe families (largest gate AUC 0.51).
- The run is above chance on query switch and on Δ, so it is not query-free.
- It may solve some target slots and not others, or use a heuristic the gate does not cover.

This is not resolved here, and the flag stays open.

## What this shows and does not show

**Shows:** one of the two H81 flags (D5 s8) was a late transition. The other (D3 s6) is a persistent partial, not-localized learner in the fresh-seed D3 set.

**Does not show:**
- what D3 s6 computes;
- whether it is a shortcut;
- any change to H81's frozen counts.

None of the claims barred by the H81 card are allowed here either. H52 stays closed.

## Disclosures

1. **Compute.** Training took 49 min, both runs in parallel (estimate 50). Analysis took about 4 min. Maximum lane memory 755 MB; no OOM.
2. **The reading is post hoc** and does not change the branch.

## Next

**Stop for the owner.** Card §3 sends T2 to the owner because of the open shortcut question on D3 s6. The H60 OFF control (H83) is drafted but **not frozen or run**. **Not entered:** H52, SFx comparison, H62, FAM5, 22-level, H75, H77, H80, H83, any further budget.
