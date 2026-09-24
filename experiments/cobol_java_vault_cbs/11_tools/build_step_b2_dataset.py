#!/usr/bin/env python3
"""
Bootstrap Step B2 dataset builder / oracle verifier (100 pairs).

Same pipeline as build_step_b_dataset.py: every pair must pass
COBOL_COMPILE, COBOL_EXECUTE (GnuCOBOL), JAVA_COMPILE, JAVA_EXECUTE
(OpenJDK), and BEHAVIOR_EQUIVALENT (stdout bytes + exit code) before being
accepted. Rejected pairs are logged, not silently dropped.

After oracle verification, assigns a fixed train/validation/test split:
  TRAIN = 80, VALIDATION = 10, TEST = 10
Family-level split: no near-duplicate variant of a held-out family/base
family appears in train. At least 5 of the 10 test pairs are
"compositional hold-out" (their exact construct combination appears
nowhere in train), matching the Step B methodology at 2.5x scale.
"""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from step_b2_dataset_generator import PAIRS  # noqa: E402

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
WORK_ROOT = EXP_ROOT / "09_logs" / "bootstrap_step_b2" / "dataset_build"
DATASET_ROOT = EXP_ROOT / "dataset_b2"


def run(cmd, cwd, timeout=30):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, timeout=timeout)


def verify_pair(pair):
    work = WORK_ROOT / pair["id"]
    work.mkdir(parents=True, exist_ok=True)
    cobol_path = work / "input.cob"
    cobol_path.write_text(pair["cobol"], encoding="utf-8")

    result = {"id": pair["id"], "family": pair["family"], "layer": pair["layer"],
              "long_dependency_chars": pair.get("long_dependency_chars", 0)}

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

    behavior_equiv = (
        result["cobol_execute"] and result["java_execute"]
        and cobol_stdout == java_stdout and cobol_exit == java_exit
    )
    result["behavior_equivalent"] = behavior_equiv
    result["pair_oracle_pass"] = (
        result["cobol_compile"] and result["cobol_execute"]
        and result["java_compile"] and result["java_execute"] and behavior_equiv
    )
    result["cobol_stdout_text"] = cobol_stdout.decode("utf-8", "replace")
    result["java_stdout_text"] = java_stdout.decode("utf-8", "replace")
    return result, java_class_name, cobol_stdout


def assign_split(accepted_pairs):
    """Family-level split, EXACT: TRAIN=80, VALIDATION=10, TEST=10.

    Layer A (30): all -> train (atomic building blocks must be seen).
    Layer C (20): grouped by gap-size family (4 groups of 5). Per group:
      1 -> test, 1 -> validation, 3 -> train. (train+12, val+4, test+4)
    Layer B (50, 15 families): remaining budget is train+38, val+6, test+6.
      TEST families (fully absent from train - true compositional
      hold-out): the reused "EVALUATE+MULTIPLY" singleton (1) + all 5
      "MOVE+IF+ADD" instances (5) = 6. This mirrors the original Step B
      held-out family for continuity.
      VALIDATION families: all 4 "LEVEL88+EVALUATE" instances + the first
      2 "OCCURS+PERFORM_VARYING+IF" instances = 6.
      Everything else in Layer B -> train (38).
    """
    from collections import defaultdict
    by_layer = {"A": [], "B": [], "C": []}
    for p in accepted_pairs:
        by_layer[p["layer"]].append(p)

    train, validation, test = [], [], []
    train.extend(p["id"] for p in by_layer["A"])

    by_gap = defaultdict(list)
    for p in by_layer["C"]:
        gap_tag = p["family"].split("target")[-1]
        by_gap[gap_tag].append(p["id"])
    for gap_tag, ids in sorted(by_gap.items()):
        ids = sorted(ids)
        test.append(ids[0])
        validation.append(ids[1])
        train.extend(ids[2:])

    fam_groups = defaultdict(list)
    for p in by_layer["B"]:
        fam_groups[p["family"]].append(p["id"])
    for fam in fam_groups:
        fam_groups[fam] = sorted(fam_groups[fam])

    test_families = {"EVALUATE+MULTIPLY", "MOVE+IF+ADD"}
    validation_families_full = {"LEVEL88+EVALUATE"}
    validation_families_partial = {"OCCURS+PERFORM_VARYING+IF": 2}

    for fam, ids in fam_groups.items():
        if fam in test_families:
            test.extend(ids)
        elif fam in validation_families_full:
            validation.extend(ids)
        elif fam in validation_families_partial:
            n = validation_families_partial[fam]
            validation.extend(ids[:n])
            train.extend(ids[n:])
        else:
            train.extend(ids)

    return train, validation, test


