#!/usr/bin/env python3
"""RL-009b data-scaling pilot: is the DOE-N1 generator task data-limited for T_GLOBAL?
T_GLOBAL, no curriculum, 4096 fresh dev scenarios (full 2^7 factorial x 32, seeds EV-DEV4X-*), same 363-position
configuration and gen-1b rule (min 8 epochs, patience 3, cap 20). Success criterion (frozen before running, same as
RL-009): EV_PROMO2 R1 >= 0.50 AND far content-following >= 0.50.
Usage: python ev_pilot_scale.py DATA OUT
"""
import copy, itertools, json, math, random, sys, time
from pathlib import Path

import ev_data as E
import ev_run as R

G, V, N, torch = E.G, R.V, R.N, R.torch


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    rng, tr, k = random.Random("EV-DEV4X-train"), [], 0
    for combo in itertools.product((0, 1), repeat=7):
        lv = dict(zip(G.FACTORS, combo))
        for j in range(32):
            tr.append(G.scenario(rng, lv, ("FAM1", "FAM2")[j % 2], "train", "YES" if (j // 2) % 2 == 0 else "NO", f"EVD4-S{k:05d}")); k += 1
    random.Random("EV-DEV4X-train-order").shuffle(tr)
    promo = [json.loads(l) for l in open(data / "EV_PROMO2_test.jsonl")]
    assert not ({r["rendered_input"] for r in tr} & {r["rendered_input"] for r in promo})
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model = R.make("T_GLOBAL", tok.vocab_size)
    fit = [e for e in tr if not V.is_val(e)]; val = [e for e in tr if V.is_val(e)]
    opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
    log = open(out / "PILOT_T_GLOBAL_scale4x.log", "w")
    best, best_state, best_ep, since, curve, t0 = -1.0, None, -1, 0, [], time.time()
    model.train()
    for ep in range(20):
        ls = [l for l in (N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN) for ex in fit) if l is not None]
        if not all(math.isfinite(l) for l in ls):
            raise SystemExit("STOP: non-finite loss")
        acc = V.val_accuracy(model, tok, val)
        curve.append({"epoch": ep, "mean_loss": sum(ls) / len(ls), "val_acc": acc, "elapsed_s": round(time.time() - t0)})
        log.write(json.dumps(curve[-1]) + "\n"); log.flush()
        if acc > best:
            best, best_state, best_ep, since = acc, copy.deepcopy(model.state_dict()), ep, 0
        else:
            since += 1
            if ep + 1 >= 8 and since >= 3:
                break
    model.load_state_dict(best_state); model.eval(); torch.set_num_threads(1)
    preds = [R.predict(model, tok, r["rendered_input"])[0] for r in promo]
    comp = [(p, r) for p, r in zip(preds, promo) if r["factors"]["F"] == 0]; inc = [(p, r) for p, r in zip(preds, promo) if r["factors"]["F"] == 1]
    r1 = sum(p == r["label"] for p, r in comp) / len(comp); r2 = sum(p == r["label"] for p, r in inc) / len(inc)
    fc = R.probes("T_GLOBAL", model, tok, promo)["far_content_following"]
    res = {"artifact": "RL009B_SCALE_PILOT", "n_train": len(tr), "epochs_run": len(curve), "best_epoch": best_ep, "best_val_acc": best,
           "promo_R1": r1, "promo_R2": r2, "far_content_following": fc, "baseline_1024": {"R1": 0.259, "R2": 0.939, "far_content_following": 0.094},
           "verdict": "DATA_LIMITED_LEARNABLE_AT_4X" if (r1 >= 0.50 and fc >= 0.50) else "NOT_LEARNABLE_AT_4X", "curve": curve, "runner_sha256": N.sha(__file__)}
    (out / "RL009B_SCALE_RESULT.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("n_train", "epochs_run", "best_epoch", "best_val_acc", "promo_R1", "promo_R2", "far_content_following", "verdict")}))


if __name__ == "__main__":
    main()
