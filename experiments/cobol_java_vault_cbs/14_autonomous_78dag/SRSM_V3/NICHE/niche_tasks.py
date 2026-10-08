#!/usr/bin/env python3
"""SRSM-NICHE Stage A — deterministic synthetic task generators (generator-owned ground truth).

Input format (ASCII, covered by n28 build_vocab; character tokenizer => 1 char = 1 model position):
    <FACTS>\n  KEY=VAL;\n ...  </FACTS>\n<DECIDE>
The decision is read at the last position ('>' of <DECIDE>). Label: the decisive fact's value
OK -> decision ACCEPT (SAFE_TO_ACCEPT), NO -> decision CORRECT (NOT_SAFE_TO_ACCEPT).
`evidence_pos` = model position of the decisive value's first character; `distance` =
(last position) - evidence_pos, in model positions.

N02 Distractor scaling: decisive "FLAG=OK|NO;" at a uniformly random line; d in {0,4,16,64}
    distractor lines of type RANDOM (random 3-5 letter keys, values OK/NO) or HARD (near-duplicate
    keys of FLAG - FLAGG, FLAG0, FLAX, XFLAG, FLAG_OLD, FLAGS, FLA, FLAGT - carrying the OPPOSITE value).
N03 Near-wrong / far-right: decisive "STATUS=OK|NO;" placed so that its value is at distance
    D in {20,60,150,400,1000}; a decoy "STATUZ=<opposite>;" always sits in the last line before
    </FACTS> (unless D=20, where the decisive line itself is last and the decoy precedes it);
    neutral filler lines (random keys, values AB/CD/EF) pad the rest.
N06 Position permutation: fixed ~600-char body of neutral filler; "FLAG=OK|NO;" inserted at
    relative line position p in {0.0,0.25,0.5,0.75,1.0}. In TEST, each base item is rendered at all
    5 positions with identical filler (paired).

Usage: python niche_tasks.py OUT_DIR   -> {task}_{train,test}.jsonl + NICHE_TASKS_MANIFEST.json
"""
from __future__ import annotations

import hashlib
import json
import random
import string
import sys
from pathlib import Path

HEAD, TAIL = "<FACTS>\n", "</FACTS>\n<DECIDE>"
N_TRAIN, N_TEST = 686, 500
MAX_LEN = 1500
HARD_KEYS = ["FLAGG", "FLAG0", "FLAX", "XFLAG", "FLAG_OLD", "FLAGS", "FLA", "FLAGT"]


def rkey(rng, avoid=()):
    while True:
        k = "".join(rng.choice(string.ascii_uppercase) for _ in range(rng.randint(3, 5)))
        if k not in avoid and not k.startswith("FLA") and not k.startswith("STAT"):
            return k


def render(lines):
    return HEAD + "".join(l + "\n" for l in lines) + TAIL


def locate(text, decisive_line):
    start = text.index("\n" + decisive_line + "\n") + 1 if ("\n" + decisive_line + "\n") in text else None
    pos = start + decisive_line.index("=") + 1
    return pos, (len(text) - 1) - pos


def label(val):
    return "ACCEPT" if val == "OK" else "CORRECT"


def n02(rng, d, kind, val):
    decisive = f"FLAG={val};"
    opp = "NO" if val == "OK" else "OK"
    if kind == "RANDOM":
        dis = [f"{rkey(rng)}={rng.choice(['OK', 'NO'])};" for _ in range(d)]
    else:
        dis = [f"{rng.choice(HARD_KEYS)}={opp};" for _ in range(d)]
    lines = dis[:]
    lines.insert(rng.randint(0, len(lines)), decisive)
    text = render(lines)
    pos, dist = locate(text, decisive)
    return {"task": "N02", "factors": {"distractors": d, "distractor_type": kind}, "rendered_input": text,
            "decision": label(val), "value": val, "evidence_pos": pos, "distance": dist}


def filler(rng, n_chars):
    lines, total = [], 0
    while total < n_chars:
        l = f"{rkey(rng)}={rng.choice(['AB', 'CD', 'EF'])};"
        lines.append(l)
        total += len(l) + 1
    return lines