def main():
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    for split in ("train", "validation", "test"):
        (DATASET_ROOT / split).mkdir(parents=True, exist_ok=True)

    all_results = []
    rejected = []
    accepted_pairs_meta = []
    accepted_by_id = {}

    for pair in PAIRS:
        result, java_class_name, cobol_stdout = verify_pair(pair)
        all_results.append(result)
        if result["pair_oracle_pass"]:
            accepted_pairs_meta.append({"id": pair["id"], "family": pair["family"], "layer": pair["layer"],
                                         "long_dependency_chars": pair.get("long_dependency_chars", 0)})
            accepted_by_id[pair["id"]] = (pair, java_class_name, cobol_stdout)
        else:
            rejected.append(result)

    train_ids, val_ids, test_ids = assign_split(accepted_pairs_meta)

    split_of = {}
    for i in train_ids:
        split_of[i] = "train"
    for i in val_ids:
        split_of[i] = "validation"
    for i in test_ids:
        split_of[i] = "test"

    manifest = []
    for pid, (pair, java_class_name, cobol_stdout) in accepted_by_id.items():
        split = split_of.get(pid)
        if split is None:
            continue  # should not happen; every accepted id must be assigned
        split_dir = DATASET_ROOT / split / pid
        split_dir.mkdir(parents=True, exist_ok=True)
        (split_dir / "Input.cob").write_text(pair["cobol"], encoding="utf-8")
        (split_dir / f"{java_class_name}.java").write_text(pair["java"], encoding="utf-8")
        (split_dir / "oracle_stdout.bin").write_bytes(cobol_stdout)
        meta = {
            "id": pid, "family": pair["family"], "layer": pair["layer"], "split": split,
            "java_class_name": java_class_name, "reference_target_author": "CLAUDE_CODE",
            "long_dependency_chars": pair.get("long_dependency_chars", 0),
            "cobol_sha256": hashlib.sha256(pair["cobol"].encode()).hexdigest(),
            "java_sha256": hashlib.sha256(pair["java"].encode()).hexdigest(),
            "oracle_stdout_sha256": hashlib.sha256(cobol_stdout).hexdigest(),
        }
        json.dump(meta, open(split_dir / "meta.json", "w"), indent=2)
        manifest.append(meta)

    with open(DATASET_ROOT / "manifest.jsonl", "w", encoding="utf-8") as f:
        for m in manifest:
            f.write(json.dumps(m) + "\n")

    # Quality gate CSV
    gate_path = EXP_ROOT / "10_reports" / "bootstrap_step_b2_dataset_quality_gate.csv"
    with gate_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "layer", "cobol_compile", "cobol_execute", "java_compile",
                     "java_execute", "behavior_equivalent", "pair_oracle_pass"])
        for r in all_results:
            w.writerow([r["id"], r["family"], r["layer"], r["cobol_compile"], r["cobol_execute"],
                        r["java_compile"], r["java_execute"], r["behavior_equivalent"], r["pair_oracle_pass"]])

    rejected_path = EXP_ROOT / "10_reports" / "bootstrap_step_b2_rejected_pairs.csv"
    with rejected_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "layer", "cobol_compile", "cobol_execute", "java_compile",
                     "java_execute", "behavior_equivalent", "cobol_compile_stderr", "java_compile_stderr"])
        for r in rejected:
            w.writerow([r["id"], r["family"], r["layer"], r["cobol_compile"], r["cobol_execute"],
                        r["java_compile"], r["java_execute"], r["behavior_equivalent"],
                        r["cobol_compile_stderr"], r["java_compile_stderr"]])

    split_path = EXP_ROOT / "10_reports" / "bootstrap_step_b2_split.json"
    json.dump({
        "total_pairs_defined": len(PAIRS),
        "total_accepted": len(accepted_pairs_meta),
        "total_rejected": len(rejected),
        "train": sorted(train_ids), "validation": sorted(val_ids), "test": sorted(test_ids),
        "train_count": len(train_ids), "validation_count": len(val_ids), "test_count": len(test_ids),
    }, open(split_path, "w"), indent=2)

    print(f"TOTAL_DEFINED={len(PAIRS)} ACCEPTED={len(accepted_pairs_meta)} REJECTED={len(rejected)}")
    print(f"train={len(train_ids)} validation={len(val_ids)} test={len(test_ids)}")
    if rejected:
        print("REJECTED IDS:", [r["id"] for r in rejected])
    print("test ids:", sorted(test_ids))
    print(f"Wrote: {gate_path}\nWrote: {rejected_path}\nWrote: {split_path}")
    print(f"Wrote: {DATASET_ROOT / 'manifest.jsonl'}")


if __name__ == "__main__":
    main()
