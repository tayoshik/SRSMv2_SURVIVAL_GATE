#!/usr/bin/env python3
"""DOE-N1 train / evaluate one arm (S_STAR, SF2, T_LOCAL, T_GLOBAL) on the unified generator.

Architectures: exactly ARH (arh_run.make; SF2 v1 dd5e6bd). Training: one model per arm on the
balanced full-factorial train mixture (FAM1+FAM2) with the ARH-v2 convergence control, unchanged
(arh_run_v2.train: 10% validation by sha256(scenario_id) % 10 == 0, best-epoch weights, patience 3,
cap 12 epochs, NICHE-D2 optimizer lr 1e-4, seed 20261008).
Evaluation: every frozen DOE cell (FAM3+FAM4) and the counterfactual twins; 3-way answer from the
existing heads (YES if P(SAFE) > 0.5, else OPEN if P(OPEN | not SAFE) > 0.5, else NO); CPU fp32,
batch 1, 1 thread.
Usage: python doe_n1_run.py train|eval ARM DATA_DIR OUT_DIR
"""
from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ARH" / "V2"))
import arh_run_v2 as V  # noqa: E402  (imports arh_run -> NICHE runner, isolated imports)

A, N, torch = V.A, V.N, V.torch
TASK = "N1"
LABELS = {"YES", "NO", "INSUFFICIENT_EVIDENCE"}


def evaluate(arm, model, tok, rows, ckpt, out_dir, tag):
    state = torch.load(ckpt, map_location="cpu")
    if state["arm"] != arm or state["task"] != TASK:
        raise SystemExit("STOP: checkpoint arm/task mismatch")
    model.load_state_dict(state["model_state"])
    torch.set_num_threads(1)
    model.eval()
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    res = []
    for ex in rows:
        ids = tok.encode(ex["rendered_input"])
        t1 = time.perf_counter()
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        ms = (time.perf_counter() - t1) * 1e3
        sl, ss = o["safety_logits"].reshape(-1), o["substage_logits"].reshape(-1)
        if not (torch.isfinite(sl).all() and torch.isfinite(ss).all()):
            raise SystemExit("STOP: non-finite logits")
        p_yes = float(torch.softmax(sl, -1)[safe])
        p_open = float(torch.softmax(ss, -1)[1])
        pred = "YES" if p_yes > 0.5 else ("INSUFFICIENT_EVIDENCE" if p_open > 0.5 else "NO")
        r = {k: ex.get(k) for k in ("scenario_id", "cell", "family", "label", "underlying", "factors",
                                     "relevant_lines", "evidence_distance", "twin_of")}
        r.update(p_yes=p_yes, p_open_given_not_yes=p_open, pred=pred, latency_ms=ms)
        res.append(r)
    with open(out_dir / f"{TASK}_{arm}_{tag}_scores.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    meta = {"arm": arm, "tag": tag, "n": len(rows), "threads": torch.get_num_threads(),
            "eval_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "median_latency_ms": sorted(r["latency_ms"] for r in res)[len(res) // 2],
            "checkpoint_sha256": N.sha(ckpt), "runner_sha256": N.sha(__file__)}
    (out_dir / f"{TASK}_{arm}_{tag}_eval_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta))


def main():
    mode, arm, data_dir, out_dir = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data_dir / "N1_train.jsonl", encoding="utf-8")]
    if "--limit" in sys.argv:  # smoke tests only
        tr = tr[:int(sys.argv[sys.argv.index("--limit") + 1])]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model, _ = A.make(arm, tok.vocab_size)
    ckpt = out_dir / f"{TASK}_{arm}.pt"
    if mode == "train":
        if "--max-epochs" in sys.argv:  # smoke tests only
            V.MAX_EPOCHS = int(sys.argv[sys.argv.index("--max-epochs") + 1])
        return V.train(TASK, arm, model, tok, tr, ckpt, out_dir)
    for tag, fname in (("test", "N1_test.jsonl"), ("twins", "N1_test_twins.jsonl")):
        rows = [json.loads(l) for l in open(data_dir / fname, encoding="utf-8")]
        if "--limit" in sys.argv:
            rows = rows[:int(sys.argv[sys.argv.index("--limit") + 1])]
        evaluate(arm, model, tok, rows, ckpt, out_dir, tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
