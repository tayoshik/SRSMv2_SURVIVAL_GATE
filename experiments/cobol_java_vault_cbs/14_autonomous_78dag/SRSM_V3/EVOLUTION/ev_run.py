#!/usr/bin/env python3
"""Evolution Lab discovery run for one arm: train on EV_DEV (ARH-v2 convergence control, cap 10 epochs),
evaluate once on EV_PROMO + twins, and run the arm's mechanism probes / causal ablations.

Arms: S_STAR, SF2, T_GLOBAL, T_LOCAL (controls, exactly the ARH constructions) and CAND_SF2_00x
(the SF2 model with every block attention replaced by the candidate class, loaded from SF2's initial
weights with strict=False, so each candidate starts at exactly SF2's function).
Usage: python ev_run.py train|eval ARM DATA_DIR OUT_DIR
"""
from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ARH" / "V2"))
sys.path.insert(0, str(HERE))
import arh_run_v2 as V  # noqa: E402
from ev_candidates import CANDIDATES  # noqa: E402

A, N, torch = V.A, V.N, V.torch
V.MAX_EPOCHS = 10
TASK = "EV"


def make(arm, vocab):
    if arm not in CANDIDATES:
        return A.make(arm, vocab)[0]
    model, _ = A.make("SF2", vocab)
    for b in model.structured.model.blocks:
        old = b.attention
        new = CANDIDATES[arm](old.d_model, old.n_heads, window=old.window, topk=old.topk, dropout=old.drop.p)
        new.load_state_dict(old.state_dict(), strict=False)
        b.attention = new
    return model


def predict(model, tok, text):
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    ids = tok.encode(text)
    with torch.no_grad():
        o, _ = model(torch.tensor([ids]), len(ids) - 1)
    p_yes = float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe])
    p_open = float(torch.softmax(o["substage_logits"].reshape(-1), -1)[1])
    return ("YES" if p_yes > 0.5 else "INSUFFICIENT_EVIDENCE" if p_open > 0.5 else "NO"), p_yes


def far_swap(ex):
    """Content-swap of the decisive history: E0 -> flip R2 verb s<->c; E1G0 -> flip R1 verb; E1G1 -> R1 actor := R2 actor or a new one."""
    t, (p1, p2) = ex["rendered_input"], ex["relevant_lines"]
    f = ex["factors"]
    if f["E"] == 0:
        p, v = p2, t[6 * p2 + 2]
        return t[:6 * p + 2] + {"s": "c", "c": "s"}.get(v, v) + t[6 * p + 3:]
    if f["G"] == 0:
        v = t[6 * p1 + 2]
        return t[:6 * p1 + 2] + {"s": "c", "c": "s"}.get(v, v) + t[6 * p1 + 3:]
    a2 = t[6 * p2:6 * p2 + 2]
    a1 = t[6 * p1:6 * p1 + 2]
    new = a2 if a1 != a2 else "ZZ"  # generated IDs never repeat a letter, so ZZ is never the subject or R2's actor
    return t[:6 * p1] + new + t[6 * p1 + 2:]


