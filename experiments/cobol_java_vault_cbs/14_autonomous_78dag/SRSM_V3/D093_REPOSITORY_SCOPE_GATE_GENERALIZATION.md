# D093 — 2026-10-07 — Repository Scope Gate Generalization

Standalone decision record (the primary `DECISION_LOG.md` carries unrelated uncommitted X22 changes). This is a change to readiness-gate semantics, not a bug fix, and therefore gets its own decision ID. Branch `experiment/doe3r-frozen-resume`, isolated worktree `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN`.

## Previous rule

`check_h_dom22_readiness.py` passed `repository_scope` only if the repository root's basename equalled `SRSMv2_COBOL_JAVA_TRIAL` (and was not `SRSMv2`).

## Problem

The rule rejected a valid isolated git worktree of the same trial repository. That worktree was created specifically (D092) to protect the unrelated X22 changes in the primary working tree. The rule tested a directory **name**, not repository **identity**. It would also have accepted any directory that merely carried that name.

## Decision

Replace basename equality with repository-identity and provenance checks. `repository_scope` passes only if **all** of the following hold:

1. **Inside a git work tree.** The directory is inside a git work tree (`git rev-parse --show-toplevel` succeeds), and that top-level directory is the root the evaluation code belongs to.
2. **Not the forbidden repository.** Neither the work-tree root nor the common git directory (`git rev-parse --git-common-dir`) is, or lies inside, the forbidden original repository `C:\Project\SRSMv2`.
3. **Trial lineage.** HEAD descends from both lineage anchors:
   - `5e79ff948487d20210238fbcc37c0c07a964f4d2`, the trial repository's root commit;
   - `c436f631ec5ec31be23cc6097439c4720ad618e6`, H-DOM22 commit A (preregistration).
   The check uses `git merge-base --is-ancestor`, which rejects copies, unrelated repositories and worktrees of a different lineage.
4. **Expected project markers exist:** `tokenizer_utils.py`, `experiments/cobol_java_vault_cbs/11_tools/n29_doe3r_screening.py`, and `experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_SRSM_RESIDUAL/01_DATASET_FREEZE/DOE3R_dataset_freeze_manifest.json`.
5. **Expected SRSM_V3 tree.** `<root>/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3` exists, contains `H_DOM22_PREREG.json`, and is the directory the running checker lives in.
6. **Provenance recorded.** The work-tree root, common git dir, HEAD commit and branch are written into `H_DOM22_READINESS.json`.

## Required test cases

`test_h_dom22_repository_scope.py`:

| Case | Repository | Expected |
|---|---|---|
| A | canonical `SRSMv2_COBOL_JAVA_TRIAL` | PASS |
| B | isolated `SRSMv2_COBOL_JAVA_DOE3R_FROZEN` worktree | PASS |
| C | original `C:\Project\SRSMv2` | FAIL |
| D | arbitrary unrelated git repository | FAIL |
| E | directory copied with the markers but not a git repository | FAIL |
| F | git repository (and a worktree of it) with the markers but foreign lineage | FAIL |

## Scientific effect

None. Model, dataset, split, tokenizer, thresholds, champion selection, S\*/T\*, metrics and per-axis gates are all unchanged. Only `check_h_dom22_readiness.py` changes, and a new test file is added. The H-DOM22 code manifest is regenerated under this decision. The preregistration and thresholds keep their hashes.

## Safety effect

Strengthened:
- Valid isolated worktrees are supported.
- The original `SRSMv2` repository stays prohibited.
- Name-only spoofing is no longer possible, because a directory renamed to `SRSMv2_COBOL_JAVA_TRIAL` without trial lineage now fails.

## H-DOM22 effect

- Readiness may move from BLOCK_RUN to READY_TO_RUN **only** after the updated checker and the regenerated, committed code manifest pass every check.
- After that transition this operation stops. The H-DOM22 evaluation is started in a separate turn and commit.
- Per-axis gates remain separate. T06, T09, T10 (data absent), T12 (design) and T18, T20 (oracle absent) stay BLOCKED, so at most 16 axes run.
- The decision rule is unchanged: H-DOM22 can end FALSIFIED or NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS, never "Transformer universal dominance".
