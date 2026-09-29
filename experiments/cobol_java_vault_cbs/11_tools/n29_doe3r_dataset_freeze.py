#!/usr/bin/env python3
"""DOE-3R Step 1 - freeze the canonical dataset for the Residual SRSM
Architecture Value screening (Engine Variant x Context Budget). Hashes
every artifact that must be held IDENTICAL across all 6 DOE-3R cells
(3 engine variants x 2 context budgets) so a later re-run or audit can
verify nothing silently drifted between cells.

Deliberately reuses the EXACT smoke-scale tokenizer/corpus-subset
convention (N_SMOKE=686, seed=20260927, MAX_LEN=1500) established by
N29-IMB-02/N29-SAFE-01 and used unchanged through D020-D066, for direct
comparability with the entire prior evidence base - this is not a new
design choice, it is continuity with 47+ D-numbered experiments already
run on this exact corpus/tokenizer pairing.
"""
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from n28_train_structured import load_corpus, build_vocab  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN, N_SMOKE  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_SRSM_RESIDUAL")
OUT = DOE_ROOT / "01_DATASET_FREEZE" / "DOE3R_dataset_freeze_manifest.json"

N26_PATH = FACT_GRAPH / "N26_teacher_corpus.jsonl"
N28_PATH = FACT_GRAPH / "N28_rendered_corpus.jsonl"
SPLIT_SEED = 20260927


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    n26_sha = sha256_file(N26_PATH)
    n28_sha = sha256_file(N28_PATH)

    all_examples = load_corpus()
    by_split = {}
    for e in all_examples:
        by_split.setdefault(e.get("split"), 0)
        by_split[e.get("split")] += 1

    by_family = {}
    for e in all_examples:
        fam = e.get("error_type") or e.get("decision") or "UNKNOWN"
        by_family.setdefault(fam, 0)
        by_family[fam] += 1

    train_examples = [e for e in all_examples if e.get("split") == "train"]
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(train_examples)
    within_len = [e for e in train_examples if len(e["rendered_input"]) <= MAX_LEN]
    smoke_set = within_len[:N_SMOKE]
    smoke_ids = sorted(e["example_id"] for e in smoke_set)
    smoke_ids_sha = hashlib.sha256(json.dumps(smoke_ids).encode("utf-8")).hexdigest()

    vocab = build_vocab([ex["rendered_input"] for ex in smoke_set])
    vocab_size = vocab.vocab_size
    vocab_repr = sorted(vocab.char_to_idx.items())
    vocab_sha = hashlib.sha256(json.dumps(vocab_repr, sort_keys=True).encode("utf-8")).hexdigest()

    ckpt_sha = sha256_file(CKPT_PATH) if CKPT_PATH.exists() else None

    manifest = {
        "node": "DOE-3R-STEP-1", "task": "CANONICAL_DATASET_FREEZE",
        "n26_teacher_corpus_sha256": n26_sha,
        "n26_line_count": sum(1 for _ in open(N26_PATH, encoding="utf-8")),
        "n28_rendered_corpus_sha256": n28_sha,
        "n28_line_count": sum(1 for _ in open(N28_PATH, encoding="utf-8")),
        "split_counts": by_split,
        "family_counts": by_family,
        "tokenizer_config": {
            "n_smoke": N_SMOKE, "split_seed": SPLIT_SEED, "max_len": MAX_LEN,
            "smoke_set_size": len(smoke_set), "vocab_size": vocab_size,
        },
        "smoke_set_example_ids_sha256": smoke_ids_sha,
        "vocab_sha256": vocab_sha,
        "reference_checkpoint": {"path": str(CKPT_PATH), "sha256": ckpt_sha,
                                  "note": "N29-SAFE-01 - reference only, DOE-3R trains fresh models per engine variant, does NOT reuse this checkpoint's weights"},
        "frozen_invariants_for_all_6_DOE3R_cells": [
            "N26_teacher_corpus.jsonl content (sha256 above)",
            "N28_rendered_corpus.jsonl content (sha256 above)",
            "program-level train/val/test split assignment (inherited from N26)",
            "tokenizer/vocab (built once from this exact smoke_set, reused verbatim across all 6 cells)",
            "MAX_LEN=1500 token/char cutoff",
            "N_SMOKE=686 training example count and its exact seed-20260927 selection",
        ],
        "note": ("Continuity choice, not a new experimental decision: reuses the exact "
                 "smoke-scale corpus/tokenizer convention established by N29-IMB-02 and "
                 "used unchanged through every D-numbered experiment in this trial "
                 "(D020-D066), so DOE-3R's engine-variant comparison is not confounded "
                 "by ALSO changing corpus scale at the same time. A future larger-corpus "
                 "DOE is a separate, independently-motivated experiment, not bundled here."),
    }
    DOE_ROOT.joinpath("01_DATASET_FREEZE").mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("family_counts",)}, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
