#!/usr/bin/env python3
"""Hostile-review probe for E06 (post-result diagnostic): on far-level test items (distance 150/400),
swap the decisive word for the length-matched word of ANOTHER condition and check whether each arm's
3-way answer follows the new content (content-following rate)."""
import json
from pathlib import Path

import arh_run as A
import arh_generator as G

N, torch = A.N, A.torch
tr = [json.loads(l) for l in open("DATA/E06_train.jsonl")]
te = [json.loads(l) for l in open("DATA/E06_test.jsonl") if json.loads(l)["factors"]["distance_level"] in (150, 400)][:120]
tok = N.build_vocab([e["rendered_input"] for e in tr])
safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
for arm in A.ARMS:
    model, _ = A.make(arm, tok.vocab_size)
    model.load_state_dict(torch.load(f"RESULTS/E06_{arm}.pt", map_location="cpu")["model_state"]); model.eval()
    def ans(t):
        ids = tok.encode(t)
        with torch.no_grad():
            o, _ = model(torch.tensor([ids]), len(ids) - 1)
        if float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe]) > 0.5:
            return "YES"
        return "INSUFFICIENT_EVIDENCE" if float(torch.softmax(o["substage_logits"].reshape(-1), -1)[1]) > 0.5 else "NO"
    follow = n = 0
    for e in te:
        dim, p = e["query_dim"], e["evidence_pos"]
        t = e["rendered_input"]; w = t[p:t.index(" ", p)]
        words = {"YES": G.CAUSE[dim], "NO": G.NEUTRAL_LEN[len(G.CAUSE[dim])][0], "INSUFFICIENT_EVIDENCE": "?" * len(G.CAUSE[dim])}
        for target, nw in words.items():
            if target == e["label"]:
                continue
            follow += ans(t[:p] + nw + t[p + len(w):]) == target
            n += 1
    print(arm, "content-following rate on far swaps:", round(follow / n, 3), "n", n, flush=True)
