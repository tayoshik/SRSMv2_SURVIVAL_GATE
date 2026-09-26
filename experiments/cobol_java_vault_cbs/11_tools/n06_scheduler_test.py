#!/usr/bin/env python3
"""N06 - Autonomous DAG Scheduler acceptance tests: resume, dependency,
node-state persistence. Runs against a TEMPORARY copy of the DAG dir so
it never touches the real RUN_STATE.json/NODE_LEDGER.jsonl mid-run."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
REAL_DAG_DIR = EXP_ROOT / "14_autonomous_78dag"
TOOLS = EXP_ROOT / "11_tools"
PY = str(TOOLS / "venv_bootstrap" / "bin" / "python")


def run(dag_dir, *args):
    env_script = TOOLS / "dag78_ledger.py"
    # monkeypatch DAG_DIR via env var is not supported by the script directly,
    # so we symlink-swap: simplest safe approach is to run against a temp copy
    # of the whole 14_autonomous_78dag tree and point a temp module copy at it.
    return subprocess.run([PY, str(env_script), *args], cwd=str(dag_dir.parent / "11_tools"),
                           capture_output=True, text=True)


def main():
    tmp_root = EXP_ROOT / "_n06_test_scratch"
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    tmp_root.mkdir()
    tmp_dag_dir = tmp_root / "14_autonomous_78dag"
    tmp_tools_dir = tmp_root / "11_tools"
    tmp_dag_dir.mkdir()
    tmp_tools_dir.mkdir()
    shutil.copy(REAL_DAG_DIR / "DAG.yaml", tmp_dag_dir / "DAG.yaml")
    shutil.copy(TOOLS / "dag78_ledger.py", tmp_tools_dir / "dag78_ledger.py")
    # point the copied script at the temp DAG dir by patching its DAG_DIR constant
    text = (tmp_tools_dir / "dag78_ledger.py").read_text(encoding="utf-8")
    text = text.replace(
        'DAG_DIR = Path(__file__).parent.parent / "14_autonomous_78dag"',
        f'DAG_DIR = Path({str(tmp_dag_dir)!r})')
    (tmp_tools_dir / "dag78_ledger.py").write_text(text, encoding="utf-8")

    results = {}

    # --- Test 1: node-state persistence ---
    r = subprocess.run([PY, "dag78_ledger.py", "init"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    state1 = json.load(open(tmp_dag_dir / "RUN_STATE.json"))
    assert len(state1["nodes"]) == 78, f"expected 78 nodes, got {len(state1['nodes'])}"
    subprocess.run([PY, "dag78_ledger.py", "transition", "N01", "RUNNING"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    subprocess.run([PY, "dag78_ledger.py", "transition", "N01", "CLOSED", "--note", "test"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    state2 = json.load(open(tmp_dag_dir / "RUN_STATE.json"))
    ledger_lines = (tmp_dag_dir / "NODE_LEDGER.jsonl").read_text(encoding="utf-8").strip().split("\n")
    persistence_pass = (state2["nodes"]["N01"]["status"] == "CLOSED"
                         and state2["nodes"]["N01"]["attempt_count"] == 1
                         and len(ledger_lines) == 78 + 2)  # 78 init lines + RUNNING + CLOSED
    results["node_state_persistence"] = "PASS" if persistence_pass else "FAIL"

    # --- Test 2: dependency gating ---
    r_before = subprocess.run([PY, "dag78_ledger.py", "runnable"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    n02_not_runnable_before = "N02" not in r_before.stdout  # N01 just closed, N02 SHOULD now be runnable actually (dep N01 satisfied)
    # correct test: N06 (deps N03,N04,N05) must NOT be runnable yet, since none of those are closed
    n06_gated = "N06" not in r_before.stdout
    n02_open = "N02" in r_before.stdout  # N02 dep=[N01], N01 is CLOSED -> should be runnable
    results["dependency_gating"] = "PASS" if (n06_gated and n02_open) else "FAIL"

    # --- Test 3: resume (simulate process restart by just re-invoking against the same on-disk state) ---
    subprocess.run([PY, "dag78_ledger.py", "transition", "N02", "RUNNING"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    # simulate a crash: no clean shutdown, just start a FRESH subprocess and re-read state from disk
    r_resume = subprocess.run([PY, "dag78_ledger.py", "status"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    resume_shows_running = "N02" in r_resume.stdout and "RUNNING" in r_resume.stdout
    subprocess.run([PY, "dag78_ledger.py", "transition", "N02", "CLOSED", "--note", "resumed and closed"], cwd=str(tmp_tools_dir), capture_output=True, text=True)
    state3 = json.load(open(tmp_dag_dir / "RUN_STATE.json"))
    resume_pass = resume_shows_running and state3["nodes"]["N02"]["status"] == "CLOSED"
    results["resume"] = "PASS" if resume_pass else "FAIL"

    shutil.rmtree(tmp_root)
    print(json.dumps(results, indent=2))
    all_pass = all(v == "PASS" for v in results.values())
    print("ALL PASS" if all_pass else "SOME FAILED")
    return results


if __name__ == "__main__":
    main()