def probes(arm, model, tok, rows):
    """Mechanism probes on complete-evidence promo items (label-blind interventions)."""
    out = {}
    comp = [r for r in rows if r["factors"]["F"] == 0]
    far = [r for r in comp if r["factors"]["B"] == 1][:160]
    # content-following on far evidence: does the decision follow a decisive-content swap? (SF2-style evidence)
    follow = 0
    for r in far:
        p0, _ = predict(model, tok, r["rendered_input"])
        p1, _ = predict(model, tok, far_swap(r))
        follow += (p0 != p1)
    out["far_content_following"] = follow / max(1, len(far))
    blocks = [b.attention for b in model.structured.model.blocks]
    sub = comp[:200]
    if arm == "CAND_SF2_002":
        rho = {"NEAR": [], "FAR": []}
        for r in sub:
            predict(model, tok, r["rendered_input"])
            for a in blocks:
                rho["FAR" if r["factors"]["B"] else "NEAR"].append(float(a.last_rho[0, -1]))
        out["rho_decision_mean"] = {k: sum(v) / len(v) for k, v in rho.items() if v}
        out["rho_far_minus_near"] = out["rho_decision_mean"].get("FAR", 0) - out["rho_decision_mean"].get("NEAR", 0)
        saved = [a.rho_w.weight.data.clone() for a in blocks]
        for a in blocks:
            a.rho_w.weight.data.zero_()          # ablation: per-query gate -> its learned global bias only
        out["ablate_rho_acc"] = sum(predict(model, tok, r["rendered_input"])[0] == r["label"] for r in sub) / len(sub)
        for a, s in zip(blocks, saved):
            a.rho_w.weight.data.copy_(s)
    if arm == "CAND_SF2_003":
        out["beta_per_layer"] = [float(a.beta) for a in blocks]
        saved = [a.beta.data.clone() for a in blocks]
        eg = [r for r in sub if r["factors"]["E"] or r["factors"]["G"]]
        for a in blocks:
            a.beta.data.zero_()
        out["ablate_beta_acc_EG"] = sum(predict(model, tok, r["rendered_input"])[0] == r["label"] for r in eg) / len(eg)
        for a, s in zip(blocks, saved):
            a.beta.data.copy_(s)
        out["intact_acc_EG"] = sum(predict(model, tok, r["rendered_input"])[0] == r["label"] for r in eg) / len(eg)
    if arm == "CAND_SF2_004":
        pos, neg = [], []
        for r in sub[:60]:
            predict(model, tok, r["rendered_input"])
            pi = blocks[-1].last_polarity.reshape(-1)
            t = r["rendered_input"]
            for i in range(60):
                v = t[6 * i + 2]
                if v in "sp":
                    pos.append(float(pi[6 * i + 2]))
                elif v in "cn":
                    neg.append(float(pi[6 * i + 2]))
        auc = sum((a > b) + 0.5 * (a == b) for a in pos[:400] for b in neg[:400]) / max(1, len(pos[:400]) * len(neg[:400]))
        out["polarity_auc_last_layer"] = auc
        ch = [r for r in sub if r["factors"]["C"]]
        saved = [a.pol_out.weight.data.clone() for a in blocks]
        for a in blocks:
            a.pol_out.weight.data[:, a.d_model:] = 0   # ablation: remove the opposition stream
        out["ablate_opposition_acc_C"] = sum(predict(model, tok, r["rendered_input"])[0] == r["label"] for r in ch) / len(ch)
        for a, s in zip(blocks, saved):
            a.pol_out.weight.data.copy_(s)
        out["intact_acc_C"] = sum(predict(model, tok, r["rendered_input"])[0] == r["label"] for r in ch) / len(ch)
    return out


def main():
    mode, arm, data, out = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in open(data / "EV_DEV_train.jsonl")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model = make(arm, tok.vocab_size)
    ckpt = out / f"{TASK}_{arm}.pt"
    if mode == "train":
        return V.train(TASK, arm, model, tok, tr, ckpt, out)
    model.load_state_dict(torch.load(ckpt, map_location="cpu")["model_state"])
    torch.set_num_threads(1)
    model.eval()
    res = []
    for tag, fn in (("promo", "EV_PROMO_test.jsonl"), ("twins", "EV_PROMO_twins.jsonl")):
        for l in open(data / fn):
            ex = json.loads(l)
            t1 = time.perf_counter()
            pred, p_yes = predict(model, tok, ex["rendered_input"])
            res.append({"tag": tag, "scenario_id": ex["scenario_id"], "cell": ex.get("cell"), "family": ex["family"],
                        "factors": ex["factors"], "label": ex["label"], "pred": pred, "p_yes": p_yes,
                        "twin_of": ex.get("twin_of"), "latency_ms": (time.perf_counter() - t1) * 1e3})
    with open(out / f"{TASK}_{arm}_scores.jsonl", "w", newline="\n") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    promo = [json.loads(l) for l in open(data / "EV_PROMO_test.jsonl")]
    pr = probes(arm, model, tok, promo)
    meta = {"arm": arm, "probes": pr, "median_latency_ms": sorted(r["latency_ms"] for r in res)[len(res) // 2],
            "eval_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "parameters": sum(p.numel() for p in model.parameters()), "checkpoint_sha256": N.sha(ckpt), "runner_sha256": N.sha(__file__)}
    (out / f"{TASK}_{arm}_eval_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
