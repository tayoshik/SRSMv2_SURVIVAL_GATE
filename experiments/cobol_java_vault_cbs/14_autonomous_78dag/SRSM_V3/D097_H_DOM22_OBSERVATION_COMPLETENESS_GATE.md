# D097 — 2026-10-07 — H-DOM22 Observation Completeness Gate

**Classification:** PRE-SCORING INTEGRITY CONTROL · NO CHANGE TO METRICS · NO CHANGE TO THRESHOLDS · NO CHANGE TO AXES · NO CHANGE TO CHAMPIONS · NO CHANGE TO OBSERVATIONS.

**Status when committed:** the 8 v2 export runs (D095) have completed on H_observation `97e7829357bb2b343f24c9299299986349a43d23`; no mandatory stop occurred. The gate has not been executed, and no H-DOM22 score exists. H-DOM22 = NOT_EVALUATED (nS = nT = nE = nI = 0, nB = 22).

## Gate

`h_dom22_observation_gate.py` is read-only and writes `H_DOM22_OBSERVATION_GATE.json`.

**Verdicts.** The gate emits only `OBSERVATIONS_READY_FOR_SCORING` (exit 0) or `BLOCK_SCORING` (exit 1). There is no warning-only state, and `run_h_dom22.py` is not invoked unless the verdict is READY. Every mandatory check below must pass.

### Presence

- S\* main and T\* main observations exist. A main observation consists of `classification`, `pairs` and `graph` jsonl files, plus `causal_check_main.json` and `provenance_main.json`.
- S\* and T\* each have memory runs 3/3, indices 0–2. Each memory run consists of `memory_runN.jsonl`, `causal_check_memory_runN.json` and `provenance_memory_runN.json`.

### Per-run checks

Applied to each of the 8 runs:
- the checkpoint file sha256 equals the frozen champion hash, and the header records the same hash;
- the exporter sha256 equals the manifest v2 hash `c3995c2a…`;
- launcher provenance is PASS, with 0 forbidden-tree modules, and every loaded module is under the isolated worktree;
- the exit code is 0, and the arguments match the run;
- the D095 header shows float64 and float32 PASS, 20 pairs, 0 failed pairs, and an ε multiplier of 64;
- the causal audit has 40/40 records passing (20 per dtype), and its summary equals the header;
- `nan_inf_count` = 0;
- every score is finite and inside [0, 1] (`score_not_safe`, `score_pos`, `score_neg`, `edge_score`).

### Separation

- Main files contain only semantic rows of their kind, and therefore no memory rows.
- Each memory file contains exactly one `memory` row, with the matching `run_index` and a positive integer `peak_rss_bytes`.
- Memory runs are T22 evidence only.

### Cross-model alignment

For classification, pairs and graph, S\* and T\* must have identical example ids, order and label/identity fields, and an identical single row schema. There is no re-sorting or realignment. A mismatch counts as an OBSERVATION_ALIGNMENT_FAILURE and blocks scoring.

### Repository consistency

All 8 runs must share a single HEAD, H_observation, as well as a single branch, exporter hash and launcher hash. A single HEAD also implies a single code manifest.

Committing D097 necessarily moves HEAD, so the gate does **not** require H_gate == H_observation. Instead it requires that:
- H_gate descends from H_observation (`git merge-base --is-ancestor`);
- `git diff --name-only H_observation H_gate` is a subset of exactly four canonical paths, with no wildcard or prefix matching and no fifth path:
  - `SRSM_V3/D097_H_DOM22_OBSERVATION_COMPLETENESS_GATE.md`
  - `SRSM_V3/h_dom22_observation_gate.py`
  - `SRSM_V3/test_h_dom22_observation_gate.py`
  - `SRSM_V3/H_DOM22/build_runtime_ledger.py`
- the exporter and launcher files at gate time still match their manifest hashes;
- `build_runtime_ledger.py` at gate time is byte-identical to its during-run sha256, `d8c32fce222aa22cdbc9a6c4bbf88c004cca3b162bdbb8b464bb0aefc10d11eb`, recorded at 2026-10-07T14:16:37Z. The gate result records both values, `runtime_ledger_script_hash_during_runs` and `runtime_ledger_script_hash_at_gate`.

### Runtime-ledger script (owner decision, 2026-10-07)

`build_runtime_ledger.py` is classified OPERATIONAL_PROVENANCE_ARTIFACT / NOT_SCIENTIFIC_SCORING_LOGIC. It is included in this pre-scoring commit because:
- it was prepared before observation completion;
- it was used only for operational runtime bookkeeping;
- it is not consumed by H-DOM22 scoring;
- its content remained unchanged throughout all eight runs;
- committing it preserves the exact operational tool used during the experiment.

Its output, `H_DOM22_RUNTIME_LEDGER.json`, is run-derived evidence. It is **not** part of this commit, and its presence in the H_observation → H_gate diff blocks scoring. It belongs to the later evidence commit and remains OPERATIONAL_ONLY there.

The tracked `H_DOM22_READINESS.json` was rewritten in the working tree by each exporter run, because each run calls the readiness checker. It is likewise excluded from this commit and from the allowlist.

### Integrity only

The gate never branches on any performance quantity: FAR, accuracy, ranking, coverage, latency, memory, or either model's score. Scores are read only to check that they are finite and inside [0, 1].

### Filesystem

There must be no unexpected files or directories under `H_DOM22/observations/`. That excludes dry-run artifacts, `*.INVALID` directories, backups and partial files.

## Tests

`test_h_dom22_observation_gate.py` runs 24 tests on synthetic fixtures (24/24 pass):
- Two valid fixtures return READY:
  - the baseline fixture, with 8/8 runs valid;
  - (A) all four allowlisted paths changed and the ledger script matching its recorded hash.
- Each of the following single faults returns BLOCK:
  - a missing memory run, or an unexpected file or directory;
  - a provenance violation, or a non-zero exit code;
  - a failed causal pair, or a failing causal header;
  - a NaN or out-of-range score;
  - a memory row in a main file, or a semantic row in a memory file;
  - an order mismatch or a label mismatch between models;
  - a HEAD or branch change between runs;
  - a checkpoint hash mismatch, the v1 exporter hash, or a mismatched header exporter hash;
  - a gate HEAD that does not descend from the observation HEAD, a non-D097 file changed since the observation HEAD, or an edited launcher;
  - (B) a fifth changed path, (C) the runtime-ledger JSON in the gate commit, or (D) a ledger-script hash different from the recorded value.
- One constant test pins the exact four-path allowlist and the recorded ledger-script hash.

The earlier dry run of a draft gate during the exports (STOP, 5/20) was a validator self-check. Its output was deleted. It is not an H-DOM22 observation, model result or axis score.

## Ordering

1. All 8 exports complete.
2. This gate and its tests are committed.
3. The gate is executed.
4. Only on READY: verify the `run_h_dom22.py` hash against the manifest, then run it unchanged.
