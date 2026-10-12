#!/usr/bin/env python3
"""G2-D1 diagnostic for H19 (GEN2_HYPOTHESES.md; verdict rule frozen at 84e395e).
Variants (same seed and init as their parents):
  S_STAR, SF2, T_GLOBAL                    references
  SF2_SOFTMAX_DIAG                         diagnostic only (not SoftmaxFree)
  CAND_SF2_005                             SF2 + sparsemax (prototype)
  SF2_V0INIT                               SF2 with far_gate = 0, mix = 0 (H16 control)
  SF2_CLASSBAL                             SF2 with class-balanced sampling (YES / NO oversampled x2; H18 control)
Measured on EV_DEV_train:
  init: score-path gradient norm per layer = ||dL/dW_q|| + ||dL/dW_k|| over 32 fit items (proxy for the
        gradient reaching the attention scores; SF2-family and T share the q/k projections)
  256 training steps (fit order, batch 1, NICHE-D2 optimiser): loss curve (mean of each 32 steps)
  after 256 steps: prediction distribution on the 82 validation items; collapsed = most common prediction >= 0.9
Verdict (frozen): H19 SUPPORTED if SF2 init gradient < 0.5 x T_GLOBAL's AND SF2_SOFTMAX_DIAG is not collapsed
while SF2 is collapsed. Otherwise H19 NOT_SUPPORTED (H16 / H18 controls are reported either way).
Usage: python g2_d1_diagnostic.py DATA OUT
"""
import collections
import json
import sys
from pathlib import Path

import ev_run as R
from ev_gen2 import GEN2, v0_init

V, N, A, torch = R.V, R.N, R.A, R.torch
VARIANTS = ("T_GLOBAL", "SF2", "S_STAR", "SF2_SOFTMAX_DIAG", "CAND_SF2_005", "SF2_V0INIT", "SF2_CLASSBAL")


def build(name, vocab):
    if name in GEN2:
        model = A.make("SF2", vocab)[0]
        for b in model.structured.model.blocks:
            old = b.attention
            new = GEN2[name](old.d_model, old.n_heads, window=old.window, topk=old.topk, dropout=old.drop.p)
            new.load_state_dict(old.state_dict())
            b.attention = new
        return model
    if name in ("SF2_V0INIT", "SF2_CLASSBAL"):
        m = A.make("SF2", vocab)[0]
        return v0_init(m) if name == "SF2_V0INIT" else m
    return A.make(name, vocab)[0]


def qk_grad(model, tok, items):
    """Accumulated decision-head loss gradient (safety + substage CE, as training_step) on the q / k projections."""
    import n29_safe01_train as T  # importable once ev_run has set up the isolated 11_tools path
    model.train()
    model.zero_grad()
    for ex in items:
        ids = tok.encode(ex["rendered_input"])
        o, _ = model(torch.tensor([ids]), len(ids) - 1)
        labs = T.example_labels(ex)
        loss = sum(torch.nn.functional.cross_entropy(o[k + "_logits"].unsqueeze(0), torch.tensor([labs[k]]))
                   for k in ("safety", "substage") if k in labs)
        loss.backward()
    grads = {i: float(b.attention.q_proj.weight.grad.norm() + b.attention.k_proj.weight.grad.norm())
             for i, b in enumerate(model.structured.model.blocks)}
    model.zero_grad()
    return grads


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data / "EV_DEV_train.jsonl")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    fit = [e for e in tr if not V.is_val(e)]
    val = [e for e in tr if V.is_val(e)]
    res = {}
    for name in VARIANTS:
        torch.manual_seed(N.SEED)
        model = build(name, tok.vocab_size)
        g = qk_grad(model, tok, fit[:32])
        steps = fit[:256]
        if name == "SF2_CLASSBAL":
            yn = [e for e in fit if e["label"] in ("YES", "NO")]
            steps = [x for pair in zip(fit[:128], yn[:128]) for x in pair]  # 256 steps, YES / NO oversampled
        opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
        model.train()
        losses = [N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN) for ex in steps]
        curve = [round(sum(losses[i:i + 32]) / 32, 4) for i in range(0, len(losses), 32)]
        model.eval()
        preds = collections.Counter(R.predict(model, tok, e["rendered_input"])[0] for e in val)
        top = preds.most_common(1)[0][1] / len(val)
        res[name] = {"init_qk_grad_per_layer": g, "init_qk_grad_mean": sum(g.values()) / len(g), "loss_curve_32": curve,
                     "val_pred_dist": dict(preds), "val_top_pred_frac": top, "collapsed": top >= 0.9,
                     "val_acc": sum(R.predict(model, tok, e["rendered_input"])[0] == e["label"] for e in val) / len(val)}
        print(name, json.dumps({k: res[name][k] for k in ("init_qk_grad_mean", "loss_curve_32", "val_top_pred_frac", "collapsed", "val_acc")}), flush=True)
    ratio = res["SF2"]["init_qk_grad_mean"] / res["T_GLOBAL"]["init_qk_grad_mean"]
    supported = ratio < 0.5 and res["SF2"]["collapsed"] and not res["SF2_SOFTMAX_DIAG"]["collapsed"]
    verdict = {"sf2_over_tglobal_init_grad": ratio, "H19": "SUPPORTED" if supported else "NOT_SUPPORTED",
               "H16_control_v0init_collapsed": res["SF2_V0INIT"]["collapsed"], "H18_control_classbal_collapsed": res["SF2_CLASSBAL"]["collapsed"],
               "CAND_SF2_005_collapsed": res["CAND_SF2_005"]["collapsed"]}
    (out / "G2_D1_RESULT.json").write_text(json.dumps({"artifact": "G2_D1_DIAGNOSTIC", "variants": res, "verdict": verdict,
                                                       "runner_sha256": N.sha(__file__)}, indent=1) + "\n")
    print("VERDICT", json.dumps(verdict))


if __name__ == "__main__":
    main()
