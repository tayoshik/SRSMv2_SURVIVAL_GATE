# D094 — 2026-10-07 — H-DOM22 Isolated Import-Provenance Binding

Standalone decision record, branch `experiment/doe3r-frozen-resume`.

**Classification:** EXECUTION_ENVIRONMENT_HARDENING · NO_CHANGE_TO_EXPERIMENTAL_HYPOTHESIS · NO_CHANGE_TO_METRICS · NO_CHANGE_TO_THRESHOLDS · NO_CHANGE_TO_CHAMPIONS · NO_CHANGE_TO_FROZEN_EXPORTER.

## Problem

`h_dom22_export_observations.py` (frozen) imports the DOE-3R `n29_*` modules. At import time those modules insert `/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL` at the front of `sys.path`. Without intervention, root-level project modules such as `config_presets` would therefore be loaded from the primary X22 working tree, not from the isolated worktree. Their content is currently identical, but the provenance would be unverifiable.

Separately, WSL git cannot resolve this worktree's Windows-style `.git` pointer.

## Decision

Add a separate launcher, `h_dom22_launch_export.py`, whose only responsibilities are:

1. Set `GIT_DIR=/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/.git/worktrees/SRSMv2_COBOL_JAVA_DOE3R_FROZEN` and `GIT_WORK_TREE=/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN`.
2. Bind imports to the isolated worktree: insertions of the primary root into `sys.path` are rewritten to the isolated root. The interpreter environment (`venv_bootstrap`, gitignored) is excluded.
3. Execute the frozen exporter **unchanged** via `runpy.run_path`, after verifying that its sha256 equals the code-manifest entry.
4. Audit every project-owned module in `sys.modules` that has a physical file (path under any `SRSMv2_COBOL_JAVA*` root, venv excluded), recording module name, canonical path and sha256.
5. If any such module resolves under the primary working tree, report `IMPORT_PROVENANCE_VIOLATION`: the run's observation directory is renamed `*.INVALID`, so no scored result can use it, and the launcher exits non-zero.

Each exporter invocation writes a per-run provenance record next to its observations. These are aggregated into `SRSM_V3/H_DOM22_IMPORT_PROVENANCE.json` before any scoring.

## What does not change

The frozen exporter, metric engine, driver, thresholds, axis definitions, preregistration, champions, dataset, split and readiness rule all keep their committed hashes. The code manifest gains only the launcher and its test file.

## Execution policy

- **Sequential execution.** S\* and T\* are run one after the other, never in parallel (D092 OOM). The order is S\* full export, then T\* full export, then 3 memory runs each, alternating S, T, S, T, S, T.
- **Output capture.** Each run's stdout and stderr go to a file inside WSL, so a closed tool pipe cannot terminate the run.
- **Runtime failures** (OOM, NaN/Inf, silent exit, provenance violation, hash mismatch, observation corruption) stop the affected run. They are not scored as model performance.

## Reproducibility statement

The champions are identified by checkpoint sha256, frozen-data provenance and the recorded training trajectory. DOE-3R checkpoint resumes did not preserve RNG state, so no bitwise-replay claim is made for champion training.
