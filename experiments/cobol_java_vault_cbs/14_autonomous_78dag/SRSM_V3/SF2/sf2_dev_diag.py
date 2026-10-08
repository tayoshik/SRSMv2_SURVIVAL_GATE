#!/usr/bin/env python3
"""SF2 dev diagnostic for the E02 learnability failure (ARH train data + internal validation only).
Variants: all mechanisms on, and each single mechanism on alone (others off). Reports per-epoch loss,
internal-val accuracy and score SD (collapse indicator)."""
import json
import statistics as st
import sys

import sf2_dev as D

A, N, G, torch = D.A, D.N, D.G, D.torch
FLAGS = ("stream_regularity", "peak_cap", "salience_topk", "signed_dual", "state_channel")
rows = G.build("E02", "train")
fit, val = D.internal_split(rows)
tok = N.build_vocab([e["rendered_input"] for e in rows])
safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
variants = [("ALL", {f: True for f in FLAGS})] + [(f, {g: g == f for g in FLAGS}) for f in FLAGS]
for name, flags in variants[int(sys.argv[1]):int(sys.argv[2])]:
    model, cfg = N.make("T_LOCAL", tok.vocab_size)
    torch.manual_seed(N.SEED + 1)
    for b in model.structured.model.blocks:
        b.attention = A.SF2Attention(cfg.d_model, cfg.n_heads, window=16, topk=16, dropout=cfg.dropout, **flags)
    opt = N.configure_optimizers(model, learning_rate=N.LR, weight_decay=N.WD, betas=N.BETAS)
    losses = []
    for ep in range(N.EPOCHS):
        model.train()
        l = [N.training_step(model, opt, tok, ex, max_len=N.MAX_LEN) for ex in fit]
        losses.append(round(sum(x for x in l if x is not None) / len(fit), 4))
    model.eval()
    sc, ok = [], []
    for ex in val:
        ids = tok.encode(ex["rendered_input"])
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        p = float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe])
        sc.append(p)
        ok.append((p > 0.5) == (ex["label"] == "YES"))
    print(json.dumps({"variant": name, "losses": losses, "val_acc": round(sum(ok) / len(ok), 3),
                      "score_sd": round(st.pstdev(sc), 4)}), flush=True)
