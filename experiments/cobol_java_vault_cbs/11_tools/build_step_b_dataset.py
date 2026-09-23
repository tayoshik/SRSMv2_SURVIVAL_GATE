#!/usr/bin/env python3
"""
Bootstrap Step B dataset builder / oracle verifier.

For every pair in step_b_dataset_pairs.PAIRS:
  1. Compile+run the COBOL source under GnuCOBOL (the oracle).
  2. Compile+run the Java source under javac/java.
  3. Compare stdout bytes and exit code.
  4. PAIR_ORACLE_PASS = COBOL_COMPILE and COBOL_EXECUTE and JAVA_COMPILE
     and JAVA_EXECUTE and BEHAVIOR_EQUIVALENT.

Only PASSing pairs go into dataset/{train,validation,test}/<id>/{Input.cbl,Reference.java,oracle_stdout.bin,...}.
Failing pairs are recorded in REJECTED_DATASET_PAIR ledger and excluded.

No pair is silently dropped: every id from step_b_dataset_pairs.PAIRS
appears in exactly one of dataset_quality_gate.csv's rows.
"""
import csv
import hashlib
import json
import subprocess
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))
from step_b_dataset_pairs import PAIRS  # noqa: E402

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
WORK_ROOT = EXP_ROOT / "09_logs" / "bootstrap_step_b" / "dataset_build"
DATASET_ROOT = EXP_ROOT / "dataset"


def run(cmd, cwd, timeout=30):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, timeout=timeout)


def verify_pair(pair):
    work = WORK_ROOT / pair["id"]
    work.mkdir(parents=True, exist_ok=True)
    cobol_path = work / "input.cob"
    cobol_path.write_text(pair["cobol"], encoding="utf-8")

    result = {"id": pair["id"], "family": pair["family"], "split": pair["split"]}

    # COBOL compile + execute
    cobol_bin = work / "cobol_bin"
    cp = run(["cobc", "-x", "-free", "-o", str(cobol_bin), str(cobol_path)], cwd=work)
    result["cobol_compile"] = cp.returncode == 0
    result["cobol_compile_stderr"] = cp.stderr.decode("utf-8", "replace")[:500]
    if not result["cobol_compile"]:
        result["cobol_execute"] = False
        cobol_stdout = b""
        cobol_exit = None
    else:
        rp = run([str(cobol_bin)], cwd=work)
        result["cobol_execute"] = rp.returncode == 0
        cobol_stdout = rp.stdout
        cobol_exit = rp.returncode
        (work / "cobol_stdout.bin").write_bytes(cobol_stdout)
    result["cobol_exitcode"] = cobol_exit
    result["cobol_stdout_hex"] = cobol_stdout.hex() if result.get("cobol_execute") else None

    # Java compile + execute
    java_class_name = None
    for line in pair["java"].splitlines():
        line = line.strip()
        if line.startswith("public class "):
            java_class_name = line.split()[2]
            break
    java_path = work / f"{java_class_name}.java"
    java_path.write_text(pair["java"], encoding="utf-8")

    jc = run(["javac", java_path.name], cwd=work)
    result["java_compile"] = jc.returncode == 0
    result["java_compile_stderr"] = jc.stderr.decode("utf-8", "replace")[:500]
    if not result["java_compile"]:
        result["java_execute"] = False
        java_stdout = b""
        java_exit = None
    else:
        jp = run(["java", java_class_name], cwd=work)
        result["java_execute"] = jp.returncode == 0
        java_stdout = jp.stdout
        java_exit = jp.returncode
        (work / "java_stdout.bin").write_bytes(java_stdout)
    result["java_exitcode"] = java_exit
    result["java_stdout_hex"] = java_stdout.hex() if result.get("java_execute") else None

    behavior_equiv = (
        result["cobol_execute"] and result["java_execute"]
        and cobol_stdout == java_stdout
        and cobol_exit == java_exit
    )
    result["behavior_equivalent"] = behavior_equiv
    result["pair_oracle_pass"] = (
        result["cobol_compile"] and result["cobol_execute"]
        and result["java_compile"] and result["java_execute"]
        and behavior_equiv
    )
    result["cobol_stdout_text"] = cobol_stdout.decode("utf-8", "replace")
    result["java_stdout_text"] = java_stdout.decode("utf-8", "replace")
    return result, java_class_name, cobol_stdout


