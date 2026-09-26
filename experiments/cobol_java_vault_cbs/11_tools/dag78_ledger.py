#!/usr/bin/env python3
"""
Autonomous 78-Node DAG: minimal ledger/run-state helper.

NODE_LEDGER.jsonl is append-only (one JSON line per state transition,
never rewritten) - the audit trail. RUN_STATE.json is a snapshot of the
current status of every node, rewritten each time - what the scheduler
actually reads to decide what is runnable next.

Usage:
  python3 dag78_ledger.py init                       # seed all nodes PENDING (idempotent, only if RUN_STATE.json absent)
  python3 dag78_ledger.py transition N01 RUNNING
  python3 dag78_ledger.py transition N01 CLOSED --note "fingerprint recorded"
  python3 dag78_ledger.py runnable                   # list nodes whose deps are satisfied and not yet CLOSED
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

DAG_DIR = Path(__file__).parent.parent / "14_autonomous_78dag"
DAG_YAML = DAG_DIR / "DAG.yaml"
LEDGER_PATH = DAG_DIR / "NODE_LEDGER.jsonl"
RUN_STATE_PATH = DAG_DIR / "RUN_STATE.json"

TERMINAL_OR_USABLE = {"CLOSED", "PARTIAL"}  # a dependency counts as satisfied if it reached one of these


def load_dag():
    return yaml.safe_load(open(DAG_YAML, encoding="utf-8"))


def load_run_state():
    if RUN_STATE_PATH.exists():
        return json.load(open(RUN_STATE_PATH, encoding="utf-8"))
    return None


def save_run_state(state):
    json.dump(state, open(RUN_STATE_PATH, "w", encoding="utf-8"), indent=2)


def append_ledger(entry):
    with open(LEDGER_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def cmd_init():
    if RUN_STATE_PATH.exists():
        print("RUN_STATE.json already exists - not re-initializing (resume semantics).")
        return
    dag = load_dag()
    nodes = {}
    for n in dag["nodes"]:
        nodes[n["id"]] = {
            "id": n["id"], "title": n["title"], "deps": n["deps"], "phase": n["phase"],
            "critical_gate": n.get("critical_gate", False),
            "status": "PENDING", "attempt_count": 0, "start_time": None, "end_time": None,
            "input_hashes": {}, "output_hashes": {}, "acceptance_result": None,
            "open_reasons": [], "artifact_paths": [],
        }
    save_run_state({"nodes": nodes, "last_updated": datetime.now(timezone.utc).isoformat()})
    for nid in nodes:
        append_ledger({"ts": datetime.now(timezone.utc).isoformat(), "node": nid, "status": "PENDING", "note": "initialized"})
    print(f"Initialized {len(nodes)} nodes as PENDING.")
    return


def cmd_add_node(node_id, note=None):
    """Adds ONE new node from DAG.yaml into an already-initialized
    RUN_STATE.json without touching any existing node's recorded state -
    for a DAG amendment made mid-run (e.g. a node the user asked to
    insert after seeing earlier results), not a fresh scheduler init."""
    state = load_run_state()
    if state is None:
        print("RUN_STATE.json missing - run 'init' first.", file=sys.stderr)
        sys.exit(1)
    dag = load_dag()
    match = next((n for n in dag["nodes"] if n["id"] == node_id), None)
    if match is None:
        print(f"{node_id} not found in DAG.yaml - add it there first.", file=sys.stderr)
        sys.exit(1)
    if node_id in state["nodes"]:
        print(f"{node_id} already present in RUN_STATE.json - not overwriting.", file=sys.stderr)
        sys.exit(1)
    state["nodes"][node_id] = {
        "id": match["id"], "title": match["title"], "deps": match["deps"], "phase": match["phase"],
        "critical_gate": match.get("critical_gate", False),
        "status": "PENDING", "attempt_count": 0, "start_time": None, "end_time": None,
        "input_hashes": {}, "output_hashes": {}, "acceptance_result": None,
        "open_reasons": [], "artifact_paths": [],
    }
    now = datetime.now(timezone.utc).isoformat()
    state["last_updated"] = now
    save_run_state(state)
    append_ledger({"ts": now, "node": node_id, "status": "PENDING",
                    "note": note or "node added to DAG mid-run"})
    print(f"Added {node_id} ({match['title']}) as PENDING.")
    return


def cmd_transition(node_id, new_status, note=None, artifact_paths=None):
    state = load_run_state()
    if state is None:
        print("RUN_STATE.json missing - run 'init' first.", file=sys.stderr)
        sys.exit(1)
    if node_id not in state["nodes"]:
        print(f"Unknown node {node_id}", file=sys.stderr)
        sys.exit(1)
    n = state["nodes"][node_id]
    now = datetime.now(timezone.utc).isoformat()
    if new_status == "RUNNING":
        n["attempt_count"] += 1
        n["start_time"] = now
    if new_status in ("CLOSED", "PARTIAL", "OPEN", "BLOCKED_EXTERNAL", "FAILED"):
        n["end_time"] = now
    n["status"] = new_status
    if artifact_paths:
        n["artifact_paths"] = list(set(n["artifact_paths"] + artifact_paths))
    state["last_updated"] = now
    save_run_state(state)
    append_ledger({"ts": now, "node": node_id, "status": new_status, "note": note or "",
                    "artifact_paths": artifact_paths or []})
    print(f"{node_id} -> {new_status}" + (f" ({note})" if note else ""))


def cmd_runnable():
    state = load_run_state()
    if state is None:
        print("RUN_STATE.json missing - run 'init' first.", file=sys.stderr)
        sys.exit(1)
    nodes = state["nodes"]
    runnable = []
    for nid, n in nodes.items():
        if n["status"] in ("CLOSED",):
            continue
        deps_ok = all(nodes[d]["status"] in TERMINAL_OR_USABLE for d in n["deps"])
        if deps_ok and n["status"] not in ("RUNNING",):
            runnable.append(nid)
    print("Runnable nodes:", runnable)
    return runnable


def cmd_status():
    state = load_run_state()
    if state is None:
        print("RUN_STATE.json missing.", file=sys.stderr)
        sys.exit(1)
    from collections import Counter
    counts = Counter(n["status"] for n in state["nodes"].values())
    print(dict(counts))
    for nid, n in sorted(state["nodes"].items(), key=lambda kv: kv[0]):
        if n["status"] != "PENDING":
            print(f"  {nid:5s} [{n['phase']}] {n['status']:16s} {n['title']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p_t = sub.add_parser("transition")
    p_t.add_argument("node_id")
    p_t.add_argument("status")
    p_t.add_argument("--note", default=None)
    p_t.add_argument("--artifact", action="append", default=None, dest="artifact_paths")
    sub.add_parser("runnable")
    sub.add_parser("status")
    p_a = sub.add_parser("add_node")
    p_a.add_argument("node_id")
    p_a.add_argument("--note", default=None)
    args = ap.parse_args()

    if args.cmd == "init":
        cmd_init()
    elif args.cmd == "transition":
        cmd_transition(args.node_id, args.status, args.note, args.artifact_paths)
    elif args.cmd == "runnable":
        cmd_runnable()
    elif args.cmd == "status":
        cmd_status()
    elif args.cmd == "add_node":
        cmd_add_node(args.node_id, args.note)
