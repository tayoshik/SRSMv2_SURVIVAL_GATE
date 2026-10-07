#!/usr/bin/env python3
"""Operational runtime ledger for the H-DOM22 v2 export sequence (NOT a scientific result;
never consumed by run_h_dom22.py; orchestration time is not T21 latency).

Sources: RUN / RUN_OK lines of export_run_v2.log (shell timestamps) and the launcher's
started/finished/exit code in each provenance record. Writes ../H_DOM22_RUNTIME_LEDGER.json
and prints a measured ETA (PROVISIONAL until both mains and one memory pair are measured).
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "export_run_v2.log"
OBS = HERE / "observations"
OUT = HERE.parent / "H_DOM22_RUNTIME_LEDGER.json"
PLAN = [("S_star", None), ("T_star", None), ("S_star", 0), ("T_star", 0),
        ("S_star", 1), ("T_star", 1), ("S_star", 2), ("T_star", 2)]


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def main():
    start, ok = {}, {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(RUN|RUN_OK) (--role (\w+)(?: --memory-run (\d))?) (\S+Z)$", line)
        if m:
            key = (m.group(3), int(m.group(4)) if m.group(4) is not None else None)
            (start if m.group(1) == "RUN" else ok)[key] = ts(m.group(5))
    now = datetime.now(timezone.utc)
    runs = []
    for i, (role, mem) in enumerate(PLAN, 1):
        tag = "main" if mem is None else f"memory_run{mem}"
        prov = OBS / role / "seed_20260927" / f"provenance_{tag}.json"
        pv = json.loads(prov.read_text(encoding="utf-8")) if prov.exists() else {}
        s, e = start.get((role, mem)), ok.get((role, mem))
        runs.append({"run_id": i, "model": role, "run_type": "main" if mem is None else "memory",
                     "memory_run_index": mem, "start_timestamp_UTC": s and s.isoformat(),
                     "end_timestamp_UTC": e and e.isoformat(),
                     "elapsed_seconds": (e - s).total_seconds() if s and e else None,
                     "running_seconds": (now - s).total_seconds() if s and not e else None,
                     "launcher_started": pv.get("started"), "launcher_finished": pv.get("finished"),
                     "exit_code": pv.get("exporter_exit_code"),
                     "status": "COMPLETE" if e else ("RUNNING" if s else "PENDING")})

    def dur(role, kind):
        v = [r["elapsed_seconds"] for r in runs if r["model"] == role and r["run_type"] == kind and r["elapsed_seconds"]]
        return sum(v) / len(v) if v else None

    est = {}
    for r in runs:
        if r["status"] == "COMPLETE":
            continue
        d = dur(r["model"], r["run_type"])
        basis = "same model, same run type"
        if d is None and r["run_type"] == "memory":
            d, basis = dur(r["model"], "main"), "same model main run (memory not yet measured)"
        if d is None:
            d, basis = dur("S_star", "main"), "S* main (no measurement for this model yet)"
        est[r["run_id"]] = (d, basis)
    complete = [r for r in runs if r["status"] == "COMPLETE"]
    measured_all = all(dur(m, k) for m in ("S_star", "T_star") for k in ("main", "memory"))
    remaining = None
    if all(d is not None for d, _ in est.values()):
        remaining = 0.0
        for r in runs:
            if r["run_id"] in est:
                remaining += max(0.0, est[r["run_id"]][0] - (r["running_seconds"] or 0.0))
    ledger = {"artifact": "H_DOM22_RUNTIME_LEDGER", "classification": "OPERATIONAL_ONLY_NOT_A_SCIENTIFIC_RESULT",
              "generated_UTC": now.isoformat(timespec="seconds"), "completed_runs": len(complete),
              "remaining_runs": len(runs) - len(complete),
              "measured_elapsed_seconds": sum(r["elapsed_seconds"] for r in complete),
              "eta": {"kind": "MEASURED_ETA" if measured_all else "PROVISIONAL_ETA",
                      "remaining_seconds": remaining,
                      "range_UTC": None if remaining is None else
                      [(now + timedelta(seconds=0.8 * remaining)).isoformat(timespec="minutes"),
                       (now + timedelta(seconds=1.25 * remaining)).isoformat(timespec="minutes")],
                      "basis": {str(k): b for k, (_, b) in est.items()}},
              "runs": runs}
    OUT.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: ledger[k] for k in ("completed_runs", "remaining_runs", "measured_elapsed_seconds", "eta")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