def main():
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    for split in ("train", "validation", "test"):
        (DATASET_ROOT / split).mkdir(parents=True, exist_ok=True)

    all_results = []
    rejected = []
    accepted_by_split = {"train": [], "validation": [], "test": []}

    for pair in PAIRS:
        result, java_class_name, cobol_stdout = verify_pair(pair)
        all_results.append(result)

        if result["pair_oracle_pass"]:
            split_dir = DATASET_ROOT / pair["split"] / pair["id"]
            split_dir.mkdir(parents=True, exist_ok=True)
            (split_dir / "Input.cob").write_text(pair["cobol"], encoding="utf-8")
            (split_dir / f"{java_class_name}.java").write_text(pair["java"], encoding="utf-8")
            (split_dir / "oracle_stdout.bin").write_bytes(cobol_stdout)
            meta = {
                "id": pair["id"], "family": pair["family"], "split": pair["split"],
                "java_class_name": java_class_name,
                "reference_target_author": "CLAUDE_CODE",
                "cobol_sha256": hashlib.sha256(pair["cobol"].encode()).hexdigest(),
                "java_sha256": hashlib.sha256(pair["java"].encode()).hexdigest(),
                "oracle_stdout_sha256": hashlib.sha256(cobol_stdout).hexdigest(),
            }
            json.dump(meta, open(split_dir / "meta.json", "w"), indent=2)
            accepted_by_split[pair["split"]].append(pair["id"])
        else:
            rejected.append(result)

    # Quality gate CSV - every pair, one row each
    gate_path = EXP_ROOT / "10_reports" / "bootstrap_step_b_dataset_quality_gate.csv"
    gate_path.parent.mkdir(parents=True, exist_ok=True)
    with gate_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "split", "cobol_compile", "cobol_execute", "java_compile",
                     "java_execute", "behavior_equivalent", "pair_oracle_pass"])
        for r in all_results:
            w.writerow([r["id"], r["family"], r["split"], r["cobol_compile"], r["cobol_execute"],
                        r["java_compile"], r["java_execute"], r["behavior_equivalent"], r["pair_oracle_pass"]])

    # Rejected ledger
    rejected_path = EXP_ROOT / "10_reports" / "bootstrap_step_b_rejected_dataset_pairs.csv"
    with rejected_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "split", "cobol_compile", "cobol_execute", "java_compile",
                     "java_execute", "behavior_equivalent", "cobol_stdout_text", "java_stdout_text",
                     "cobol_compile_stderr", "java_compile_stderr"])
        for r in rejected:
            w.writerow([r["id"], r["family"], r["split"], r["cobol_compile"], r["cobol_execute"],
                        r["java_compile"], r["java_execute"], r["behavior_equivalent"],
                        r["cobol_stdout_text"], r["java_stdout_text"],
                        r["cobol_compile_stderr"], r["java_compile_stderr"]])

    # Split JSON (fixed, canonical)
    split_path = EXP_ROOT / "10_reports" / "bootstrap_step_b_split.json"
    json.dump({
        "total_pairs_defined": len(PAIRS),
        "total_accepted": sum(len(v) for v in accepted_by_split.values()),
        "total_rejected": len(rejected),
        "train": accepted_by_split["train"],
        "validation": accepted_by_split["validation"],
        "test": accepted_by_split["test"],
        "train_count": len(accepted_by_split["train"]),
        "validation_count": len(accepted_by_split["validation"]),
        "test_count": len(accepted_by_split["test"]),
    }, open(split_path, "w"), indent=2)

    print(f"TOTAL_DEFINED = {len(PAIRS)}")
    print(f"ACCEPTED = {sum(len(v) for v in accepted_by_split.values())}")
    print(f"  train={len(accepted_by_split['train'])} validation={len(accepted_by_split['validation'])} test={len(accepted_by_split['test'])}")
    print(f"REJECTED = {len(rejected)}")
    if rejected:
        print("REJECTED IDS:", [r["id"] for r in rejected])
    print(f"Wrote: {gate_path}")
    print(f"Wrote: {rejected_path}")
    print(f"Wrote: {split_path}")


if __name__ == "__main__":
    main()
