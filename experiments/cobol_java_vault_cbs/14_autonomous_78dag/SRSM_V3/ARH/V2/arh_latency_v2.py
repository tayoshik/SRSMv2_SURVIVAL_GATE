#!/usr/bin/env python3
"""ARH v2 sequential latency re-measurement (run after ALL v2 runs finish, nothing else running):
best checkpoint per (task, arm), CPU fp32 batch 1, 1 thread, first 50 test items, 5 warm-up items;
median model-forward latency. Auxiliary only (not a capability result)."""
import json
import statistics as st
import sys
import time
from pathlib import Path

import arh_run_v2 as R

A, N, torch = R.A, R.N, R.torch
data, res = Path(sys.argv[1]), Path(sys.argv[2])
torch.set_num_threads(1)
out = {}
for task in ("E01", "E02", "E04", "E05", "E06", "E09"):
    tr = [json.loads(l) for l in open(data / f"{task}_train.jsonl")]
    te = [json.loads(l) for l in open(data / f"{task}_test.jsonl")][:55]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    for arm in A.ARMS:
        model, _ = A.make(arm, tok.vocab_size)
        model.load_state_dict(torch.load(res / f"{task}_{arm}.pt", map_location="cpu")["model_state"]); model.eval()
        ms = []
        for i, e in enumerate(te):
            ids = tok.encode(e["rendered_input"])
            t0 = time.perf_counter()
            with torch.no_grad():
                model(torch.tensor([ids]), len(ids) - 1)
            if i >= 5:
                ms.append((time.perf_counter() - t0) * 1e3)
        out[f"{task}/{arm}"] = round(st.median(ms), 2)
        print(task, arm, out[f"{task}/{arm}"], flush=True)
(res / "ARH_V2_SEQUENTIAL_LATENCY.json").write_text(json.dumps(out, indent=1) + "\n")
