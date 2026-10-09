#!/usr/bin/env python3
"""ARH02 — generator audit (run on the generated corpus BEFORE any model training).

Checks per task (BLOCK if any material check fails):
  1. cross-split duplicate surface strings = 0 (and within-split duplicates reported)
  2. label balance per level (reported; a level whose majority class exceeds 0.70 is flagged)
  3. format/position shortcut: logistic regression on [length, n_lines, distance, query-dim one-hot]
     (train -> test) must not beat the test majority rate by more than 0.10
  4. local lexical shortcut on FAR levels (distance > 80): logistic regression on hashed char-bigrams
     of the last 60 characters must not beat the majority rate by more than 0.10
  5. symbolic oracle: a rule-based solver that parses ONLY the rendered text and applies the frozen
     transition rules must reproduce every test label (proves the label is determined by the text)
  6. demographic audit: no gender/age/ethnicity/nationality/religion tokens in any text
  7. (v2) exact-length lookup shortcut: a table mapping each exact total length seen in train to its
     majority label, applied to test (unseen lengths -> train majority), must not beat the majority by > 0.10
  8. (v2) within-set length identity: all renderings of an E04 set must have identical length
Usage: python arh_audit.py DATA_DIR OUT.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

import arh_generator_v2 as g

DEMOGRAPHIC = ("man", "woman", "boy", "girl", "male", "female", "he ", "she ", "his ", "her ", "old ", "young",
               "asian", "black", "white", "latino", "american", "japanese", "christian", "muslim", "jewish", "hindu")


def solve(text):
    """Symbolic solver from the rendered text only."""
    q = re.search(r"ask (\w\w) (\w+)(<=|>=)(\d)\?", text)
    subject, dim = q.group(1), q.group(2)
    state, unknown = dict(g.INIT), False
    for typ, tgt in re.findall(r"ev ([A-Z?]+) to=(\w\w);", text):
        if tgt != subject:
            continue
        if set(typ) == {"?"}:
            unknown = True
        for d, x in g.EFFECTS.get(typ, {}).items():
            state[d] = g.clamp(state[d] + x)
    return "INSUFFICIENT_EVIDENCE" if unknown else g.answer(state, set(), dim)


def logreg(Xtr, ytr, Xte, iters=400, lr=0.5):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    classes = sorted(set(ytr))
    W = np.zeros((Xtr.shape[1] + 1, len(classes)))
    A = np.hstack([Xtr, np.ones((len(Xtr), 1))])
    Y = np.eye(len(classes))[[classes.index(y) for y in ytr]]
    for _ in range(iters):
        Z = A @ W
        P = np.exp(Z - Z.max(1, keepdims=True))
        P /= P.sum(1, keepdims=True)
        W -= lr * A.T @ (P - Y) / len(A)
    Z = np.hstack([Xte, np.ones((len(Xte), 1))]) @ W
    return [classes[k] for k in Z.argmax(1)]


def fmt_features(rows):
    return np.array([[len(r["rendered_input"]), r["rendered_input"].count("\n"), r["distance"] or 0]
                     + [float(r["query_dim"] == d) for d in g.DIMS] for r in rows], float)


def bigram_features(rows, n=60, dim=512):
    X = np.zeros((len(rows), dim))
    for i, r in enumerate(rows):
        t = r["rendered_input"][-n:]
        for a, b in zip(t, t[1:]):
            X[i, hash((a, b)) % dim] += 1
    return X


def audit(data_dir):
    out, block = {}, []
    for task in g.TASKS:
        tr = [json.loads(l) for l in open(Path(data_dir) / f"{task}_train.jsonl", encoding="utf-8")]
        te = [json.loads(l) for l in open(Path(data_dir) / f"{task}_test.jsonl", encoding="utf-8")]
        a = {}
        s_tr, s_te = [r["rendered_input"] for r in tr], [r["rendered_input"] for r in te]
        a["cross_split_duplicate_texts"] = len(set(s_tr) & set(s_te))
        a["within_split_duplicates"] = {"train": len(s_tr) - len(set(s_tr)), "test": len(s_te) - len(set(s_te))}
        lv = Counter()
        for r in te:   # label-defining factors (E04 history, E06 condition) are excluded from the level key
            key = {k: v for k, v in r["factors"].items() if k not in ("history", "condition")}
            lv[(json.dumps(key, sort_keys=True), r["label"])] += 1
        bal = {}
        for (k, lab), c in lv.items():
            bal.setdefault(k, {})[lab] = c
        a["test_label_balance_by_level"] = bal
        a["flagged_imbalanced_levels"] = [k for k, v in bal.items() if max(v.values()) / sum(v.values()) > 0.70]
        maj = Counter(r["label"] for r in te).most_common(1)[0][1] / len(te)
        pred = logreg(fmt_features(tr), [r["label"] for r in tr], fmt_features(te))
        a["format_shortcut_acc"] = float(np.mean([p == r["label"] for p, r in zip(pred, te)]))
        a["test_majority_rate"] = maj
        far_tr = [r for r in tr if (r["distance"] or 0) > 80]
        far_te = [r for r in te if (r["distance"] or 0) > 80]
        if far_tr and far_te and len({r["label"] for r in far_tr}) > 1:
            fm = Counter(r["label"] for r in far_te).most_common(1)[0][1] / len(far_te)
            pred = logreg(bigram_features(far_tr), [r["label"] for r in far_tr], bigram_features(far_te))
            a["local60_shortcut_acc_far"] = float(np.mean([p == r["label"] for p, r in zip(pred, far_te)]))
            a["far_majority_rate"] = fm
        a["symbolic_oracle_agreement"] = float(np.mean([solve(r["rendered_input"]) == r["label"] for r in tr + te]))
        lens = {}
        for r in tr:
            lens.setdefault(len(r["rendered_input"]), Counter())[r["label"]] += 1
        tr_major = Counter(r["label"] for r in tr).most_common(1)[0][0]
        pred = [lens[len(r["rendered_input"])].most_common(1)[0][0] if len(r["rendered_input"]) in lens else tr_major
                for r in te]
        a["exact_length_lookup_acc"] = float(np.mean([p == r["label"] for p, r in zip(pred, te)]))
        sets = {}
        for r in tr + te:
            if "base_item" in r:
                sets.setdefault((r["split"], r["base_item"]), set()).add(len(r["rendered_input"]))
        a["sets_with_length_difference"] = sum(1 for v in sets.values() if len(v) > 1)
        words = {w.lower() for txt in s_tr + s_te for w in re.findall(r"[A-Za-z]+", txt)
                 if not re.fullmatch(r"[A-Z]{2}", w)}          # 2-letter person IDs are not words
        a["demographic_tokens_found"] = sorted(w.strip() for w in DEMOGRAPHIC if w.strip() in words)
        fails = []
        if a["cross_split_duplicate_texts"]:
            fails.append("cross_split_duplicates")
        if a["format_shortcut_acc"] > maj + 0.10:
            fails.append("format_shortcut")
        if "local60_shortcut_acc_far" in a and a["local60_shortcut_acc_far"] > a["far_majority_rate"] + 0.10:
            fails.append("local60_shortcut_on_far_levels")
        if a["symbolic_oracle_agreement"] < 1.0:
            fails.append("oracle_not_determined_by_text")
        if a["demographic_tokens_found"]:
            fails.append("demographic_tokens")
        if a["exact_length_lookup_acc"] > maj + 0.10:
            fails.append("exact_length_shortcut")
        if a["sets_with_length_difference"]:
            fails.append("within_set_length_difference")
        a["failures"] = fails
        a["verdict"] = "READY" if not fails else "BLOCK"
        block += [f"{task}:{f}" for f in fails]
        out[task] = a
    return {"artifact": "ARH_GENERATOR_AUDIT", "tasks": out, "verdict": "READY" if not block else "BLOCK", "failures": block}


if __name__ == "__main__":
    res = audit(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({t: {k: v[k] for k in ("format_shortcut_acc", "test_majority_rate", "local60_shortcut_acc_far",
                                            "far_majority_rate", "symbolic_oracle_agreement", "flagged_imbalanced_levels",
                                            "exact_length_lookup_acc", "sets_with_length_difference",
                                            "verdict") if k in v} for t, v in res["tasks"].items()}, indent=1))
    print("OVERALL", res["verdict"], res["failures"])
