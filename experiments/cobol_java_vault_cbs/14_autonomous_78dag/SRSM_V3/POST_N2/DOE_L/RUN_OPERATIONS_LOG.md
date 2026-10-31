# DOE-L — Operations log (non-scientific changes only: logging / monitoring / crash recovery / scheduling, all recorded)

## O-L1 (2026-10-29 22:45Z) — Stage 2 memory-safe scheduling (`run_doe_l_stage2.sh`, two lanes)

**Observed.** Right after the first Stage 2 launch (22:45:47Z, 3 workers, one shared queue), the first three jobs were SF2 P8, SF2 P6 and T_GLOBAL_PM P6. Within two minutes the WSL MemAvailable fell to 163–1,141 MB of 7.8 GB. SF2 RSS was 2.0–3.0 GB per training at that point; the N1 metas show SF2 training peaks of 3.4–3.5 GB (`DOE_N2/RUN_OPERATIONS_LOG.md` O1). This is a near-certain OOM risk.

**Change.** Only the scheduling changes. Lane A runs the SF2 jobs one after the other (the selected second protocol, then the first). Lane B runs T_GLOBAL_PM and T_GLOBAL in sequence. There are never two SF2 trainings at once. Peak is about SF2 3.5 + Transformer 1.35 + evaluation shards, about 5.5 GB.

**Not changed:** models, seeds, data, protocols (P6, P8 as selected in `STAGE1_RESULTS.json`), training, evaluation, metrics, thresholds.

**Handling of the first launch.** The owner stopped it about 66 minutes after the start, before any chunk completed (a chunk takes hours; all three chunk logs empty). Relaunched with two lanes at 2026-10-29 23:52:25Z (`DOEL-STAGE2-START ... lanes=2`).

## O-L2 (2026-10-30 00:11Z) — Stage 2 lost to a memory incident caused by concurrent DOE-E development work

**Observed.**
- At 00:11:09Z the kernel OOM killer fired (global OOM, 7.8 GB WSL).
- Its task table shows the Stage 2 launcher, both lane workers, SF2 P8 training (2.7 GB) and T_GLOBAL_PM P6 training (0.76 GB) alive. It also shows a DOE-E development process (the equivalence-gate smoke test with float64 model copies, 3.6 GB), which is the process it killed.
- By 00:11:57Z the Stage 2 processes were gone as well, together with the owner's interactive shells. No `DOEL2 train ... rc=` or `DOEL2-FAIL` line was written, so the launcher itself was terminated.
- The exact mechanism of that termination is not established. The trigger was the memory spike from the DOE-E process.

**State.**
- About 19 minutes of Stage 2 training was lost.
- No chunk had completed: all Stage 2 chunk logs were empty.
- No metric existed or was seen.

**Handling.**
- The `.out` files are kept as `RESULTS/out/aborted_OL2/`.
- The lane queues are reset, and Stage 2 is relaunched unchanged.

**Follow-up (WSL boot log).**
- The WSL boot that had run since 2026-10-18 ended at 00:14:55Z (09:14:55 JST), right after the OOM.
- The owner's relaunch at 00:13:22Z ran in a fresh WSL session. That session was closed shortly after, and the WSL instance shut down at 00:14:55Z with the launcher. WSL terminates background processes once no session is open.
- WSL stayed off until 10:43Z. About 10.5 h of wall-clock time were lost; no chunk had completed.
- Relaunch again with the queues reset. The WSL window must stay open (detached processes do not keep WSL alive).

**Rule from now on.** While any DOE-L training runs, DOE-E development processes run under a hard address-space limit (`ulimit -v`, 1.5 GB), so that they fail alone instead of exhausting shared memory. No metric existed or was seen. The runner rewrites the chunk logs and `.out` files on restart; the `.out` files of the first launch are kept as `RESULTS/out/aborted_OL1/`.

## O-L2b record (appended 2026-10-31)

- `RESULTS/out/aborted_OL2b/` holds the `.out` files of the launch at 2026-10-30T00:13:22Z, lost when WSL shut down after the session closed (`cf1f586`, 10.5 h lost).
- All `aborted_OL1` / `OL2` / `OL2b` `.out` files are **empty** (0 bytes). They are committed only as provenance that those launches existed. No metric existed or was seen.


## O-L3: Stage 2 aborted (2026-10-31, owner decision)

- **Status:** DOE_L_STAGE2_ABORTED_GENERATOR_CONTAMINATION. Decision `bb6e512`, committed before the stop.
- **How it was stopped:**
  - the three `run_doe_l_stage2.sh` workers were stopped first, so no new job started;
  - then the trainings T_GLOBAL_PM P6 (PID 31250) and SF2 P8 (PID 31253) received SIGTERM.
- **What existed at the stop:**
  - 0 Stage 2 jobs had completed;
  - no Stage 2 checkpoint existed (`doe_l_run.py` saves only at the end of training);
  - 4 jobs never started.
- **Provenance:** every file is kept and hashed in `STAGE2_ABORT_MANIFEST.json`.
- **Metrics:** none opened. File contents were not read.
