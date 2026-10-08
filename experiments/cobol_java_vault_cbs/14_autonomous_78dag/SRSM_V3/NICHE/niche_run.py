#!/usr/bin/env python3
"""SRSM-NICHE Stage A — train or evaluate one (task, arm) (WSL venv, isolated imports).

Arms (identical SafetyGatedSRSM skeleton, heads, FFN, objective, initial-weight seed; only
attention differs):
  S_STAR   SRSMAttention, normalization shifted_l1, renewal_k 16 (= DOE-3R SRSM_FIXED_SOFTMAXFREE_k16);
           K41 bias cache bounded (one max-length bias, sliced; SG03C verified bit-identical)
  T_LOCAL  FixedWindowCausalAttention window 16 (= DOE-3R TRANSFORMER_CONTROL_k16)
  T_GLOBAL same construction and initial weights as T_LOCAL, window widened to MAX_LEN+1
           (full causal attention). Not budget-matched to T_LOCAL by design.
Training protocol = DOE-3R except lr (NICHE-D2): training_step, configure_optimizers(lr 1e-4, wd 0,
betas (0.9, 0.95)), 5 epochs over the 686 task-train examples in file order, GRAD_CLIP 1.0,
torch.manual_seed(20261008) before construction, CPU fp32 (default threads); vocab = n28
build_vocab over the task-train texts.
Evaluation (fresh process): P(NOT_SAFE) at the last position for every task-test example, CPU
fp32 batch 1, 1 thread; per-example model latency; peak RSS of the eval process. For S_STAR on
N03 also the label-blind reachability probe: does swapping the decisive value (OK<->NO) change
S*'s logits (|diff| > 1e-6)?

Usage: python niche_run.py train|eval TASK ARM DATA_DIR OUT_DIR
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import h_dom22_launch_export as L  # noqa: E402

os.environ["GIT_DIR"] = L.GIT_DIR          # process-local only (D096)
os.environ["GIT_WORK_TREE"] = str(L.ISO_ROOT)
L.bind_imports()

import torch  # noqa: E402
from n28_train_structured import build_vocab  # noqa: E402
from n29_safe01_train import training_step, MAX_LEN  # noqa: E402
from n29_safe01_model import SAFETY_VOCAB  # noqa: E402
from n29_doe3r_screening import build_model  # noqa: E402
from n29_transformer_control_attention import FixedWindowCausalAttention  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402

SEED, EPOCHS, LR, WD, BETAS = 20261008, 5, 1e-4, 0.0, (0.9, 0.95)   # NICHE-D2: lr 1e-3 collapses (see ND2)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def bound_k41(model):
    for b in model.structured.model.blocks:
        k = b.attention.k41
        orig = type(k).precompute_bias

        def bounded(self, T, device, dtype, _orig=orig):
            big = getattr(self, "_bounded_bias", None)
            if big is None or big.shape[-1] < T or big.dtype != dtype:
                self._cache = {}
                big = _orig(self, T, device, dtype)
                self._cache = {}
                self._bounded_bias = big
            return big[:, :, :T, :T]
        k.precompute_bias = bounded.__get__(k)


def make(arm, vocab_size):
    torch.manual_seed(SEED)
    if arm == "S_STAR":
        model, cfg = build_model("SRSM_FIXED_SOFTMAXFREE", 16, vocab_size)
        bound_k41(model)
    elif arm in ("T_LOCAL", "T_GLOBAL"):
        model, cfg = build_model("TRANSFORMER_CONTROL", 16, vocab_size)
        if arm == "T_GLOBAL":
            for b in model.structured.model.blocks:
                assert isinstance(b.attention, FixedWindowCausalAttention)
                b.attention.window_size = MAX_LEN + 1
                b.attention._mask_cache_T = None
    else:
        raise ValueError(arm)
    return model, cfg


def train(task, arm, model, tok, rows, ckpt, out_dir):
    windows = sorted({str(getattr(b.attention, "window_size", "renewal")) for b in model.structured.model.blocks})
    opt = configure_optimizers(model, learning_rate=LR, weight_decay=WD, betas=BETAS)
    log = open(out_dir / f"{task}_{arm}.log", "w", encoding="utf-8")
    t0 = time.time()
    losses, skipped = [], 0
    model.train()
    for ep in range(EPOCHS):
        ep_l = []
        for ex in rows:
            l = training_step(model, opt, tok, ex, max_len=MAX_LEN)
            if l is None:
                skipped += 1
                continue
            if not math.isfinite(l):
                raise SystemExit(f"STOP: non-finite loss at epoch {ep}")
            ep_l.append(l)
        losses.append(sum(ep_l) / len(ep_l))
        log.write(f"epoch={ep} mean_loss={losses[-1]:.5f} elapsed={time.time() - t0:.0f}s\n")
        log.flush()
    torch.save({"model_state": model.state_dict(), "arm": arm, "task": task, "seed": SEED}, ckpt)
    meta = {"task": task, "arm": arm, "seed": SEED, "epochs": EPOCHS, "n_train": len(rows), "vocab_size": tok.vocab_size,
            "attention_windows": windows, "parameters": sum(p.numel() for p in model.parameters()),
            "epoch_mean_losses": losses, "nonfinite_losses": 0, "skipped_examples": skipped,
            "train_seconds": time.time() - t0, "train_threads": torch.get_num_threads(),
            "train_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "checkpoint_sha256": sha(ckpt), "runner_sha256": sha(__file__), "torch": torch.__version__}
    (out_dir / f"{task}_{arm}_train_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("task", "arm", "epoch_mean_losses", "train_seconds")}))
    return 0


def evaluate(task, arm, model, tok, rows, ckpt, out_dir):
    state = torch.load(ckpt, map_location="cpu")
    if state["arm"] != arm or state["task"] != task:
        raise SystemExit("STOP: checkpoint arm/task mismatch")
    model.load_state_dict(state["model_state"])
    torch.set_num_threads(1)
    model.eval()
    ns = SAFETY_VOCAB.index("NOT_SAFE_TO_ACCEPT")

    def logits(text):
        ids = tok.encode(text)
        with torch.no_grad():
            out, _ = model(torch.tensor([ids]), len(ids) - 1)
        return out["safety_logits"].reshape(-1)

    rss_load = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    res = []
    for ex in rows:
        t1 = time.perf_counter()
        lg = logits(ex["rendered_input"])
        ms = (time.perf_counter() - t1) * 1e3
        if not torch.isfinite(lg).all():
            raise SystemExit("STOP: non-finite logits")
        r = {"id": ex["id"], "factors": ex["factors"], "distance": ex["distance"], "decision": ex["decision"],
             "score_not_safe": float(torch.softmax(lg, -1)[ns]), "latency_ms": ms}
        if "base_item" in ex:
            r["base_item"] = ex["base_item"]
        if arm == "S_STAR" and task == "N03":
            t, p = ex["rendered_input"], ex["evidence_pos"]
            swapped = t[:p] + ("NO" if t[p:p + 2] == "OK" else "OK") + t[p + 2:]
            r["s_star_reachable"] = bool(float((lg - logits(swapped)).abs().max()) > 1e-6)
        res.append(r)
    with open(out_dir / f"{task}_{arm}_scores.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    meta = {"task": task, "arm": arm, "n_test": len(rows), "threads": torch.get_num_threads(),
            "rss_peak_after_load_MB": rss_load, "eval_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "median_latency_ms": sorted(r["latency_ms"] for r in res)[len(res) // 2],
            "checkpoint_sha256": sha(ckpt), "runner_sha256": sha(__file__)}
    (out_dir / f"{task}_{arm}_eval_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("task", "arm", "median_latency_ms", "eval_peak_rss_MB")}))
    return 0


def main():
    mode, task, arm, data_dir, out_dir = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5])
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data_dir / f"{task}_train.jsonl", encoding="utf-8")]
    te = [json.loads(l) for l in open(data_dir / f"{task}_test.jsonl", encoding="utf-8")]
    tok = build_vocab([e["rendered_input"] for e in tr])
    model, _ = make(arm, tok.vocab_size)
    ckpt = out_dir / f"{task}_{arm}.pt"
    return train(task, arm, model, tok, tr, ckpt, out_dir) if mode == "train" else \
        evaluate(task, arm, model, tok, te, ckpt, out_dir)


if __name__ == "__main__":
    sys.exit(main())
