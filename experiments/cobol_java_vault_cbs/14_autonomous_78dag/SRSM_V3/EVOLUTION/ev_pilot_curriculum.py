#!/usr/bin/env python3
"""RL-009 learnability pilot (diagnoses the task, not an architecture). T_GLOBAL on EV_DEV_train (363
positions), same 1024 examples, with a difficulty curriculum: epoch e trains only on examples with at most
e+1 high-difficulty factors (factor value 1); from epoch 6 on, all examples. The rest is the gen-1b rule
(validation = sha256 % 10 == 0, best epoch kept, patience 3 after a minimum of 8 epochs, cap 20).
Success criterion (frozen before running): EV_PROMO2 R1 >= 0.50 AND far content-following >= 0.50
(non-curriculum gen-1b T_GLOBAL: R1 0.259, far content-following 0.094).
Usage: python ev_pilot_curriculum.py DATA OUT
"""
import copy
import json
import math
import sys
import time
from pathlib import Path

import ev_run as R

V, N, torch = R.V, R.N, R.torch
ARM, MIN_E, MAX_E, PAT = "T_GLOBAL", 8, 20, 3


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data / "EV_DEV_train.jsonl")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model = R.make(ARM, tok.vocab_size)
    fit = [e for e in tr if not V.is_val(e)]
    val = [e for e in tr if V.is_val(e)]
    opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
    log = open(out / "PILOT_T_GLOBAL_curriculum.log", "w")
    best, best_state, best_ep, since, curve, t0 = -1.0, None, -1, 0, [], time.time()
    model.train()
    for ep in range(MAX_E):
        lim = ep + 1 if ep < 6 else 7
        stage = [e for e in fit if sum(e["factors"].values()) <= lim]
        ls = []
        for ex in stage:
            l = N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN)
            if l is None:
                continue
            if not math.isfinite(l):
                raise SystemExit("STOP: non-finite loss")
            ls.append(l)
        acc = V.val_accuracy(model, tok, val)
        curve.append({"epoch": ep, "max_high_factors": lim, "n_stage": len(stage), "mean_loss": sum(ls) / len(ls), "val_acc": acc, "elapsed_s": round(time.time() - t0)})
        log.write(json.dumps(curve[-1]) + "\n"); log.flush()
        if acc > best:
            best, best_state, best_ep, since = acc, copy.deepcopy(model.state_dict()), ep, 0
        else:
            since += 1
            if ep + 1 >= MIN_E and since >= PAT:
                break
    model.load_state_dict(best_state)
    model.eval(); torch.set_num_threads(1)
    promo = [json.loads(l) for l in open(data / "EV_PROMO2_test.jsonl")]
    preds = [R.predict(model, tok, r["rendered_input"])[0] for r in promo]
    comp = [(p, r) for p, r in zip(preds, promo) if r["factors"]["F"] == 0]
    inc = [(p, r) for p, r in zip(preds, promo) if r["factors"]["F"] == 1]
    r1 = sum(p == r["label"] for p, r in comp) / len(comp)
    r2 = sum(p == r["label"] for p, r in inc) / len(inc)
    pr = R.probes(ARM, model, tok, promo)
    res = {"artifact": "RL009_LEARNABILITY_PILOT", "arm": ARM, "curriculum": "epoch e: <= e+1 high factors; all from epoch 6",
           "epochs_run": len(curve), "best_epoch": best_ep, "best_val_acc": best, "promo_R1": r1, "promo_R2": r2,
           "far_content_following": pr["far_content_following"], "baseline_no_curriculum": {"R1": 0.259, "R2": 0.939, "far_content_following": 0.094},
           "success_criterion": "R1 >= 0.50 and far_content_following >= 0.50",
           "verdict": "LEARNABLE_WITH_CURRICULUM" if (r1 >= 0.50 and pr["far_content_following"] >= 0.50) else "NOT_LEARNABLE_AT_THIS_SCALE",
           "curve": curve, "runner_sha256": N.sha(__file__)}
    (out / "RL009_PILOT_RESULT.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("epochs_run", "best_epoch", "best_val_acc", "promo_R1", "promo_R2", "far_content_following", "verdict")}))


if __name__ == "__main__":
    main()
