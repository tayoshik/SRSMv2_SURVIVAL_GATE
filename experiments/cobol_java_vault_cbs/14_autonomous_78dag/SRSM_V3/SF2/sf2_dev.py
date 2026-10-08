#!/usr/bin/env python3
"""SF2 development (train data ONLY; no ARH/NICHE test split is read).
ARH train splits are regenerated in memory; a fixed internal validation slice (scenario-hash 20%;
E04 by base_item) is held out from train. Protocol = NICHE-D2 (lr 1e-4, 5 epochs, seed 20261008).
Usage: python sf2_dev.py timing | python sf2_dev.py dev TASK [ARM]
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ARH"))
import arh_run as A  # noqa: E402
import arh_generator as G  # noqa: E402

N, torch = A.N, A.torch


def internal_split(rows):
    def key(r):
        k = str(r.get("base_item", r["scenario_id"]))
        return int(hashlib.sha256(k.encode()).hexdigest(), 16) % 5 == 0
    return [r for r in rows if not key(r)], [r for r in rows if key(r)]


def run_dev(task, arm):
    rows = G.build(task, "train")
    fit, val = internal_split(rows)
    tok = N.build_vocab([e["rendered_input"] for e in rows])
    model, _ = A.make(arm, tok.vocab_size)
    opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
    t0 = time.time()
    model.train()
    for ep in range(N.EPOCHS):
        for ex in fit:
            N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN)
    train_s = time.time() - t0
    model.eval()
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    by = {}
    for ex in val:
        ids = tok.encode(ex["rendered_input"])
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        ps = float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe])
        po = float(torch.softmax(o["substage_logits"].reshape(-1), -1)[1])
        pred = "YES" if ps > 0.5 else ("INSUFFICIENT_EVIDENCE" if po > 0.5 else "NO")
        k = json.dumps({x: y for x, y in ex["factors"].items() if x not in ("condition", "history")})
        by.setdefault(k, []).append(pred == ex["label"])
    res = {"task": task, "arm": arm, "n_fit": len(fit), "n_val": len(val), "train_seconds": round(train_s),
           "internal_val_accuracy": {k: round(sum(v) / len(v), 3) for k, v in sorted(by.items())}}
    print(json.dumps(res), flush=True)
    return res


if __name__ == "__main__":
    if sys.argv[1] == "timing":
        rows = G.build("E01", "train")
        tok = N.build_vocab([e["rendered_input"] for e in rows])
        for arm in ("SF2", "T_LOCAL"):
            model, _ = A.make(arm, tok.vocab_size)
            opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
            for L in (200, 600, 1100):
                ex = next(e for e in rows if len(e["rendered_input"]) >= L)
                t0 = time.time()
                for _ in range(3):
                    N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN)
                print(arm, len(ex["rendered_input"]), f"{(time.time() - t0) / 3:.2f}s/step", flush=True)
    else:
        res = run_dev(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "SF2")
        out = HERE / "DEV"
        out.mkdir(exist_ok=True)
        (out / f"dev_{res['task']}_{res['arm']}.json").write_text(json.dumps(res, indent=1))
