#!/usr/bin/env python3
"""Smoke test for niche_run.py (WSL venv): tiny train/eval per arm on generated data, plus
construction checks (T_LOCAL/T_GLOBAL identical initial weights; T_GLOBAL full reach; T_LOCAL ~60)."""
import json
import sys
import tempfile
from pathlib import Path

import niche_run as R
import niche_tasks as T

torch = R.torch
tmp = Path(sys.argv[1])
tmp.mkdir(parents=True, exist_ok=True)
for task in ("N02", "N03", "N06"):
    for split, n in (("train", 6), ("test", 10)):
        rows = T.build(task, split, n if split == "train" else (10 if task != "N06" else 10))
        (tmp / f"{task}_{split}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in rows))
R.EPOCHS = 1
tr = [json.loads(l) for l in open(tmp / "N03_train.jsonl")]
tok = R.build_vocab([e["rendered_input"] for e in tr])
ml, _ = R.make("T_LOCAL", tok.vocab_size)
mg, _ = R.make("T_GLOBAL", tok.vocab_size)
same = all(torch.equal(a, b) for a, b in zip(ml.state_dict().values(), mg.state_dict().values()))
print("T_LOCAL/T_GLOBAL identical init:", same)
te = [json.loads(l) for l in open(tmp / "N03_test.jsonl")]
far = next(e for e in te if e["distance"] > 900)
ids = tok.encode(far["rendered_input"]); p = far["evidence_pos"]
ids2 = list(ids); ids2[p] = tok.encode("Q")[0]
for name, m in (("T_LOCAL", ml), ("T_GLOBAL", mg)):
    m.eval()
    with torch.no_grad():
        a, _ = m(torch.tensor([ids]), len(ids) - 1); b, _ = m(torch.tensor([ids2]), len(ids2) - 1)
    print(name, "affected by evidence at distance", far["distance"], ":", bool((a["safety_logits"] - b["safety_logits"]).abs().max() > 1e-6))
for task in ("N02", "N03", "N06"):
    for arm in ("T_LOCAL", "T_GLOBAL", "S_STAR"):
        for mode in ("train", "eval"):
            sys.argv = ["niche_run.py", mode, task, arm, str(tmp), str(tmp / "out")]
            R.EPOCHS = 1
            assert R.main() == 0
print("SMOKE_OK")
