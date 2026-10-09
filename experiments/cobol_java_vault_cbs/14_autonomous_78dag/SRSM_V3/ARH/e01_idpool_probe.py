#!/usr/bin/env python3
"""Hostile-review probe for E01 (post-result diagnostic): fresh E01 items generated with the TRAIN identity
pool (A-M) but new seeds, versus fresh items with the TEST pool (N-Z). Same trained models, no training.
If local arms succeed on A-M but fail on N-Z, the E01 failure is an identity-pool shift confound."""
import json
import random

import arh_run as A
import arh_generator as G

N, torch = A.N, A.torch
tr = [json.loads(l) for l in open("DATA/E01_train.jsonl")]
tok = N.build_vocab([e["rendered_input"] for e in tr])
safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
sets = {}
for pool in ("train", "test"):
    G._POOL = G.ID_POOL[pool]
    sets[pool] = [G.e01(random.Random(f"ARH-DIAG-E01-{pool}|{i}"), i, "diag", "diag", "diag", (20, 60, 150)[i % 3])
                  for i in range(150)]
for arm in A.ARMS:
    model, _ = A.make(arm, tok.vocab_size)
    model.load_state_dict(torch.load(f"RESULTS/E01_{arm}.pt", map_location="cpu")["model_state"]); model.eval()
    res = {}
    for pool, rows in sets.items():
        ok = []
        for e in rows:
            ids = tok.encode(e["rendered_input"])
            with torch.no_grad():
                o, _ = model(torch.tensor([ids]), len(ids) - 1)
            ok.append((float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe]) > 0.5) == (e["label"] == "YES"))
        near = [k for k, e in zip(ok, rows) if e["factors"]["distance_level"] == 20]
        res[pool] = {"all": round(sum(ok) / len(ok), 2), "near20": round(sum(near) / len(near), 2)}
    print(arm, res, flush=True)
