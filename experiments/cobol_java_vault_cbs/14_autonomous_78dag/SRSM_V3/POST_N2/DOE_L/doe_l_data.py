#!/usr/bin/env python3
"""DOE-L development-only corpora from the corrected N2 generator lineage (doe_l_generator.py = N2 + the N2.1
M-position fix: counterfactual twins, swap construction, identical redaction marks, uniform distractor verbs, FFD block).
Only the seeds are new. N2 TEST / FAM5 are never read or reproduced.

  DEV_TRAIN_32K  full factorial over A..H (256 combos) x 128 = 32,768 independent latents, FAM1/FAM2, train pool
  DEV_TRAIN_8K   the nested balanced subset j < 32 of every combo (8,192) - Factor A LOW
  DEV_VAL        twin pairs, test identity pool, FAM3/FAM4: far population = 32 MF B=1 cells + 16 FFD cells x 40
                 latent pairs (3,840 items) + near diagnostic = 32 MF B=0 cells x 10 pairs (640 items)
Usage: python doe_l_data.py OUT_DIR   -> DEV_TRAIN_32K.jsonl, DEV_TRAIN_8K.jsonl, DEV_VAL.jsonl, DATA_CONFIG.json
"""
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doe_l_generator as G  # noqa: E402  (N2 lineage + N2.1 M-position fix; see its docstring)

SEEDS = {"train": "DOE-L-dev-train", "order32": "DOE-L-dev-train-order-32k", "order8": "DOE-L-dev-train-order-8k", "val": "DOE-L-dev-val"}
PER_COMBO_32K, PER_COMBO_8K, FAR_PAIRS, NEAR_PAIRS = 128, 32, 40, 10


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEEDS["train"])
    pool = []
    for ci, combo in enumerate(itertools.product((0, 1), repeat=8)):
        lv = dict(zip("ABCDEFGH", combo))
        for j in range(PER_COMBO_32K):
            L = G.safe_latent(rng, lv, ("FAM1", "FAM2")[j % 2], "train", "YES" if (j // 2) % 2 == 0 else "NO")
            it = G.item(L, bool(lv["F"]), f"L-train-c{ci:03d}-j{j:03d}")
            it["combo_j"] = j
            pool.append(it)
    t32 = list(pool)
    random.Random(SEEDS["order32"]).shuffle(t32)
    t8 = [r for r in pool if r["combo_j"] < PER_COMBO_8K]
    random.Random(SEEDS["order8"]).shuffle(t8)
    rng = random.Random(SEEDS["val"])
    val = []
    for c in G.design_cells():
        far = c["B"] == 1
        if not far and c["block"] != "MAIN_FACTORIAL":
            continue
        n = FAR_PAIRS if far else NEAR_PAIRS
        lv = {f: c[f] for f in "ABCDEGH"}
        for j in range(n):
            L = G.safe_latent(rng, lv, ("FAM3", "FAM4")[j % 2], "test", "YES" if (j // 2) % 2 == 0 else "NO")
            lid = f"{c['cell']}-LDEV-L{j:03d}"
            for missing in (False, True):
                it = G.item(L, missing, lid + ("-M" if missing else "-P"), c["cell"], lid)
                it["population"] = "far" if far else "near"
                val.append(it)
    sha = {}
    for name, rows in (("DEV_TRAIN_32K", t32), ("DEV_TRAIN_8K", t8), ("DEV_VAL", val)):
        p = out / f"{name}.jsonl"
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        sha[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    cfg = {"artifact": "DOE_L_DATA_CONFIG", "seeds": SEEDS, "n": {"DEV_TRAIN_32K": len(t32), "DEV_TRAIN_8K": len(t8), "DEV_VAL": len(val)},
           "generator_sha256": hashlib.sha256(Path(G.__file__).read_bytes()).hexdigest(), "n2_base_generator_sha256": hashlib.sha256((HERE.parents[1] / "DOE_N2" / "doe_n2_generator.py").read_bytes()).hexdigest(),
           "data_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "data_sha256": sha}
    (out.parent / "DATA_CONFIG.json").write_text(json.dumps(cfg, indent=1) + "\n")
    print(json.dumps(cfg["n"]))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
