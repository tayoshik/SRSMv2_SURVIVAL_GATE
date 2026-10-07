# H-DOM22 readiness transition — 2026-10-07

The checker (`check_h_dom22_readiness.py`, hash as in `H_DOM22_CODE_MANIFEST.json`) was run unmodified in the isolated worktree `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN`, branch `experiment/doe3r-frozen-resume`.

## History

| | Commit D (primary worktree) | G6 (isolated, pre-D093) | **After D093** |
|---|---|---|---|
| Verdict | BLOCK_RUN | BLOCK_RUN | **READY_TO_RUN** |
| Primary reason | CHAMPIONS_NOT_FROZEN | repository_scope (basename rule) | none |
| Checks / passing / blockers | 28 / 24 / 4 | 35 / 34 / 1 | **36 / 36 / 0** |
| DOE-3R cells complete | 3/6 | 6/6 | 6/6 |
| Champions | absent | S\* = SRSM_FIXED_SOFTMAXFREE_k16, T\* = TRANSFORMER_CONTROL_k16 | unchanged |
| Corpus drift | drifted | not drifted | not drifted |

There are 36 checks rather than 35 because D093 added `test_h_dom22_repository_scope.py` to the frozen code manifest, and every manifest file has its own hash check.

## D093 change (gate semantics only)

- **What changed.** `repository_scope` now verifies repository identity and provenance instead of a directory name:
  - a git work tree that is the evaluation root;
  - neither the root nor the common git dir inside `C:\Project\SRSMv2`;
  - HEAD descending from the trial root commit `5e79ff94…` and from H-DOM22 commit A `c436f631…`;
  - the project markers and the `SRSM_V3` tree present.
- **Provenance recorded** in `H_DOM22_READINESS.json → repository_provenance`:

| Field | Value |
|---|---|
| root | `C:/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN` |
| common git dir | `C:/Project/SRSMv2_COBOL_JAVA_TRIAL/.git` |
| HEAD | `dc69888a63b6c900464f3f342799c222afbaf76b` |
| branch | `experiment/doe3r-frozen-resume` |

- **Tests.** In `test_h_dom22_repository_scope.py`, A (canonical) and B (isolated worktree) pass. C (original SRSMv2), D (unrelated repository), E (copied markers without git, even under the canonical name) and F (foreign-lineage repository and its worktree, even under the canonical name) fail. The 14 metric tests are unchanged and pass.
- **Re-frozen manifest.**
  - Previous manifest sha256: `0dc5bddd…`.
  - The only changed hash is the checker's (`fbb6605e…` → `7d3c4bdb…`), plus the new test file.
  - Prereg and thresholds hashes are unchanged.

## Global versus per-axis admission

- **Global (model admission):** READY_TO_RUN.
- **Per axis:**
  - T06, T09, T10: BLOCKED_DATA_ABSENT
  - T12: BLOCKED_DESIGN
  - T18, T20: BLOCKED_ORACLE
  - T05: LOW_N (8 pairs), expected to be INCONCLUSIVE
- At most **16 axes** will be executed.

## Known operational prerequisite for the evaluation step

- **The problem.** The worktree's `.git` pointer is a Windows path written by Windows git. Git inside WSL therefore cannot resolve this worktree on its own, and the torch exporter runs in WSL. From WSL, `repository_scope` fails closed (correct) and frozen-blob reads fail.
- **Verified workaround (no file changes).** Run the WSL exporter with:
  - `GIT_DIR=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/.git/worktrees/SRSMv2_COBOL_JAVA_DOE3R_FROZEN`
  - `GIT_WORK_TREE=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN`
- **Result.** With these set, WSL git resolves the top-level, common dir, branch, blobs and lineage correctly.

## H-DOM22 scientific status (unchanged)

- H-DOM22 = **NOT_EVALUATED**; nS = nT = nE = nI = 0, nB = 22. `H_DOM22_RESULTS.*` were not regenerated.
- **Stopped here.** No observation was exported and no axis was scored. The evaluation starts in a separate turn and commit.
- The decision rule is unchanged: any qualifying SRSM_WIN means FALSIFIED. Otherwise the outcome is NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS. "Transformer universal dominance" cannot be established by this study.
- The S\*/T\* validation values are champion-selection evidence only, not H-DOM22 evidence.
