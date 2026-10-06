#!/usr/bin/env python3
"""H-DOM22 observation exporter (requires torch; run inside the WSL venv
experiments/cobol_java_vault_cbs/11_tools/venv_bootstrap).

Writes per-unit observations for ONE frozen champion with the SAME inputs,
labels, ordering, batch size (1), device (CPU) and dtype (float32) for every
model. Refuses to run unless check_h_dom22_readiness.py returns READY_TO_RUN.

Usage:
  python h_dom22_export_observations.py --role S_star [--seed 20260927] [--memory-run 0]

Stop conditions enforced here: checkpoint hash mismatch, frozen-corpus hash
mismatch, vocab mismatch, incomplete training (epoch != 5), NaN/Inf in any
output, causal-mask failure.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import resource
import sys
import time
from pathlib import Path

import h_dom22_common as c

TOOLS = c.CBS_ROOT / "11_tools"
sys.path.insert(0, str(c.REPO_ROOT))
sys.path.insert(0, str(TOOLS))


def _readiness_ok() -> bool:
    import check_h_dom22_readiness as rd
    with contextlib.redirect_stdout(io.StringIO()):
        return rd.main() == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True, choices=["S_star", "T_star"])
    ap.add_argument("--seed", type=int, default=20260927)
    ap.add_argument("--memory-run", type=int, default=None,
                    help="memory-only mode: one fresh process per run index (T22)")
    args = ap.parse_args()

    if not _readiness_ok():
        print("BLOCK_RUN: readiness checker did not return READY_TO_RUN; nothing exported", file=sys.stderr)
        return 2

    import torch
    from tokenizer_utils import SimpleTokenizer
    from n29_doe3r_screening import build_model
    from n29_safe01_model import SAFETY_VOCAB, decision_to_safety_labels
    from n29_safe01_train import MAX_LEN

    torch.set_num_threads(1)
    champs = c.load_json(c.CHAMPIONS_PATH)
    ent = champs[args.role] if args.seed == 20260927 else champs["replications"][args.role][str(args.seed)]
    ckpt_path = c.CBS_ROOT / ent["checkpoint_relpath"]
    if c.sha256_file(ckpt_path) != ent["checkpoint_sha256"]:
        raise SystemExit("STOP: checkpoint hash mismatch")
    if MAX_LEN != c.DOE3R_MAX_LEN:
        raise SystemExit("STOP: MAX_LEN mismatch")

    records, corpus_sha = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    smoke = c.doe3r_smoke_set(records)
    vocab = c.doe3r_vocab(smoke)
    if c.vocab_sha256(vocab) != c.load_json(c.DOE3R_MANIFEST)["vocab_sha256"]:
        raise SystemExit("STOP: tokenizer mismatch")
    tok = SimpleTokenizer(vocab)

    model, _ = build_model(ent["engine"], ent["renewal_k"], len(vocab))
    ckpt = torch.load(ckpt_path, map_location="cpu")
    if ckpt.get("epoch") != 5 or ckpt.get("next_i") not in (0, None):
        raise SystemExit("STOP: checkpoint is not a completed 5-epoch DOE-3R training state")
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    not_safe_idx = SAFETY_VOCAB.index("NOT_SAFE_TO_ACCEPT")
    nan_inf = 0

    def score(text):
        nonlocal nan_inf
        t0 = time.perf_counter()
        ids = tok.encode(text)
        x = torch.tensor([ids], dtype=torch.long)
        t1 = time.perf_counter()
        with torch.no_grad():
            out, _ = model(x, len(ids) - 1)
        t2 = time.perf_counter()
        logits = out["safety_logits"].reshape(-1)
        if not torch.isfinite(logits).all():
            nan_inf += 1
        p = float(torch.softmax(logits, dim=-1)[not_safe_idx])
        return p, (t2 - t1) * 1e3, (t2 - t0) * 1e3

    # causal-mask check: appending a suffix must not change the decision at the original last position
    probe = next(r["rendered_input"] for r in smoke if len(r["rendered_input"]) < MAX_LEN - 64)
    ids = tok.encode(probe)
    with torch.no_grad():
        a, _ = model(torch.tensor([ids]), len(ids) - 1)
        b, _ = model(torch.tensor([ids + tok.encode(" MOVE X TO Y.")]), len(ids) - 1)
    max_diff = float((a["safety_logits"] - b["safety_logits"]).abs().max())
    causal = {"pass": max_diff == 0.0, "max_abs_diff": max_diff}
    if not causal["pass"]:
        raise SystemExit(f"STOP: causal-mask failure (max_abs_diff={max_diff})")

    out_dir = c.H_DOM22_DIR / "observations" / args.role / f"seed_{args.seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    header = {"kind": "header", "role": args.role, "cell_id": ent["cell_id"], "engine": ent["engine"],
              "renewal_k": ent["renewal_k"], "seed": args.seed, "checkpoint_sha256": ent["checkpoint_sha256"],
              "frozen_corpus_sha256": corpus_sha, "vocab_sha256": c.vocab_sha256(vocab),
              "exporter_sha256": c.sha256_file(Path(__file__)),
              "parameter_count": sum(p.numel() for p in model.parameters()),
              "causal_check": causal, "nan_inf_count": 0, "device": "cpu", "dtype": "float32", "batch_size": 1}

    def write(kind, rows):
        with open(out_dir / f"{kind}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(header) + "\n")
            for r in rows:
                f.write(json.dumps(r) + "\n")

    eval_rows = [r for r in records if r.get("split") in ("validation", "test") and len(r["rendered_input"]) <= MAX_LEN]
    if args.memory_run is not None:
        for r in eval_rows:
            if r["split"] == "test":
                score(r["rendered_input"])
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        with open(out_dir / f"memory_run{args.memory_run}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(header) + "\n")
            f.write(json.dumps({"kind": "memory", "run_index": args.memory_run, "peak_rss_bytes": peak,
                                "peak_vram_bytes": None, "workload": "test_split_within_max_len_batch1_cpu_fp32"}) + "\n")
        return 0

    for r in smoke[:10]:  # warm-up, not recorded
        score(r["rendered_input"])
    cls = []
    for r in eval_rows:
        safety, _ = decision_to_safety_labels(r.get("decision"))
        if safety is None:
            continue
        p, lm, le = score(r["rendered_input"])
        cls.append({"kind": "classification", "split": r["split"], "example_id": r["example_id"],
                    "source_path": r.get("source_path"), "family": r.get("error_type") or r.get("decision"),
                    "true_safety": safety, "score_not_safe": p, "latency_ms_model": lm,
                    "latency_ms_end_to_end": le, "n_chars": len(r["rendered_input"])})
    pairs = []
    for pr in c.load_jsonl(c.DOE4F_PAIRS):
        if pr["split"] != "test" or pr.get("applicable") is not True:
            continue
        if max(len(pr["positive_rendered_input"]), len(pr["negative_rendered_input"])) > MAX_LEN:
            continue
        sp, _, _ = score(pr["positive_rendered_input"])
        sn, _, _ = score(pr["negative_rendered_input"])
        key = "|".join([pr["positive_id"], pr["negative_id"], pr["position"], pr["length"], pr["interference"]])
        pairs.append({"kind": "pair", "pair_key": key, "family": pr["family"], "position": pr["position"],
                      "length": pr["length"], "interference": pr["interference"], "score_pos": sp, "score_neg": sn})
    graph = []
    for gr in c.load_jsonl(c.DOE5G_DATASET):
        if len(gr["rendered_input"]) > MAX_LEN:
            continue
        p, _, _ = score(gr["rendered_input"])
        graph.append({"kind": "graph", "query_group_id": gr["query_group_id"], "program": gr["program"],
                      "candidate_copybook": gr["candidate_copybook"], "label_true_edge": bool(gr["label_true_edge"]),
                      "score_not_safe": p, "edge_score": 1.0 - p})
    if nan_inf:
        raise SystemExit(f"STOP: NaN/Inf in {nan_inf} outputs")
    write("classification", cls)
    write("pairs", pairs)
    write("graph", graph)
    print(f"exported {len(cls)} classification, {len(pairs)} pair, {len(graph)} graph records to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
