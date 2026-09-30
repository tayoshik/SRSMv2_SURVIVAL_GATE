"""Fail closed until every DOE-X22-COMP Stage 2 prerequisite is frozen."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def _load(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def _closed(status: str) -> bool:
    return status.startswith("CLOSED") or "FROZEN" in status


def readiness() -> dict:
    prereg = _load("DOE_X22_COMP_STAGE2_PREREG.json")
    v3_tasks = {task["id"]: task for task in _load("ROADMAP.json")["tasks"]}
    x22_tasks = {task["id"]: task for task in _load("X22_ROADMAP.json")["tasks"]}
    task_index = {**v3_tasks, **x22_tasks}

    gate_blockers = []
    for gate in prereg["required_pre_run_gates"]:
        actual = task_index[gate["gate"]]["status"]
        if not _closed(actual):
            gate_blockers.append({"gate": gate["gate"], "actual_status": actual})

    parameter_blockers = [
        name
        for name, value in prereg["unresolved_freeze_parameters"].items()
        if value is None
    ]
    blockers = bool(gate_blockers or parameter_blockers)
    return {
        "experiment_id": prereg["experiment_id"],
        "ready": not blockers,
        "execution_decision": "ALLOW_RUN" if not blockers else "BLOCK_RUN",
        "gate_blockers": gate_blockers,
        "unfrozen_parameters": parameter_blockers,
        "results_observed": prereg["results_observed"],
    }


def main() -> None:
    result = readiness()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["ready"] else 2)


if __name__ == "__main__":
    main()
