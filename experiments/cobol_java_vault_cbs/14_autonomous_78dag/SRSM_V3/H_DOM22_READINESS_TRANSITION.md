# H-DOM22 readiness transition (G6) — 2026-10-07

Checker run unmodified (`check_h_dom22_readiness.py`, sha256 as in `H_DOM22_CODE_MANIFEST.json`) in the isolated worktree `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN`, branch `experiment/doe3r-frozen-resume`.

## Before and after

|  | Before (commit D, primary worktree) | After (G6, isolated worktree) |
|---|---|---|
| Verdict | BLOCK_RUN | **BLOCK_RUN** |
| Primary reason | CHAMPIONS_NOT_FROZEN | none (champion gate resolved) |
| Checks / passing / blockers | 28 / 24 / 4 | 35 / 34 / 1 |
| DOE-3R cells complete | 3/6 | 6/6 |
| Champion manifest | absent | present: S\* = SRSM_FIXED_SOFTMAXFREE_k16, T\* = TRANSFORMER_CONTROL_k16 (hash-verified, validation-only selection reproduced by the checker) |
| Corpus drift | drifted (working tree 2709 rows) | not drifted (worktree holds the frozen 2688-row corpus) |

## Remaining global blocker

The only remaining blocker is **`repository_scope`**.

- The checker requires the repository root directory to be named `SRSMv2_COBOL_JAVA_TRIAL`.
- The isolated worktree is the same git repository checked out at `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN`, so it fails this name test by construction.
- The intent of the check, never operating in the forbidden repository `C:\Project\SRSMv2`, is satisfied: the root is not `SRSMv2`. But the frozen implementation tests the directory name, not repository identity.

Per instruction, the checker was **not** overridden or edited; it is part of the hash-frozen evaluation code. Resolving this requires a decision by the owner:
- (a) amend the check under a new decision record, regenerating `H_DOM22_CODE_MANIFEST.json` before any evaluation; or
- (b) run H-DOM22 from a directory named `SRSMv2_COBOL_JAVA_TRIAL` that contains this branch's state, without touching the X22 primary working tree.

Neither was done here.

## Per-axis admission (separate from global model admission)

These axes stay blocked regardless of the champions, with the reasons unchanged from the audited artifacts:
- T06, T09, T10: BLOCKED_DATA_ABSENT
- T12: BLOCKED_DESIGN
- T18, T20: BLOCKED_ORACLE

T05 remains LOW_N (8 pairs). At most 16 axes are scorable (T05 is expected to be INCONCLUSIVE).

## H-DOM22 scientific status (unchanged)

- H-DOM22 = **NOT_EVALUATED**; nS = nT = nE = nI = 0, nB = 22. `H_DOM22_RESULTS.*` were not regenerated.
- The 22-axis evaluation was **not** launched.
- H-DOM22 is a one-sided falsification test: its possible outcomes are FALSIFIED or NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS, never "Transformer dominance proven".