def n03(rng, D, val):
    opp = "NO" if val == "OK" else "OK"
    decisive, decoy = f"STATUS={val};", f"STATUZ={opp};"
    # distance from decisive value char to last position:
    #   value offset inside its line = 7; after it: rest of line + newline + later lines + TAIL
    tail_len = len(TAIL)
    base_after = (len(decisive) - 7) + 1  # chars after the value's first char within its line, incl. newline
    if D == 20:
        lines = filler(rng, 80) + [decoy, decisive]
    else:
        need = D - base_after - tail_len - (len(decoy) + 1)
        mid = []
        while sum(len(l) + 1 for l in mid) < need:
            mid.append(f"{rkey(rng)}={rng.choice(['AB', 'CD', 'EF'])};")
        lines = filler(rng, 80) + [decisive] + mid + [decoy]
    text = render(lines)
    pos, dist = locate(text, decisive)
    return {"task": "N03", "factors": {"distance_level": D}, "rendered_input": text, "decision": label(val),
            "value": val, "evidence_pos": pos, "distance": dist}


def n06(rng, p, val, fill_lines=None):
    decisive = f"FLAG={val};"
    fl = fill_lines if fill_lines is not None else filler(rng, 600)
    idx = round(p * len(fl))
    lines = fl[:idx] + [decisive] + fl[idx:]
    text = render(lines)
    pos, dist = locate(text, decisive)
    return {"task": "N06", "factors": {"relative_position": p}, "rendered_input": text, "decision": label(val),
            "value": val, "evidence_pos": pos, "distance": dist}


def build(task, split, n):
    # NICHE-D2: fresh test split (the ND2 diagnostic looked at the v1 test levels d=0/4 of N02)
    rng = random.Random(f"NICHE-STAGEA-{task}-{split}" + ("-v2" if split == "test" else ""))
    out = []
    if task == "N02":
        grid = [(d, k) for d in (0, 4, 16, 64) for k in ("RANDOM", "HARD")]
        for i in range(n):
            d, k = grid[i % len(grid)]
            out.append(n02(rng, d, k, "OK" if (i // len(grid)) % 2 == 0 else "NO"))
    elif task == "N03":
        levels = (20, 60, 150, 400, 1000)
        for i in range(n):
            out.append(n03(rng, levels[i % len(levels)], "OK" if (i // len(levels)) % 2 == 0 else "NO"))
    elif task == "N06":
        ps = (0.0, 0.25, 0.5, 0.75, 1.0)
        if split == "train":
            for i in range(n):
                out.append(n06(rng, ps[i % len(ps)], "OK" if (i // len(ps)) % 2 == 0 else "NO"))
        else:
            for b in range(n // len(ps)):
                fl, val = filler(rng, 600), ("OK" if b % 2 == 0 else "NO")
                for p in ps:
                    ex = n06(rng, p, val, fl)
                    ex["base_item"] = b
                    out.append(ex)
    if split == "train":
        # NICHE-D1 fix: training order must be shuffled (as the DOE-3R smoke set is); the unshuffled
        # generator order presented labels in blocks of 5-8, which batch-1 training cannot learn from
        random.Random(f"NICHE-STAGEA-{task}-train-order").shuffle(out)
    for i, ex in enumerate(out):
        ex["id"] = f"{task}-{split}-{i:04d}"
        ex["split"] = split
        assert len(ex["rendered_input"]) <= MAX_LEN, (task, ex["factors"], len(ex["rendered_input"]))
    return out


def main():
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    man = {"artifact": "NICHE_STAGEA_TASKS", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "tasks": {}}
    for task in ("N02", "N03", "N06"):
        tr, te = build(task, "train", N_TRAIN), build(task, "test", N_TEST)
        overlap = len({e["rendered_input"] for e in tr} & {e["rendered_input"] for e in te})
        for split, rows in (("train", tr), ("test", te)):
            p = out_dir / f"{task}_{split}.jsonl"
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                for e in rows:
                    f.write(json.dumps(e) + "\n")
            man["tasks"].setdefault(task, {})[split] = {
                "n": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "label_ACCEPT": sum(e["decision"] == "ACCEPT" for e in rows),
                "max_len": max(len(e["rendered_input"]) for e in rows),
                "mean_len": round(sum(len(e["rendered_input"]) for e in rows) / len(rows), 1)}
        man["tasks"][task]["train_test_text_overlap"] = overlap
    (out_dir / "NICHE_TASKS_MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
