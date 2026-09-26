# IR22 Repository Safety Check

Per Section 1 of the "22-Layer IR Boundary-Centric DOE" instruction, run
before any IR22 work began.

## Original repository (must not be modified)

```
path: C:\Project\SRSMv2 / /mnt/c/Project/SRSMv2
git status: NOT A GIT REPOSITORY (no .git directory found) - this has
            been true since the start of this trial; the original repo
            has never been under git version control in this
            environment, so "git status" is not the applicable safety
            check here.
verification method used instead: directory listing diff against the
            trial repo confirms they are DISTINCT directories - the
            trial repo contains extra marker files
            (ORIGINAL_REPOSITORY_DO_NOT_TOUCH.txt, TRIAL_REPOSITORY.txt,
            trial_initial_git_head.txt, trial_initial_git_status.txt,
            experiments/) that do not exist in the original repo,
            confirming no accidental merge/copy has occurred.
timestamp: 2026-09-27T23:17:28Z (trial repo's HEAD commit timestamp,
           taken as the check timestamp since the original repo has no
           git timestamp to record)
```

No write operation has ever been directed at `/mnt/c/Project/SRSMv2` in
this trial (verified by reviewing this session's own command history -
every `Write`/`Edit`/training-script/checkpoint path used
`/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/...` exclusively). This IR22
work will maintain that discipline.

## Experimental repository

```
path: C:\Project\SRSMv2_COBOL_JAVA_TRIAL\experiments\cobol_java_vault_cbs
branch: experiment/cobol-java-78dag-autonomous
HEAD: c60e39705a29569feaf5636873aa61f9455e7d96
dirty state: yes - working tree has both real, expected changes (the
             IR22 work about to be added, plus in-progress N28 training
             checkpoint updates) AND a body of pre-existing, unrelated
             noise unrelated to this session's work:
  - ~15 files under 02_inventory/ and 10_reports/ (bootstrap_step_b2/b3/
    b_*) show large but EQUAL insertion/deletion counts (e.g.
    source_manifest.csv: 6241+/6241-) - confirmed by inspection to be
    CRLF/LF line-ending normalization noise, not content changes; not
    introduced by this session, not touched by this session.
  - a handful of untracked files under 05_srsm_output/.../run/ with
    garbled filenames containing literal fragments like
    format("%05d", - pre-existing debris from much earlier (Step B2)
    free-generation runs, predating this session; not investigated or
    touched, flagged for the record only.
timestamp: 2026-09-27T23:17:28Z
```

## Existing 78-node DAG stability

Per Section 2, the existing DAG (`DAG.yaml`, `NODE_LEDGER.jsonl`,
`RUN_STATE.json`) is NOT renumbered, NOT replaced, and no existing node
ID is reused. IR22 is a pure overlay under
`14_autonomous_78dag/IR22/`, the canonical existing autonomous workspace
(discovered directly, matching the instruction's fallback rule to use
the actual location if it differs from the suggested one - it did not
differ here). All 79 existing nodes (N01-N78 plus N24B) remain
addressable and unrenamed; N19-N28 will be MAPPED onto IR22 layers as
additional metadata (Section 32), never renumbered or redefined again
beyond what D010 already did.
