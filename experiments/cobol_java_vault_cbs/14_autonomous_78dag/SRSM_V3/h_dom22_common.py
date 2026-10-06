#!/usr/bin/env python3
"""H-DOM22 shared constants and frozen-artifact access.

Pure standard library (no torch/numpy) so the readiness checker, data audit
and metric engine run on any interpreter. The frozen DOE-3R corpus is read
from immutable git blob objects (pinned by blob id AND verified against the
DOE-3R freeze manifest's sha256), never from the working tree, because the
working-tree FACT_GRAPH corpus has drifted since the DOE-3R freeze.
"""
from __future__ import annotations

import hashlib
import json
import random
import string
import subprocess
from pathlib import Path

SRSM_V3 = Path(__file__).resolve().parent
DAG_ROOT = SRSM_V3.parent                       # 14_autonomous_78dag
CBS_ROOT = DAG_ROOT.parent                      # experiments/cobol_java_vault_cbs
REPO_ROOT = CBS_ROOT.parent.parent              # SRSMv2_COBOL_JAVA_TRIAL
H_DOM22_DIR = SRSM_V3 / "H_DOM22"

FORBIDDEN_REPO_NAME = "SRSMv2"                  # the original repository must never be touched

PREREG_PATH = SRSM_V3 / "H_DOM22_PREREG.json"
THRESHOLDS_PATH = SRSM_V3 / "H_DOM22_THRESHOLDS.json"
READINESS_PATH = SRSM_V3 / "H_DOM22_READINESS.json"
DATA_AUDIT_PATH = SRSM_V3 / "H_DOM22_DATA_AUDIT.json"
CHAMPIONS_PATH = SRSM_V3 / "H_DOM22_CHAMPIONS.json"
CODE_MANIFEST_PATH = SRSM_V3 / "H_DOM22_CODE_MANIFEST.json"
OBS_SCHEMA_PATH = SRSM_V3 / "H_DOM22_OBSERVATION.schema.json"
RESULTS_JSON_PATH = SRSM_V3 / "H_DOM22_RESULTS.json"
RESULTS_CSV_PATH = SRSM_V3 / "H_DOM22_RESULTS.csv"

DOE3R_MANIFEST = DAG_ROOT / "DOE_SRSM_RESIDUAL" / "01_DATASET_FREEZE" / "DOE3R_dataset_freeze_manifest.json"
DOE3R_SCREENING = DAG_ROOT / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "DOE3R_screening_result.json"
DOE3R_CKPT_ROOT = CBS_ROOT / "12_checkpoints" / "doe3r"
DOE4F_PAIRS = DAG_ROOT / "DOE_DOM22_FACTORIAL" / "01_DATASET" / "DOE4F_stage1_dataset.jsonl"
DOE5G_DATASET = DAG_ROOT / "DOE_DOM22_GRAPH" / "01_DATASET" / "DOE5G_g17_g19_dataset.jsonl"
DOE5G_SCHEMA = DAG_ROOT / "DOE_DOM22_GRAPH" / "00_PREREG" / "DOE5G_relation_schema.json"
DOE5G_GRAPH = DAG_ROOT / "DOE_DOM22_GRAPH" / "01_DATASET" / "DOE5G_verified_graph.json"

FACT_GRAPH_REL = "experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH"
# Immutable git blob ids of the DOE-3R-frozen corpus (verified against the
# DOE-3R manifest sha256 on every load).
FROZEN_BLOBS = {
    "N26_teacher_corpus.jsonl": "9a96d46a4fd3c0fe3ec8e109950eab36659008cd",
    "N28_rendered_corpus.jsonl": "2141d671da27ecfa4823a069e093c292dcca05c0",
}

# DOE-3R protocol constants (copied from n29_safe01_train.py / n29_doe3r_screening.py;
# re-verified against the DOE-3R manifest by the readiness checker).
DOE3R_SPLIT_SEED = 20260927
DOE3R_MAX_LEN = 1500
DOE3R_N_SMOKE = 686
DOE3R_ENGINES = ["SRSM_FIXED_SOFTMAX", "SRSM_FIXED_SOFTMAXFREE", "TRANSFORMER_CONTROL"]
DOE3R_BUDGETS = [16, 32]
SRSM_ENGINES = ["SRSM_FIXED_SOFTMAX", "SRSM_FIXED_SOFTMAXFREE"]
TRANSFORMER_ENGINES = ["TRANSFORMER_CONTROL"]

TEST_IDS = [f"T{i:02d}" for i in range(1, 23)]
STATUSES = ["SRSM_WIN", "TRANSFORMER_WIN", "NO_MEANINGFUL_DIFFERENCE", "INCONCLUSIVE", "BLOCKED"]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    out = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def git_blob_bytes(blob_id: str) -> bytes:
    out = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "blob", blob_id],
                         capture_output=True, check=True)
    return out.stdout


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: Path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class FrozenCorpusError(RuntimeError):
    pass


def load_frozen_corpus(name: str = "N28_rendered_corpus.jsonl"):
    """Return (records, sha256) for the DOE-3R-frozen corpus, from the pinned git blob.

    Raises FrozenCorpusError if the blob's sha256 differs from the DOE-3R manifest.
    """
    manifest = load_json(DOE3R_MANIFEST)
    key = {"N26_teacher_corpus.jsonl": "n26_teacher_corpus_sha256",
           "N28_rendered_corpus.jsonl": "n28_rendered_corpus_sha256"}[name]
    data = git_blob_bytes(FROZEN_BLOBS[name])
    digest = sha256_bytes(data)
    if digest != manifest[key]:
        raise FrozenCorpusError(f"{name}: blob sha256 {digest} != DOE-3R manifest {manifest[key]}")
    records = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    return records, digest


def doe3r_smoke_set(records):
    """Exact DOE-3R smoke-set selection (n29_doe3r_screening.main)."""
    train = [e for e in records if e.get("split") == "train"]
    rng = random.Random(DOE3R_SPLIT_SEED)
    rng.shuffle(train)
    within = [e for e in train if len(e["rendered_input"]) <= DOE3R_MAX_LEN]
    return within[:DOE3R_N_SMOKE]


def doe3r_vocab(smoke_set):
    """Exact n28_train_structured.build_vocab character vocabulary."""
    pool = "".join(ex["rendered_input"] for ex in smoke_set)
    pool += "<COBOL></COBOL><LOCAL_FACTS></LOCAL_FACTS><DECIDE>"
    pool += string.ascii_letters + string.digits + string.punctuation + " \n\t"
    return sorted(set(pool))


def vocab_sha256(vocab) -> str:
    char_to_idx = {ch: i for i, ch in enumerate(vocab)}
    return sha256_bytes(json.dumps(sorted(char_to_idx.items()), sort_keys=True).encode("utf-8"))


def smoke_ids_sha256(smoke_set) -> str:
    ids = sorted(e["example_id"] for e in smoke_set)
    return sha256_bytes(json.dumps(ids).encode("utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, sort_keys=False)
        f.write("\n")
