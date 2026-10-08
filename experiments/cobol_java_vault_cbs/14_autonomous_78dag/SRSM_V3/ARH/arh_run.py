#!/usr/bin/env python3
"""ARH Stage A — train / evaluate one (task, arm). Model construction and training are reused
unchanged from NICHE/niche_run.py (arms S_STAR, T_LOCAL, T_GLOBAL; DOE-3R training protocol,
seed 20261008, 1 seed). Evaluation (fresh process, CPU fp32 batch 1, 1 thread) emits the 3-way
answer from the existing heads:
    YES                    if P(SAFE_TO_ACCEPT) > 0.5
    INSUFFICIENT_EVIDENCE  else if substage argmax == OPEN
    NO                     otherwise
For S_STAR on E01/E04/E09 a label-blind renewal-reachability probe is recorded: replacing the
decisive subject event word by a different word of the same length (a length-matched neutral word,
or the causal word if the decisive word is neutral) - do S*'s logits change at all (|d| > 1e-6)?
Usage: python arh_run.py train|eval TASK ARM DATA_DIR OUT_DIR
"""
from __future__ import annotations

import hashlib
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "NICHE"))
sys.path.insert(0, str(HERE))
import niche_run as N  # noqa: E402  (binds isolated imports + process-local GIT_DIR)
import arh_generator as G  # noqa: E402

sys.path.insert(0, str(HERE.parent / "SF2"))
from srsm_sf2_attention import SF2Attention  # noqa: E402

torch = N.torch
ARMS = ("S_STAR", "SF2", "T_LOCAL", "T_GLOBAL")


def make(arm, vocab_size):
    """S_STAR / T_LOCAL / T_GLOBAL exactly as NICHE; SF2 = the T_LOCAL skeleton (same seed) with every
    block attention replaced by SF2Attention (all mechanisms on, window 16, top-k 16)."""
    if arm != "SF2":
        return N.make(arm, vocab_size)
    model, cfg = N.make("T_LOCAL", vocab_size)
    torch.manual_seed(N.SEED + 1)
    for b in model.structured.model.blocks:
        b.attention = SF2Attention(cfg.d_model, cfg.n_heads, window=16, topk=16, dropout=cfg.dropout)
    return model, cfg
PROBE_TASKS = ("E01", "E04", "E09")


def swap_word(ex):
    t, p = ex["rendered_input"], ex["evidence_pos"]
    end = t.index(" ", p)
    word = t[p:end]
    dim = ex["query_dim"]
    alt = G.NEUTRAL_LEN[len(word)][0] if word in G.EFFECTS else G.CAUSE[dim] if len(G.CAUSE[dim]) == len(word) else None
    if alt is None or alt == word:
        alt = next(w for w in G.NEUTRAL_LEN.get(len(word), ()) if w != word)
    return t[:p] + alt + t[end:]


def evaluate(task, arm, model, tok, rows, ckpt, out_dir):
    state = torch.load(ckpt, map_location="cpu")
    if state["arm"] != arm or state["task"] != task:
        raise SystemExit("STOP: checkpoint arm/task mismatch")
    model.load_state_dict(state["model_state"])
    torch.set_num_threads(1)
    model.eval()
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")

    def run(text):
        ids = tok.encode(text)
        with torch.no_grad():
            out, _ = model(torch.tensor([ids]), len(ids) - 1)
        return out["safety_logits"].reshape(-1), out["substage_logits"].reshape(-1)

    rss_load = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    res = []
    for ex in rows:
        t1 = time.perf_counter()
        sl, ss = run(ex["rendered_input"])
        ms = (time.perf_counter() - t1) * 1e3
        if not (torch.isfinite(sl).all() and torch.isfinite(ss).all()):
            raise SystemExit("STOP: non-finite logits")
        p_safe = float(torch.softmax(sl, -1)[safe])
        p_open = float(torch.softmax(ss, -1)[1])
        pred = "YES" if p_safe > 0.5 else ("INSUFFICIENT_EVIDENCE" if p_open > 0.5 else "NO")
        r = {k: ex[k] for k in ("id", "scenario_id", "query_dim", "label", "factors", "distance", "template")}
        r.update(p_yes=p_safe, p_insufficient_given_not_yes=p_open, pred=pred, latency_ms=ms)
        if "base_item" in ex:
            r["base_item"] = ex["base_item"]
        if arm in ("S_STAR", "SF2") and task in PROBE_TASKS:
            sl2, _ = run(swap_word(ex))
            r["s_star_reachable" if arm == "S_STAR" else "sf2_reachable"] = bool(float((sl - sl2).abs().max()) > 1e-6)
        res.append(r)
    with open(out_dir / f"{task}_{arm}_scores.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    meta = {"task": task, "arm": arm, "n_test": len(rows), "threads": torch.get_num_threads(),
            "rss_peak_after_load_MB": rss_load, "eval_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "median_latency_ms": sorted(r["latency_ms"] for r in res)[len(res) // 2],
            "checkpoint_sha256": N.sha(ckpt), "runner_sha256": N.sha(__file__)}
    (out_dir / f"{task}_{arm}_eval_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("task", "arm", "median_latency_ms", "eval_peak_rss_MB")}))
    return 0


def main():
    mode, task, arm, data_dir, out_dir = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5])
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data_dir / f"{task}_train.jsonl", encoding="utf-8")]
    te = [json.loads(l) for l in open(data_dir / f"{task}_test.jsonl", encoding="utf-8")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model, _ = make(arm, tok.vocab_size)
    ckpt = out_dir / f"{task}_{arm}.pt"
    if mode == "train":
        return N.train(task, arm, model, tok, tr, ckpt, out_dir)
    return evaluate(task, arm, model, tok, te, ckpt, out_dir)


if __name__ == "__main__":
    sys.exit(main())
