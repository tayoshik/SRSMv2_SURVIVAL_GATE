#!/usr/bin/env python3
"""
Bootstrap Step B3 infrastructure validation + dataset_b3_ir builder.

For every one of the 100 Step B2 pairs (split UNCHANGED from Step B2):
  1. Extract reference CMIR from Input.cob (generate_reference_cmir.py -
     COBOL source only, never reads the .java reference - instructions
     section 19).
  2. Validate: parse + idempotence (cmir_validator.py).
  3. Emit deterministic Java from the reference CMIR (cmir_to_java.py).
  4. javac / java execute the emitted Java.
  5. Compare stdout+exit code against the REAL GnuCOBOL oracle_stdout.bin
     already captured in Step B2 (never against the old Java reference).

100/100 must pass every stage before any model training is attempted
(instructions section 22/26) - if not, this reports
B3_INFRASTRUCTURE_BLOCKED and stops.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate_reference_cmir import extract_cmir, CMIRExtractError  # noqa: E402
from cmir_validator import validate  # noqa: E402
from cmir_to_java import emit_java, CMIREmitError  # noqa: E402
from cmir_parser import CMIRParseError  # noqa: E402

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
DATASET_B2 = EXP_ROOT / "dataset_b2"
DATASET_B3 = EXP_ROOT / "dataset_b3_ir"
WORK_ROOT = EXP_ROOT / "09_logs" / "bootstrap_step_b3" / "ir_build"


def run(cmd, cwd, timeout=30):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, timeout=timeout)


def process_pair(split, pid):
    src_dir = DATASET_B2 / split / pid
    meta = json.load(open(src_dir / "meta.json"))
    cobol_text = (src_dir / "Input.cob").read_text(encoding="utf-8")
    oracle_stdout = (src_dir / "oracle_stdout.bin").read_bytes()

    result = {"id": pid, "family": meta["family"], "layer": meta.get("layer", "?"), "split": split}

    try:
        cmir_text, ast = extract_cmir(cobol_text)
        result["extract_ok"] = True
    except CMIRExtractError as e:
        result["extract_ok"] = False
        result["error"] = f"EXTRACT_FAIL: {e}"
        return result, None

    v = validate(cmir_text)
    result["parse_ok"] = v["parse_ok"]
    result["idempotent"] = v["idempotent"]
    if not (v["parse_ok"] and v["idempotent"]):
        result["error"] = v["error"]
        return result, None

    work = WORK_ROOT / pid
    work.mkdir(parents=True, exist_ok=True)

    try:
        java_src, class_name = emit_java(v["canonical"])
        result["emit_ok"] = True
    except (CMIREmitError, CMIRParseError) as e:
        result["emit_ok"] = False
        result["error"] = f"JAVA_EMIT_FAIL: {e}"
        return result, None

    java_path = work / f"{class_name}.java"
    java_path.write_text(java_src, encoding="utf-8")
    cp = run(["javac", java_path.name], cwd=work)
    result["javac_ok"] = cp.returncode == 0
    result["javac_stderr"] = cp.stderr.decode("utf-8", "replace")[:500]
    if not result["javac_ok"]:
        result["error"] = "JAVAC_FAIL"
        return result, None

    rp = run(["java", class_name], cwd=work)
    result["java_execute_ok"] = rp.returncode == 0
    (work / "stdout.bin").write_bytes(rp.stdout)
    behavior_equiv = (rp.stdout == oracle_stdout) and result["java_execute_ok"]
    result["behavior_equivalent"] = behavior_equiv
    if not behavior_equiv:
        result["error"] = "BEHAVIOR_MISMATCH"
        result["generated_stdout_hex"] = rp.stdout.hex()
        result["oracle_stdout_hex"] = oracle_stdout.hex()
        return result, v["canonical"]

    result["error"] = None
    return result, v["canonical"]


def main():
    for split in ("train", "validation", "test"):
        (DATASET_B3 / split).mkdir(parents=True, exist_ok=True)

    split_json = json.load(open(EXP_ROOT / "10_reports" / "bootstrap_step_b2_split.json"))
    all_results = []
    pass_count = 0

    for split in ("train", "validation", "test"):
        for pid in split_json[split]:
            result, canonical_cmir = process_pair(split, pid)
            all_results.append(result)
            all_pass = (result.get("extract_ok") and result.get("parse_ok") and result.get("idempotent")
                        and result.get("emit_ok") and result.get("javac_ok") and result.get("java_execute_ok")
                        and result.get("behavior_equivalent"))
            if all_pass:
                pass_count += 1
                out_dir = DATASET_B3 / split / pid
                out_dir.mkdir(parents=True, exist_ok=True)
                src_dir = DATASET_B2 / split / pid
                (out_dir / "source.cob").write_text((src_dir / "Input.cob").read_text(encoding="utf-8"), encoding="utf-8")
                (out_dir / "reference.cmir").write_text(canonical_cmir, encoding="utf-8")
                (out_dir / "oracle_stdout.bin").write_bytes((src_dir / "oracle_stdout.bin").read_bytes())
                meta = json.load(open(src_dir / "meta.json"))
                meta["reference_ir_author"] = "DETERMINISTIC_EXTRACTOR (generate_reference_cmir.py, COBOL source only, no Java read)"
                json.dump(meta, open(out_dir / "metadata.json", "w"), indent=2)

    total = len(all_results)
    print(f"TOTAL={total} PASS={pass_count} FAIL={total - pass_count}")
    for r in all_results:
        if r.get("error"):
            print(f"  FAIL {r['id']} ({r['family']}): {r['error']}")

    report_path = EXP_ROOT / "10_reports" / "bootstrap_step_b3_infrastructure_validation.json"
    json.dump({
        "total_pairs": total,
        "pass_count": pass_count,
        "fail_count": total - pass_count,
        "gate": "PASS" if pass_count == total else "B3_INFRASTRUCTURE_BLOCKED",
        "per_pair": all_results,
    }, open(report_path, "w", encoding="utf-8"), indent=2, default=str)
    print(f"Wrote: {report_path}")

    if pass_count != total:
        print("B3_INFRASTRUCTURE_BLOCKED")
        sys.exit(1)
    print("CMIR_REFERENCE_ORACLE: 100/100 PASS - infrastructure gate cleared")


if __name__ == "__main__":
    main()
