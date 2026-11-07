# H82 transition check on the two H81 flagged runs: card (FROZEN before any H82 run)

**Trigger.** H81 `85344e8` gave C1 with `UNLOCALIZED_LEARNER` on D3 s6 (far AUC 0.744, PARTIAL, query switch 0.496) and D5 s8 (0.747, LOCALIZED, query switch 0.536). Both were still rising at 24,000. Owner decision 2026-11-07: Claude may choose the recommended step, which is H82 and then an H60 OFF control.

**Objective.** Determine whether the two flagged runs become fully learned when training continues past 24,000 updates (transition), or stay partly learned without localization or query switching (a possible non-localized route).

**Freeze.** Committed before any H82 code or run. Not edited after results; dated addenda only.

**What H82 cannot change.** H81's counts at 24,000 stay as frozen: C1, D3 4 / 5 LEARNABLE, 3 / 5 fully learned. H82 only describes what those two runs do afterwards.

## 1. Design

| Item | Value |
|---|---|
| Runs | 2: D3 s6 and D5 s8 |
| Budget | **36,000 updates** (H81: 24,000) |
| Trainer | `ld_h68.py` code, unchanged, through `ld_h81.py` unchanged; `ld_h82.py` sets only `STEPS` and the results folder |
| Data, seeds, recipe | as H81: the same fresh training items (`MTv3d-train-<cell>-H81-d<seed>`), the same init and order seeds, H60 ON × BASE, T_GLOBAL |
| Evaluation | as H81: dev, DIAG and query-shuffle seed unchanged; `h74_analysis.analyse` |

**Rerun, not resume.** The trainer saves only the final checkpoint, so each run restarts from update 0. Runs have been exactly deterministic (H66). The analysis compares the first 48 checkpoints with the H81 curve and reports the largest far-AUC difference. If a run does not repeat, pairing is lost for that run and this is disclosed; the outcome rule still applies to the rerun.

**No further extension** past 36,000, whatever the curves show. Run failure rule as H81.

## 2. Outcome rule per run (at update 36,000; frozen)

| Outcome | Rule |
|---|---|
| `RESOLVED` | LEARNABLE, localization class LOCALIZED, and query-switch main accuracy ≥ 0.80 |
| `PERSISTENT_PARTIAL` | LEARNABLE, but not LOCALIZED or query switch < 0.80 |
| `REGRESSED` | not LEARNABLE |

## 3. Branch rule (frozen)

| Branch | Rule | Label | Next |
|---|---|---|---|
| T1 | both `RESOLVED` | `FLAGS_TRANSITIONAL` | H60 OFF control (separate card), chosen under the owner's standing permission |
| T2 | exactly one `RESOLVED` | `FLAG_MIXED` | stop for the owner (open shortcut question on the other run) |
| T3 | none `RESOLVED` | `FLAGS_PERSIST` | stop for the owner (shortcut audit before any further regime work) |

**Claims not allowed.** T1 does not make the H81 24,000-update count "fully learned 4 / 5"; it shows that these two runs were mid-transition. As before: no distance effect, no H60 necessity, no updates-vs-repetition claim, no mechanism, nothing on L30C, L04A or SF2 / SRx. H52 stays closed.

## 4. Compute

| Stage | Estimate |
|---|---|
| Training: 2 runs in parallel, 2 lanes, ≈ 50 min each | ≈ 50 min wall |
| Analysis | ≈ 5 min wall |
