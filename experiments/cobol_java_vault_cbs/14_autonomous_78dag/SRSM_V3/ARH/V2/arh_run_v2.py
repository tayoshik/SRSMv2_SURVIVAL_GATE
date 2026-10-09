#!/usr/bin/env python3
"""ARH Stage A v2 — convergence-controlled training + evaluation for one (task, arm).

Architectures and evaluation are exactly v1 (arh_run.make / arh_run.evaluate; arms S_STAR, SF2 v1,
T_LOCAL, T_GLOBAL; NICHE-D2 optimizer settings lr 1e-4, wd 0, betas (0.9, 0.95), GRAD_CLIP 1.0,
seed 20261008). Convergence control (identical for every arm):
  * validation = 10% of the train split, selected by sha256(unit) % 10 == 0 where unit = base_item
    for E04 sets, else scenario_id; the remaining 90% is used for training
  * after every epoch: 3-way accuracy on validation (same decision rule as evaluation)
  * keep the best epoch's weights (ties -> earlier epoch); stop after PATIENCE = 3 epochs without
    improvement or at MAX_EPOCHS = 12; the test split is evaluated once with the best weights
Usage: python arh_run_v2.py train|eval TASK ARM DATA_DIR OUT_DIR
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import arh_run as A  # noqa: E402  (v1 architectures + evaluation; binds isolated imports)

N, torch = A.N, A.torch
MAX_EPOCHS, PATIENCE, VAL_MOD = 12, 3, 10


def is_val(ex):
    unit = str(ex.get("base_item", ex["scenario_id"]))
    return int(hashlib.sha256(unit.encode()).hexdigest(), 16) % VAL_MOD == 0


def val_accuracy(model, tok, rows):
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    model.eval()
    ok = 0
    for ex in rows:
        ids = tok.encode(ex["rendered_input"])
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        if float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe]) > 0.5:
            pred = "YES"
        else:
            pred = "INSUFFICIENT_EVIDENCE" if float(torch.softmax(o["substage_logits"].reshape(-1), -1)[1]) > 0.5 else "NO"
        ok += pred == ex["label"]
    model.train()
    return ok / len(rows)


def train(task, arm, model, tok, rows, ckpt, out_dir):
    fit = [e for e in rows if not is_val(e)]
    val = [e for e in rows if is_val(e)]
    opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
    log = open(out_dir / f"{task}_{arm}.log", "w", encoding="utf-8")
    t0 = time.time()
    best, best_state, best_ep, since, curve = -1.0, None, -1, 0, []
    model.train()
    for ep in range(MAX_EPOCHS):
        ls = []
        for ex in fit:
            l = N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN)
            if l is None:
                continue
            if not math.isfinite(l):
                raise SystemExit(f"STOP: non-finite loss at epoch {ep}")
            ls.append(l)
        acc = val_accuracy(model, tok, val)
        curve.append({"epoch": ep, "mean_loss": sum(ls) / len(ls), "val_acc": acc, "elapsed_s": round(time.time() - t0)})
        log.write(json.dumps(curve[-1]) + "\n"); log.flush()
        if acc > best:
            best, best_state, best_ep, since = acc, copy.deepcopy(model.state_dict()), ep, 0
        else:
            since += 1
            if since >= PATIENCE:
                break
    model.load_state_dict(best_state)
    torch.save({"model_state": model.state_dict(), "arm": arm, "task": task, "seed": N.SEED}, ckpt)
    meta = {"task": task, "arm": arm, "seed": N.SEED, "n_fit": len(fit), "n_val": len(val), "max_epochs": MAX_EPOCHS,
            "patience": PATIENCE, "epochs_run": len(curve), "best_epoch": best_ep, "best_val_acc": best,
            "stopped": "early" if len(curve) < MAX_EPOCHS else "cap", "curve": curve,
            "train_seconds": time.time() - t0, "train_threads": torch.get_num_threads(),
            "train_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "parameters": sum(p.numel() for p in model.parameters()),
            "checkpoint_sha256": N.sha(ckpt), "runner_sha256": N.sha(__file__)}
    (out_dir / f"{task}_{arm}_train_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("task", "arm", "epochs_run", "best_epoch", "best_val_acc", "stopped")}))
    return 0


def main():
    mode, task, arm, data_dir, out_dir = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5])
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data_dir / f"{task}_train.jsonl", encoding="utf-8")]
    te = [json.loads(l) for l in open(data_dir / f"{task}_test.jsonl", encoding="utf-8")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model, _ = A.make(arm, tok.vocab_size)
    ckpt = out_dir / f"{task}_{arm}.pt"
    if mode == "train":
        return train(task, arm, model, tok, tr, ckpt, out_dir)
    return A.evaluate(task, arm, model, tok, te, ckpt, out_dir)


if __name__ == "__main__":
    sys.exit(main())
