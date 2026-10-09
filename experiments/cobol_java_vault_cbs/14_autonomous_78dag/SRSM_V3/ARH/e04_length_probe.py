#!/usr/bin/env python3
"""Hostile-review probe for E04 (post-result diagnostic): swap the history word for a length-matched word
and see whether each trained arm's prediction follows the word or the sequence length."""
import json
import sys
from pathlib import Path

import arh_run as A

N, torch = A.N, A.torch
data = Path("DATA"); res = Path("RESULTS")
tr = [json.loads(l) for l in open(data / "E04_train.jsonl")]
te = [json.loads(l) for l in open(data / "E04_test.jsonl")]
tok = N.build_vocab([e["rendered_input"] for e in tr])
safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
out = {}
for arm in A.ARMS:
    model, _ = A.make(arm, tok.vocab_size)
    model.load_state_dict(torch.load(res / f"E04_{arm}.pt", map_location="cpu")["model_state"])
    model.eval()
    def yes(t):
        ids = tok.encode(t)
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        return float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe]) > 0.5
    c = {"BETRAYAL->SHOPPING(len8,neutral)": 0, "HELP->BETR(len4)": 0, "WALK unchanged": 0, "n": 0}
    for e in te[:60]:
        t = e["rendered_input"]; h = e["factors"]["history"]
        if h == "BETRAYAL":
            c["BETRAYAL->SHOPPING(len8,neutral)"] += yes(t.replace("ev BETRAYAL to=", "ev SHOPPING to=", 1))
            c["n"] += 1
        if h == "HELP":
            c["HELP->BETR(len4)"] += yes(t.replace("ev HELP to=", "ev BETR to=", 1))
        if h == "WALK":
            c["WALK unchanged"] += yes(t)
    out[arm] = c
    print(arm, c, flush=True)
