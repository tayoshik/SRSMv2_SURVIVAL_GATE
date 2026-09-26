#!/usr/bin/env python3
"""Phase A01 - Freeze SRSM Softmax seed1 (B3.2) result.

Hashes every artifact belonging to this specific run (checkpoint,
result JSON, learning curve, training log, every per-pair provenance.json
and generated.cmir under 05_srsm_output) into one manifest, so the run
is provably unchanged if referenced again later. This does NOT rerun or
retune anything - it is a read-only freeze of what already exists.
"""
import hashlib
import json
from pathlib import Path

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
OUT = EXP_ROOT / "14_autonomous_78dag" / "SOURCE_MANIFEST" / "A01_b3_2_softmax_seed1_freeze.json"

TARGETS = {
    "checkpoint": EXP_ROOT / "12_checkpoints" / "bootstrap_step_b3_2" / "srsm_seed1" / "checkpoint.pt",
    "result_json": EXP_ROOT / "10_reports" / "bootstrap_step_b3_2_srsm_seed1.json",
    "learning_curve": EXP_ROOT / "10_reports" / "bootstrap_step_b3_2_learning_curve_srsm_softmax_seed1.csv",
    "training_log": EXP_ROOT / "09_logs" / "bootstrap_step_b3_2" / "training_srsm_seed1.log",
    "training_script": EXP_ROOT / "11_tools" / "bootstrap_step_b3_2_train.py",
}
PER_PAIR_ROOT = EXP_ROOT / "05_srsm_output" / "bootstrap_step_b3_2" / "srsm_seed1"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    manifest = {"frozen_utc": "2026-09-26", "run": "SRSM Softmax seed1, Step B3.2 (scheduled sampling)"}
    core = {}
    for name, path in TARGETS.items():
        if path.exists():
            core[name] = {"path": str(path.relative_to(EXP_ROOT)), "size": path.stat().st_size, "sha256": sha256_file(path)}
        else:
            core[name] = {"path": str(path.relative_to(EXP_ROOT)), "status": "MISSING"}
    manifest["core_artifacts"] = core

    per_pair = []
    if PER_PAIR_ROOT.exists():
        for f in sorted(PER_PAIR_ROOT.rglob("*")):
            if f.is_file() and f.name != ".partial_generation.json":
                per_pair.append({"path": str(f.relative_to(EXP_ROOT)), "size": f.stat().st_size, "sha256": sha256_file(f)})
    manifest["per_pair_artifacts"] = per_pair
    manifest["per_pair_artifact_count"] = len(per_pair)
    manifest["freeze_hash"] = hashlib.sha256(
        json.dumps({"core": core, "per_pair": per_pair}, sort_keys=True).encode()).hexdigest()
    manifest["do_not_tune_note"] = "Per Phase A01 instruction: this run is NOT to be rerun/retuned to improve the result."

    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("core_artifacts:", {k: v.get("status", "OK") for k, v in core.items()})
    print("per_pair_artifact_count:", len(per_pair))
    print("freeze_hash:", manifest["freeze_hash"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
