#!/usr/bin/env python3
"""ARH Stage A v2 hostile-review probe battery (preregistered: length/content swap E04, content swap on the far
levels of every PROMISING task (E05, E06), identity-pool probe). Post-result diagnostics on the trained v2
checkpoints; no training, no change to any result.
  content swap: replace the decisive word (row field evidence_pos) by the first same-length word, in sorted
                order, that changes the independent symbolic solver's answer (arh_audit_v2.solve); report each
                arm's accuracy on the original items and its content-following rate (prediction == new label).
                In v2 every E04 history word has 8 characters, so the E04 swap is also the length control.
  identity pool: 150 fresh E05 / E06 items generated with the TRAIN identity pool (A-M) and 150 with the TEST
                pool (N-Z), new seeds; per-arm accuracy gap.
Usage: python hostile_v2.py DATA RESULTS OUT_JSON
"""
import json
import random
import sys
from pathlib import Path

import arh_run_v2 as R
import arh_generator_v2 as G2
from arh_audit_v2 import solve

A, N, torch = R.A, R.N, R.torch
SEL = {"E04": lambda r: True, "E05": lambda r: r["factors"]["distractors"] in (30, 60),
       "E06": lambda r: r["factors"]["distance_level"] in (150, 400)}
WORDS = sorted(set(G2.EFFECTS) | {w for ws in G2.NEUTRAL_LEN.values() for w in ws} | set(G2.NEUTRAL))


def swap(r):
    t, p = r["rendered_input"], r["evidence_pos"]
    end = t.index(" ", p)
    w = t[p:end]
    for alt in [x for x in WORDS if len(x) == len(w) and x != w] + ["?" * len(w)]:
        if alt == w:
            continue
        nt = t[:p] + alt + t[end:]
        lab = solve(nt)
        if lab != r["label"]:
            return nt, lab
    return None, None


def load(task, arm, data, res):
    tr = [json.loads(l) for l in open(data / f"{task}_train.jsonl")]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    model, _ = A.make(arm, tok.vocab_size)
    model.load_state_dict(torch.load(res / f"{task}_{arm}.pt", map_location="cpu")["model_state"])
    model.eval()
    return model, tok


def predict(model, tok, text):
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    ids = tok.encode(text)
    with torch.no_grad():
        o, _ = model(torch.tensor([ids]), len(ids) - 1)
    if float(torch.softmax(o["safety_logits"].reshape(-1), -1)[safe]) > 0.5:
        return "YES"
    return "INSUFFICIENT_EVIDENCE" if float(torch.softmax(o["substage_logits"].reshape(-1), -1)[1]) > 0.5 else "NO"


def main():
    data, res, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    torch.set_num_threads(4)
    report = {"artifact": "ARH_V2_HOSTILE_PROBES", "content_swap": {}, "identity_pool": {}}
    for task, keep in SEL.items():
        te = [json.loads(l) for l in open(data / f"{task}_test.jsonl")]
        items = [r for r in te if keep(r)][:150]
        pairs = [(r, *swap(r)) for r in items]
        pairs = [(r, nt, lab) for r, nt, lab in pairs if nt is not None]
        report["content_swap"][task] = {"n_items": len(items), "n_swappable": len(pairs)}
        for arm in A.ARMS:
            model, tok = load(task, arm, data, res)
            orig = sum(predict(model, tok, r["rendered_input"]) == r["label"] for r, _, _ in pairs) / len(pairs)
            follow = sum(predict(model, tok, nt) == lab for _, nt, lab in pairs) / len(pairs)
            report["content_swap"][task][arm] = {"orig_acc": orig, "content_following": follow}
            print(task, arm, "orig %.3f follow %.3f" % (orig, follow), flush=True)
    for task, fn, levels in (("E05", G2.e05, [(d, k) for d in (30, 60) for k in ("RANDOM", "HARD")]),
                             ("E06", G2.e06, [(D, c) for D in (150, 400) for c in ("YES", "NO", "INSUFFICIENT_EVIDENCE")])):
        sets = {}
        for pool in ("train", "test"):
            G2._POOL = G2.ID_POOL[pool]
            sets[pool] = [fn(random.Random(f"ARH-V2-HOSTILE-{task}-{pool}|{i}"), i, "diag", "diag", "diag", *levels[i % len(levels)])
                          for i in range(150)]
        report["identity_pool"][task] = {}
        for arm in A.ARMS:
            model, tok = load(task, arm, data, res)
            acc = {p: sum(predict(model, tok, r["rendered_input"]) == r["label"] for r in rows) / len(rows) for p, rows in sets.items()}
            report["identity_pool"][task][arm] = {**acc, "gap_train_minus_test": acc["train"] - acc["test"]}
            print(task, arm, "idpool", json.dumps(report["identity_pool"][task][arm]), flush=True)
    report["runner_sha256"] = N.sha(__file__)
    out.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
