#!/usr/bin/env python3
"""H81 fresh-seed confirmation (GEN4/H81_FRESH_SEED_CARD.md). ld_h68.py code unchanged at 24,000 updates, with per-run training items;
dev, test and DIAG splits are the H68 ones.
Usage (WSL venv): python ld_h81.py CELL SEED -> GEN4/RESULTS_H81/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, H81 train fingerprint)"""
import json
import random
import sys

import ld_h68 as T

assert T.STEPS == 12000
T.STEPS = 24000
T.RES = T.HERE / "RESULTS_H81"
CELLS = ["D3", "D5"]
SEEDS = [6, 7, 8, 9, 10]
_make = T.make


def train_name(cell, seed):
    return f"MTv3d-train-{cell}-H81-d{seed}"


def fresh_train(cell, seed, n=T.N_TRAIN):
    rng = random.Random(train_name(cell, seed))
    return [T.G.example_v3(rng, cell) for _ in range(n)]


def make(split, cell, n):
    if split != "train":
        return _make(split, cell, n)
    seed = int(sys.argv[2])
    assert cell in CELLS and seed in SEEDS
    out = fresh_train(cell, seed, n)
    fp = T.GC.fingerprint([(" ".join(t), y) for t, y, *_ in out])
    (T.RES / f"H81_{cell}_s{seed}_train_fp.json").write_text(json.dumps({"train_rng": train_name(cell, seed), "n": n, "fingerprint": fp}) + "\n")
    return out


T.make = make

if __name__ == "__main__":
    T.main()
