# D092 — 2026-10-06 — DOE-3R frozen resume via isolated worktree + immutable frozen input

Standalone decision record. The primary `DECISION_LOG.md` carries unrelated uncommitted X22 changes, so this record is not appended to it; reconciliation into the main log will be a separate, audited change.

## Decision

Complete DOE-3R in an **isolated git worktree**, with the corpus supplied **explicitly from immutable frozen input** materialized from git.

| Item | Value |
|---|---|
| Source repository | `C:\Project\SRSMv2_COBOL_JAVA_TRIAL` (primary working tree; must remain untouched) |
| Isolated worktree | `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN` |
| Branch | `experiment/doe3r-frozen-resume` |
| Base commit | `da6a8ef` (H-DOM22 F) |
| Checkout line endings | LF (`git -c core.autocrlf=false worktree add`); no repository configuration was changed |

## Reason

- **Keep the X22 work intact.** This avoids any modification, stash or revert of the unrelated, uncommitted X22 work in the primary working tree.
- **Train on the exact frozen corpus.** The remaining DOE-3R cells must train on the exact 2688-row corpus frozen by DOE-3R (N28 sha256 `a8e6adfe…`), not on the drifted 2709-row working-tree corpus.

## Rejected alternatives

1. Temporarily restore the frozen corpus in the primary working tree.
2. Stash the X22 changes.
3. Use the current 2709-row corpus.
4. Substitute checkpoints (bootstrap_step_*, X22 variants, N29-SAFE-01).

## Primary working tree baseline (to be re-verified at the end)

- `git status --short`: 42 entries.
- `git diff --stat`: 17 files changed, 1762 insertions(+), 1315 deletions(-).
- sha256 of `git diff`: `db5fc132d6e58bd55756386e62c987ceba32a8440147821be873db9647ee4d87`.

## Pre-resume facts (read-only inspection, 2026-10-06)

| Cell | Checkpoint state | Last write | Disposition |
|---|---|---|---|
| SRSM_FIXED_SOFTMAX_k16 | epoch 5, next_i 0 | 2026-09-30 09:09 | COMPLETE: reuse after integrity audit |
| SRSM_FIXED_SOFTMAX_k32 | epoch 5, next_i 0 | 2026-09-30 12:32 | COMPLETE: reuse after integrity audit |
| SRSM_FIXED_SOFTMAXFREE_k16 | epoch 5, next_i 0 | 2026-09-30 20:18 | COMPLETE: reuse after integrity audit |
| SRSM_FIXED_SOFTMAXFREE_k32 | epoch 2, next_i 0 | 2026-09-30 23:05 | CHECKPOINT_PARTIAL: **DO_NOT_RESUME, start fresh** |
| TRANSFORMER_CONTROL_k16 | none | — | NEVER_RUN: run fresh |
| TRANSFORMER_CONTROL_k32 | none | — | NEVER_RUN: run fresh |

- **When the working tree drifted.** The working-tree FACT_GRAPH corpus was last written on 2026-10-01 07:30, after every existing DOE-3R checkpoint write.
- **What the checkpoints do not record.** The original runner stores no dataset, split, tokenizer or config hash in its checkpoints, so provenance of the completed cells is **timing-attested only**.
- **Integrity audit for completed cells.** Each completed checkpoint is re-evaluated on the frozen validation split by the frozen-input runner. The cell is reused only if the re-evaluated validation confusion matrix equals the one stored by the original run. If it differs, the cell is classified INTEGRITY_MISMATCH and retrained fresh.
- **Why the partial cell starts fresh.** Its checkpoint cannot be shown to match the dataset, split, tokenizer and config hashes (none are recorded), so the resume rule's "all fields match" condition cannot be established.

## Scientific consequence

- H-DOM22 remains **NOT_EVALUATED / BLOCK_RUN / CHAMPIONS_NOT_FROZEN** (nS = nT = nE = nI = 0, nB = 22) until S\* and T\* are frozen. Resuming DOE-3R does not change those counts.
- After the champions are frozen, the H-DOM22 readiness is re-evaluated, and this operation stops. The 22-axis evaluation is **not** launched here.
- Six axes remain blocked regardless (T06, T09, T10 data absent; T12 design; T18, T20 oracle absent). H-DOM22 is a one-sided falsification test: its possible outcomes are FALSIFIED or NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS, never "Transformer dominance proven".
- Full 22-axis coverage, if wanted, belongs to a new preregistered study **H-DOM22-R2**. H-DOM22 is not redesigned.

## Test-result hygiene

- The original runner stored test-split metrics for the three completed cells (primary working tree, untracked `DOE3R_screening_result.json`). They are not read, parsed, printed or aggregated by any tool in this operation.
- New cells' test metrics are written to sealed files that no selection tool reads.

## Champion-selection caveat

The validation-only selection rule (H_DOM22_PREREG) was written after validation metrics of three SRSM cells were visible. Its status is therefore:
- **PARTIALLY_POST_HOC_WITH_RESPECT_TO_SRSM_VALIDATION**
- **PRE_RESULT_WITH_RESPECT_TO_TRANSFORMER** (and to SRSM_FIXED_SOFTMAXFREE_k32, whose result does not yet exist)

The rule is frozen in `DOE3R_CHAMPION_SELECTION_FREEZE.json` and committed (G3) before any Transformer or SOFTMAXFREE_k32 validation result exists. After that commit, no rule, metric or tie-break change is permitted.

## Commit plan on `experiment/doe3r-frozen-resume`

| Commit | Content |
|---|---|
| G1 | this decision record |
| G2 | explicit frozen-input runner, hash guards, frozen-input materialization, pre-resume cell status and audit |
| G3 | champion-selection freeze |
| G4 | DOE-3R completed run metadata |
| G5 | frozen S\*/T\* declaration |
| G6 | H-DOM22 readiness transition |

Checkpoints are not committed (project policy leaves them untracked); their paths and hashes are recorded.
