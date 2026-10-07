# D096 — 2026-10-07 — Shared Git Metadata Corruption and Recovery

**Classification:** OPERATIONAL INCIDENT · NO SCIENTIFIC IMPACT · NO MODEL IMPACT.

**Recovery:** approved by the owner on 2026-10-07.

## Cause

While running the D095 unit tests, the WSL test script exported `GIT_DIR` (set to the isolated worktree's gitdir) and `GIT_WORK_TREE` for the whole loop. `test_h_dom22_repository_scope.py` builds temporary repositories with `git -C <tmp> init / add / commit / worktree add`. Because the environment variables override `-C`, those operations hit the real repository instead of the temporary directories.

## Effect

1. **Primary config.** `git init` reinitialised the shared repository and added `core.worktree = /mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN` to `C:\Project\SRSMv2_COBOL_JAVA_TRIAL\.git\config`. Normal git in the primary tree then failed with `Invalid path '/mnt/c'`.
2. **Empty directory.** An empty `.git/branches/` was created.
3. **Foreign test commit.** Test F made commit `a2ecd0ae4cfc3d9ee06f3cc0ae488003f4136158` (author `h-dom22-test <h-dom22-test@invalid>`, message "markers but foreign lineage", tree `24156f6a…`, parent `fc8830d0…`) on `experiment/doe3r-frozen-resume`. Its `git add -A` staged:
   - the uncommitted D095 edits;
   - the six untracked DOE-3R checkpoints;
   - several untracked `.java` files.

   This commit is not part of the experiment record.

## Impact

- **Scientific impact: NONE.** No H-DOM22 observation existed. H-DOM22 remains NOT_EVALUATED (nB = 22). No data from this incident enters any H-DOM22 result.
- **Model impact: NONE.** The checkpoint files were only staged, never modified. Re-verified after recovery: S\* `56a86c27…`, T\* `efb9ae28…`, both matching `H_DOM22_CHAMPIONS.json`.
- **Primary working-tree impact: NONE.** The primary branch ref, primary index (last modified 2026-10-06) and working files were not touched. Verified after recovery: HEAD `da6a8ef6…`; 42 status entries, identical to the pre-H-DOM22 snapshot; `git diff` sha256 `db5fc132d6e58bd55756386e62c987ceba32a8440147821be873db9647ee4d87`.

## Recovery

1. **Config.** Confirmed via `git config --file <primary>/.git/config --get-all core.worktree` that the only value was the stray one. Removed it with `--unset-all` and confirmed that nothing remains. No other config entry was changed.
2. **Empty directory.** Confirmed `.git/branches/` was empty, then removed it.
3. **Primary integrity.** Re-verified the primary tree, with the values given under Impact.
4. **Isolated branch.** Confirmed the isolated HEAD was `a2ecd0a…`, then ran `git reset --mixed fc8830d` in the isolated worktree only. Result: HEAD and index at `fc8830d`, working files kept, checkpoints untracked again, D095 edits still on disk.
5. **Residue.** The objects of `a2ecd0a` remain unreachable in the shared object store, apart from the reflog. They are left for normal git garbage collection; no `gc` or `prune` was run.

## Kill rule (standing from now on)

- `GIT_DIR` / `GIT_WORK_TREE` are passed only to the environment of a launcher, readiness or exporter subprocess. Examples: `env = os.environ.copy(); env["GIT_DIR"] = …; subprocess.run(..., env=env)`, or a per-command prefix such as `GIT_DIR=… python check_h_dom22_readiness.py`.
- They are never exported in a parent shell, a test harness, or any process that runs git-creating tests.
- The D094 launcher already sets them only inside its own process, for itself and its children. The test script was changed so that `test_h_dom22_repository_scope.py` and the other suites run with a clean environment.
