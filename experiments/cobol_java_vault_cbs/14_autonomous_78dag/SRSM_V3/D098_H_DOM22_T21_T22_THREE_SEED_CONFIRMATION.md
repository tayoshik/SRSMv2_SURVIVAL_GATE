# D098 — 2026-10-08 — H-DOM22 T21/T22 Three-Seed Confirmation (preregistration)

**Classification:** PREREGISTERED CONFIRMATION OF EXISTING SCREENING CANDIDATES · NO NEW CHAMPION SELECTION · NO CHANGE TO METRICS, THRESHOLDS, AXES, HOLM POLICY OR WIN RULE.

**Status when committed (C1):**
- No training run for seed 20260928 or 20260929 has started.
- No confirmation observation exists.
- Phase 1 is final and preserved.

## Phase-1 result (preserved, unchanged)

- **Decision:** H-DOM22 = NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS (nS 0, nT 0, nE 0, nI 16, nB 6, sum 22). Recorded at H5 `152692f` and H6 `0b221cd`.
- **Snapshots** (content-identical to H5, enforced by the confirmation gate through git object equality):
  - `H_DOM22_PHASE1_RESULTS.json`
  - `H_DOM22_PHASE1_RESULTS.csv`
  - `H_DOM22_PHASE1/T01…T22/`
- **Phase-1 report:** `H_DOM22_FINAL_REPORT.md` stays the Phase-1 report. The revised report will be written to `H_DOM22_FINAL_REPORT_R2.md`.

## Purpose and eligible axes

The purpose is to determine whether the Phase-1 screening candidates replicate under the preregistered three-seed requirement. It is **not** to look for new wins.

**Eligible axes: T21 (latency) and T22 (peak memory) only.** These are the only axes that passed the screening bar on seed 20260927, both in the Transformer direction. The other 14 executable axes and the 6 blocked axes are not re-adjudicated.

## Frozen rule (verbatim, `H_DOM22_PREREG.json → statistics`)

- **win_rule:** "SRSM_WIN iff Holm-adjusted lower confidence bound of Delta_i > delta_i AND the sign and margin replicate in the multi-seed confirmation; TRANSFORMER_WIN iff Holm-adjusted upper bound < -delta_i AND replicates"
- **seed_policy:** "DOE-3R provides one seed per cell. Any axis that passes the margin+Holm bar on the screening seed requires confirmation with S* and T* retrained under the identical protocol at seeds 20260928 and 20260929 (3 seeds total); the axis is a WIN only if all three seeds give Delta_i > delta_i (D069 Phase 6). Deterministic frozen evaluation is not repeated except for runtime variance (T21/T22)."
- **inconclusive_rule:** "INCONCLUSIVE otherwise, or if the axis has fewer than its preregistered minimum units, or if replication fails / is not run"

**Frozen implementation** (`run_h_dom22.py`, sha `1de07d6a…`, unchanged):
- The screening classification uses seed 20260927 only, with Holm across the same m = 15 axes and the same bootstrap.
- For a screening candidate in the Transformer direction, each of seeds 20260928 and 20260929 must give a **point estimate** Δ < −δ. The point estimate comes from the same `compute_axes`.
- `replicated = all(...)`. TRANSFORMER_WIN only if replicated is True. A failed replication → INCONCLUSIVE ("multi-seed confirmation failed"). A failed replication is **not** reclassified as NO_MEANINGFUL_DIFFERENCE.

**Seeds** (`H_DOM22_THRESHOLDS.json → statistics.confirmation_seeds`): 20260927 (Phase-1 screening seed), 20260928, 20260929. No seed is replaced, added or discarded.

## Metrics and thresholds (unchanged)

- **T21:** Δ = ln(median latency_T / median latency_S) over the timed test-split examples within MAX_LEN (231). `latency_ms_model` is measured per example by the frozen exporter v2, as model forward time on CPU, fp32, batch 1, 1 thread, after the exporter's fixed 10-example warm-up. The minimum meaningful effect is δ = ln 1.2 = 0.1823215568.
- **T22:** Δ = ln(max peak RSS_T / max peak RSS_S) over 3 fresh-process memory runs per model per seed. The workload is the test split within MAX_LEN, batch 1, CPU fp32. `peak_rss_bytes` is `ru_maxrss` of the exporter process. The D095 float64/float32 causal check runs in a forked child, outside the measured scope. Training memory and accidental OOMs are never T22 evidence. δ = ln 1.2.
- **Unchanged:** α = 0.05 with the Holm family, B = 10000, bootstrap seed 20261006.
- **Per-seed confidence intervals** for seeds 20260928/20260929 are reported **descriptively** by `h_dom22_confirmation_report.py`, using the frozen B, the bootstrap seed and the axis's Phase-1 Holm level. They do not enter the classification.

