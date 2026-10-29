# DOE-L — Operations log (non-scientific changes only: logging / monitoring / crash recovery / scheduling, all recorded)

## O-L1 (2026-10-29 22:45Z) — Stage 2 memory-safe scheduling (`run_doe_l_stage2.sh`, two lanes)

**Observed.** Right after the first Stage 2 launch (22:45:47Z, 3 workers, one shared queue), the first three jobs were SF2 P8, SF2 P6 and T_GLOBAL_PM P6. Within two minutes the WSL MemAvailable fell to 163–1,141 MB of 7.8 GB. SF2 RSS was 2.0–3.0 GB per training at that point; the N1 metas show SF2 training peaks of 3.4–3.5 GB (`DOE_N2/RUN_OPERATIONS_LOG.md` O1). This is a near-certain OOM risk.

**Change.** Only the scheduling changes. Lane A runs the SF2 jobs one after the other (the selected second protocol, then the first). Lane B runs T_GLOBAL_PM and T_GLOBAL in sequence. There are never two SF2 trainings at once. Peak is about SF2 3.5 + Transformer 1.35 + evaluation shards, about 5.5 GB.

**Not changed:** models, seeds, data, protocols (P6, P8 as selected in `STAGE1_RESULTS.json`), training, evaluation, metrics, thresholds.

**Handling of the first launch.** The owner stopped it about 66 minutes after the start, before any chunk completed (a chunk takes hours; all three chunk logs empty). Relaunched with two lanes at 2026-10-29 23:52:25Z (`DOEL-STAGE2-START ... lanes=2`). No metric existed or was seen. The runner rewrites the chunk logs and `.out` files on restart; the `.out` files of the first launch are kept as `RESULTS/out/aborted_OL1/`.
