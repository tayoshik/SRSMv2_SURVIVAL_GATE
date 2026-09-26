#!/usr/bin/env python3
"""N04 - Provenance and Artifact Manifest. Hashes every checkpoint,
dataset file, and 11_tools script so later nodes can detect drift/
tampering and cite an exact input version, not a guessed one."""
import hashlib
import json
from pathlib import Path

EXP_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs")
OUT = EXP_ROOT / "14_autonomous_78dag" / "SOURCE_MANIFEST" / "N04_provenance_manifest.json"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_dir(root, glob_pat="*", exclude_dirs=("venv_bootstrap", "__pycache__")):
    entries = []
    if not root.exists():
        return entries
    for p in sorted(root.rglob(glob_pat)):
        if p.is_file() and not any(ex in p.parts for ex in exclude_dirs):
            entries.append({"path": str(p.relative_to(EXP_ROOT)), "size": p.stat().st_size, "sha256": sha256_file(p)})
    return entries


def main():
    manifest = {
        "checkpoints": manifest_dir(EXP_ROOT / "12_checkpoints", "*.pt"),
        "dataset_b2": manifest_dir(EXP_ROOT / "dataset_b2"),
        "dataset_b3_ir": manifest_dir(EXP_ROOT / "dataset_b3_ir"),
        "tools_scripts": manifest_dir(EXP_ROOT / "11_tools", "*.py"),
        "reports_key_jsons": [
            {"path": str(p.relative_to(EXP_ROOT)), "size": p.stat().st_size, "sha256": sha256_file(p)}
            for p in sorted((EXP_ROOT / "10_reports").glob("bootstrap_step_*.json"))
        ],
    }
    counts = {k: len(v) for k, v in manifest.items()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("counts:", counts)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