## Training protocol (identical to DOE-3R except the training seed)

- **Architecture/config:** exactly the frozen cells; no k, architecture or hyperparameter change. Asserted by `test_doe3r_train_seed.py` and again by the gate.
  - S\*: `SRSM_FIXED_SOFTMAXFREE_k16`, config `5e21e778562832838df57317fe733aa6f6e2564695cab155b8f16eb7ffa22143`, architecture `f876410dab3338613fac885aef3bb5866cfe40456c820962902f46699e0b4030`, 3,914,038 parameters.
  - T\*: `TRANSFORMER_CONTROL_k16`, config `652829c16c26018d396076fbdec0867c73a384ddd7ba7885aa9ba96f7f6488cc`, architecture `857a1d42a60e57e9ca9689b919b4bb2782a234ec30192ab2b973c458fbeddfbd`, 3,914,030 parameters.
- **Inputs:**
  - Dataset: frozen N28 `a8e6adfe4a7b53fd5b5e21bd022b27717a9ddcd9672a1616a24da2ddf91202fb`.
  - Split: `29d69b170d848bd4067964dc9ecd77165675e8edad28817f69e69a32de02b259`.
  - Tokenizer: vocab `36b9665b…`, 686-example smoke set.
  - All read through `doe3r_frozen_runner.py` with its hash guards.
- **Training budget:** 5 epochs over the 686-example smoke set. AdamW-style `configure_optimizers`, lr 1e-3, wd 0, betas (0.9, 0.95). Checkpoint every 50 steps.
- **Seed semantics:**
  - `--train-seed` changes **only** `torch.manual_seed`, that is model initialization and training RNG.
  - The data seed (smoke-set shuffle, hence tokenizer and training order) stays 20260927, because the preregistration fixes the tokenizer and smoke set to seed 20260927.
  - Provenance records `seed` = the training seed, `data_seed` = 20260927 and `decision` = D098.
- **Runner change:** `doe3r_frozen_runner.py` (previously `ad4eb932…`) gains `--train-seed`. With the default, its behaviour, paths and provenance are unchanged; `test_doe3r_train_seed.py` passes 5/5. Any other seed writes to `12_checkpoints/doe3r/confirmation/seed_<s>/<cell>/` and `03_RUNS/frozen_resume/confirmation/seed_<s>/`.
- **Execution:** fresh training (`--fresh`), sequentially, one process at a time, in the order: seed 20260928 S, T; then seed 20260929 S, T. A resume is allowed only through the runner's own provenance-verified path (DO_NOT_RESUME otherwise). Torch training threads are the runner default, as in DOE-3R.
- **No post-training selection.** Each (seed, cell) yields exactly one checkpoint, which goes to T21/T22 measurement. Validation and sealed-test metrics written by the runner are not read, not copied into the champions manifest (`h_dom22_register_replications.py`) and never influence any step.

## Measurement protocol (identical to Phase 1)

- **Registration:** `h_dom22_register_replications.py --seed <s>` writes `H_DOM22_CHAMPIONS.json["replications"][role][seed]`, which is the existing frozen exporter `--seed` path. It refuses if any frozen identity, provenance or hash differs.
- **Export:** through the D094 launcher, with exporter v2 `c3995c2a…` and launcher `e191b132…`, both unchanged. For each confirmation seed, sequentially:
  - S\* main, T\* main;
  - then memory runs 0, 1 and 2, alternating S\*, T\*.
- **Why a main export is needed:** `latency_ms_model` (T21) exists only in the main classification export. The frozen loader also requires the pairs and graph files.
- **Other-axis values at confirmation seeds** are computed internally by the frozen `compute_axes`. They are not used for any classification, not reported and not adjudicated.

## Hardware policy

