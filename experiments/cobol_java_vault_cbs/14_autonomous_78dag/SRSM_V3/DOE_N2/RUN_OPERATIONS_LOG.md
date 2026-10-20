# DOE-N2-A — Operations log (non-scientific changes only; owner rule: logging / monitoring / crash recovery, all recorded)

## O1 (2026-10-20 13:04Z) — memory-aware evaluation concurrency (`run_n2a.sh` → `run_n2a_v2.sh`)

**Observed.** Just after launch: SF2 training RSS 2.9 GB. The DOE-N1 metas show peaks of 3.4–3.5 GB for SF2 training, 1.35 GB for T_GLOBAL / T_GLOBAL_PM training, and 0.84 GB per SF2 evaluation worker. The WSL total is 7.8 GB.

**Risk.** With `run_n2a.sh`, the worst case is about 7.7 GB plus OS: SF2 training + T_GLOBAL / PM training + 2 SF2 evaluation workers, about 2 days into the run. That means swap thrash or an OOM kill.

**Change.** `run_n2a_v2.sh` is identical to `run_n2a.sh` except for the evaluation start condition. A further evaluation worker starts only if MemAvailable ≥ 2000 MB (one worker can always run), still at most 2 while any training runs and 6 after.

**Not changed:** models, seeds, data, training protocol, evaluation computation, metrics, thresholds, order.

**Handling of the first launch.**
- `run_n2a.sh` was started 13:01:04Z and stopped by the owner minutes later, before any epoch completed.
- Its partial files (empty epoch logs and `.out` files) are overwritten by the v2 launch.
- No result existed.
- **Executed:** the first run's session (SID 1226429) was stopped at about 13:04Z with no epoch logged. `run_n2a_v2.sh` started 13:04:31Z; its epoch logs were recreated at 13:04:45Z. No error output.
