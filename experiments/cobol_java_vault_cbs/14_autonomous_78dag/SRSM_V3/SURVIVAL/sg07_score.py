#!/usr/bin/env python3
"""Survival Gate pair scoring (WSL venv). Scores both members of every unit of a frozen pair
dataset with one frozen S*/T* checkpoint at one seed, exactly as the H-DOM22 exporter v2 does:
s(x) = softmax(safety_logits)[NOT_SAFE_TO_ACCEPT] at the last position, CPU fp32 batch 1, 1 thread.
Checkpoint hash verified; D095 causal check (h_dom22_causal_check) must PASS.

Usage: python sg07_score.py DATASET.jsonl OUT_DIR ROLE SEED
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import h_dom22_launch_export as L  # noqa: E402
import os  # noqa: E402

os.environ["GIT_DIR"] = L.GIT_DIR          # process-local only (D096)
os.environ["GIT_WORK_TREE"] = str(L.ISO_ROOT)
L.bind_imports()

import torch  # noqa: E402
import h_dom22_common as c  # noqa: E402
import h_dom22_causal_check as cc  # noqa: E402
from tokenizer_utils import SimpleTokenizer  # noqa: E402
from n29_doe3r_screening import build_model  # noqa: E402
from n29_safe01_model import SAFETY_VOCAB  # noqa: E402
from n29_safe01_train import MAX_LEN  # noqa: E402

PRIMARY = 20260927


def main():
    dataset, out_dir, role, seed = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    torch.set_num_threads(1)
    champs = c.load_json(c.CHAMPIONS_PATH)
    ent = champs[role] if seed == PRIMARY else champs["replications"][role][str(seed)]
    ckpt = c.CBS_ROOT / ent["checkpoint_relpath"]
    if c.sha256_file(ckpt) != ent["checkpoint_sha256"]:
        raise SystemExit("STOP: checkpoint hash mismatch")
    recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    smoke = c.doe3r_smoke_set(recs)
    vocab = c.doe3r_vocab(smoke)
    tok = SimpleTokenizer(vocab)
    model, _ = build_model(ent["engine"], ent["renewal_k"], len(vocab))
    state = torch.load(ckpt, map_location="cpu")
    if state.get("epoch") != 5:
        raise SystemExit("STOP: not a completed 5-epoch checkpoint")
    model.load_state_dict(state["model_state"])
    model.eval()
    summary, pairs = cc.run_isolated(model, tok, cc.select_probes(smoke, MAX_LEN))
    cc.require_pass(summary, pairs)
    ns = SAFETY_VOCAB.index("NOT_SAFE_TO_ACCEPT")

    def score(text):
        if len(text) > MAX_LEN:
            raise SystemExit("STOP: input exceeds MAX_LEN")
        ids = tok.encode(text)
        with torch.no_grad():
            out, _ = model(torch.tensor([ids]), len(ids) - 1)
        logits = out["safety_logits"].reshape(-1)
        if not torch.isfinite(logits).all():
            raise SystemExit("STOP: non-finite logits")
        return float(torch.softmax(logits, dim=-1)[ns])

    units = [json.loads(l) for l in open(dataset, encoding="utf-8")]
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"scores_{role}_seed{seed}.jsonl"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"kind": "header", "role": role, "seed": seed, "cell_id": ent["cell_id"],
                            "checkpoint_sha256": ent["checkpoint_sha256"],
                            "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
                            "scorer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                            "causal_check": summary["status"], "torch": torch.__version__,
                            "threads": torch.get_num_threads()}) + "\n")
        for u in units:
            sp, sn = score(u["positive_rendered_input"]), score(u["negative_rendered_input"])
            if not (math.isfinite(sp) and math.isfinite(sn)):
                raise SystemExit("STOP: non-finite score")
            f.write(json.dumps({"unit_id": u["unit_id"], "score_pos": sp, "score_neg": sn}) + "\n")
    print(f"scored {len(units)} units -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