Every run must match Phase 1 exactly on `{python 3.12.3, torch 2.14.0+cpu, torch_threads 1, cpu_count 24, platform 6.6.87.2-microsoft-standard-WSL2}`, as recorded in each launcher provenance. A mismatch means **BLOCK_CONFIRMATION**.

Recorded host:
- CPU: 13th Gen Intel Core i7-13700F, 24 logical CPUs.
- WSL2 memory: 7800 MB. There is no `.wslconfig`.
- No thread environment variables.
- The GPU (RTX 3060) is present but **not used**: torch is a CPU build, so all evaluation runs on CPU.

## Confirmation gate (`h_dom22_confirmation_gate.py`, committed here, before any data exists)

**Verdicts:** CONFIRMATION_READY_FOR_SCORING or BLOCK_CONFIRMATION. There is no warning state, and the gate is integrity-only. It is run after all 16 confirmation exports and before re-scoring.

It checks per seed and role:
- **Replication entry:** it is the frozen cell, with identical identity keys.
- **Checkpoint:** the file hash matches.
- **Training provenance:** COMPLETE, 0 non-finite losses, seed and data_seed correct, frozen hashes, 5 epochs.
- **Each of the 4 runs**, with the D097 per-run checks: exporter, launcher, provenance PASS, causal 40/40, NaN/Inf 0, finite [0, 1], exit 0, separation, arguments.
- **Runtime:** equivalent to Phase 1.

It also checks:
- **Alignment:** ids, order and labels identical to Phase 1 and between the models.
- **Consistency:** one HEAD, branch, exporter and launcher across all confirmation runs, and no committed change since.
- **Phase 1:** observations and snapshots unchanged since H5.
- **Files:** no unexpected files or directories.

**Tests:** `test_h_dom22_confirmation_gate.py` (21: 1 valid, 1 seed-preregistration check, 19 single faults). `test_h_dom22_register_replications.py` (2). `test_h_dom22_confirmation_report.py` (4).

## Scoring and recording

1. Verify the hashes of `run_h_dom22.py`, `h_dom22_metrics.py`, the thresholds and the preregistration against the code manifest.
2. Run `run_h_dom22.py` unchanged. With confirmation-seed observations present, it applies the frozen replication rule to the screening candidates.
3. Run `h_dom22_confirmation_report.py`. It **STOPs** if any axis other than T21/T22 differs from the Phase-1 snapshot, then writes `H_DOM22_T21_T22_CONFIRMATION.json` with every seed visible (no averaging).
4. The updated accounting follows mechanically:
   - both confirm → nT 2, nI 14;
   - one confirms → nT 1, nI 15;
   - neither → unchanged.

   The H-DOM22 decision stays NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS in every case, since this phase cannot produce an SRSM_WIN.

## Failure policy

STOP the affected seed on any of:
- dataset, split, tokenizer, config or architecture mismatch;
- checkpoint provenance failure;
- non-finite loss or output;
- hardware-policy mismatch;
- exporter, launcher or benchmark-code hash mismatch;
- unexpected module provenance;
- measurement schema mismatch;
- OOM or silent exit.

A corrupted or failed seed is **never scored as a loss** for either model. Re-running requires a new decision record. If confirmation cannot be completed, T21/T22 stay INCONCLUSIVE ("multi-seed confirmation not yet run").

## What confirmation would and would not show

**Would show:** if T21/T22 become TRANSFORMER_WIN, the legitimate claim is "under the frozen H-DOM22 benchmark and hardware conditions, the Transformer showed a replicated advantage over SRSM on latency and/or peak memory".

**Would not show:**
- Transformer dominance overall or on all 22 axes. 14 scorable axes remain unresolved and 6 are blocked.
- Any statement about the architectures beyond these implementations on this CPU configuration.

## Commit plan

| Commit | Contents |
|---|---|
| C1 | this record, runner change and tests, gate and tests, registration and report scripts and tests, Phase-1 snapshots |
| C2 | seed 20260928 training metadata and replication registration |
| C3 | seed 20260929 training metadata and replication registration |
| C4 | the 16 confirmation observations and the gate result |
| C5 | re-scored results and the confirmation record |
| C6 | `H_DOM22_FINAL_REPORT_R2.md` |

Primary X22 tree integrity (HEAD `da6a8ef`, 42 entries, diff `db5fc132…`) is checked before and after.
