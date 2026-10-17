# Hostile review B — deviation log

## D1 (2026-10-17 13:27Z) — B1 gate crashed and failed open

**What happened.**
- `b_analysis.py --gate-b1` computed the criteria and wrote `HOSTILE/HOSTILE_B_RESULTS.json`.
- It then crashed in `json.dumps` on a numpy bool when printing (exit 1).
- `run_b.sh` stopped only on exit 3, so **B2 started without a confirmed gate pass**.

**Impact.**
- None on the decision. The file written at gate time (kept unchanged as `HOSTILE_B_RESULTS_gate_time_crashed_run.json`) shows C1 = true and C2 = true, so the frozen gate would have allowed B2.
- The same bug serialised C3 as `1.0` and kept the verdict at PENDING through the `is True` check. C4 was missing anyway.

**Fix (2026-10-18).**
- Serialisation only: numpy bools are cast to `bool`. The criteria logic, inputs, bootstrap and seed are unchanged.
- Rerunning on the same files reproduces every number of the gate-time run exactly.
- The B2 relaunch script `run_b2.sh` gates **fail-closed**: it proceeds only on exit 0.
- New sha256 of `b_analysis.py` is recorded in the commit of this file.

## D2 (2026-10-18, before 07:58 JST) — WSL restart interrupted B2

**What happened.**
- B2 had started at 13:27Z. T_GLOBAL_S2 logged epoch 0 at 15:31Z; SF2_S2 had logged no epoch.
- WSL then restarted (fresh session, load 0.08), and the B2 processes ended.

**Handling.**
- The partial B2 files are moved, **unread**, to `INTERRUPTED_20261018/`.
- B2 restarts from scratch with the identical preregistered configuration (`run_b2.sh`). No partial B2 result is used.
- B1 and all fresh-corpus evaluations were complete before the interruption (`run_b.log`) and are not rerun.
