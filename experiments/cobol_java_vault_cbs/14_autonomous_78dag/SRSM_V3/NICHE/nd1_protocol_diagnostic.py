#!/usr/bin/env python3
"""NICHE-D2 diagnostic (NOT a Stage A result): is the DOE-3R training protocol able to make the
skeleton use its input on the trivial N02 task? T_LOCAL only, train on N02 train, evaluate the d=0 and
d=4 test levels. Variants differ ONLY in learning rate / epochs. Output: accuracy and score spread."""
import json
import statistics as st
import sys
from pathlib import Path

import niche_run as R

torch = R.torch
out_dir = Path(sys.argv[1]); out_dir.mkdir(parents=True, exist_ok=True)
data = Path(__file__).resolve().parent / "DATA"
tr = [json.loads(l) for l in open(data / "N02_train.jsonl")]
te = [json.loads(l) for l in open(data / "N02_test.jsonl") if json.loads(l)["factors"]["distractors"] <= 4]
tok = R.build_vocab([e["rendered_input"] for e in tr])
ns = R.SAFETY_VOCAB.index("NOT_SAFE_TO_ACCEPT")
res = {}
for name, lr, epochs in (("lr1e-3_ep5_baseline", 1e-3, 5), ("lr3e-4_ep5", 3e-4, 5), ("lr1e-4_ep5", 1e-4, 5), ("lr1e-3_ep15", 1e-3, 15)):
    model, _ = R.make("T_LOCAL", tok.vocab_size)
    opt = R.configure_optimizers(model, learning_rate=lr, weight_decay=R.WD, betas=R.BETAS)
    model.train()
    for ep in range(epochs):
        for ex in tr:
            R.training_step(model, opt, tok, ex, max_len=R.MAX_LEN)
    model.eval()
    scores, correct = [], []
    for ex in te:
        ids = tok.encode(ex["rendered_input"])
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        p = float(torch.softmax(o["safety_logits"].reshape(-1), -1)[ns])
        scores.append(p); correct.append((p > 0.5) == (ex["decision"] != "ACCEPT"))
    res[name] = {"acc_d0_d4": sum(correct) / len(correct), "score_sd": st.pstdev(scores), "score_mean": st.mean(scores)}
    print(name, res[name], flush=True)
(out_dir / "ND2_PROTOCOL_DIAGNOSTIC.json").write_text(json.dumps(res, indent=1))
