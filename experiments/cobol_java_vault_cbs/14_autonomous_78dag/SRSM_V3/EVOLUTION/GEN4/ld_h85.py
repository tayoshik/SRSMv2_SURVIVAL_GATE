#!/usr/bin/env python3
"""H85 two-letter retrieval (GEN4/H85_TWO_LETTER_CARD.md). ld_h68.py code unchanged at 24,000 updates on the MT-SUBJ-v3-DIST-2L
generator; patches only G, GATE, STEPS, RES and make (new data names), and asserts the 2L generator hash against its gate.
Usage (WSL venv): python ld_h85.py CELL SEED -> GEN4/RESULTS_H85/H68_<CELL>_s<SEED>.json (+ .pt, dev logits, H85 train fingerprint)"""
import json
import random
import sys

import ld_h68 as T
import mt_subj_v3d2l as G2

assert T.STEPS == 12000 and T.LAMBDA == 1.0
T.STEPS = 24000
T.RES = T.HERE / "RESULTS_H85"
T.GATE = T.HERE / "MT_SUBJ_V3D2L_GATE_RESULTS.json"
T.G = G2
CELLS = ["D3", "D5"]
SEEDS = [6, 7, 8, 9, 10]


def data_name(split, cell, seed=None):
    return f"MTv3d2l-train-{cell}-d{seed}" if split == "train" else f"MTv3d2l-{split}-{cell}"


def fresh_train(cell, seed, n=T.N_TRAIN):
    rng = random.Random(data_name("train", cell, seed))
    return [G2.example_v3(rng, cell) for _ in range(n)]


def make(split, cell, n):
    if split != "train":
        rng = random.Random(data_name(split, cell))
        return [G2.example_v3(rng, cell) for _ in range(n)]
    seed = int(sys.argv[2])
    assert cell in CELLS and seed in SEEDS
    out = fresh_train(cell, seed, n)
    fp = T.GC.fingerprint([(" ".join(t), y) for t, y, *_ in out])
    (T.RES / f"H85_{cell}_s{seed}_train_fp.json").write_text(json.dumps({"train_rng": data_name("train", cell, seed), "n": n, "fingerprint": fp}) + "\n")
    return out


T.make = make

if __name__ == "__main__":
    gate = json.loads(T.GATE.read_text())
    assert gate["verdict"] == "ALL_PASS" and gate["hashes"]["mt_subj_v3d2l.py"] == T.GC.file_sha256(T.HERE / "mt_subj_v3d2l.py"), "2L generator not gated"
    T.main()
