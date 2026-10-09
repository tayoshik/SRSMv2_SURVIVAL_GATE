#!/usr/bin/env python3
"""Evolution Lab data: the DOE-N1 generator logic at a short, cheap context. It is never the DOE-N1 corpus:
different seeds, a different length, and the DOE-N1 test files are not read.
  60 lines -> 363 positions; NEAR <= 60 positions, FAR >= 240; Factor A eligible lines 20 (10%) vs 60 (3.3%)
  EV_DEV    train 1024 = full 2^7 factorial x 8, FAM1+FAM2, ID first letter A-M   (development; internal val)
  EV_PROMO  20 frozen DOE cells x 72 = 1440, FAM3+FAM4, ID first letter N-Z, + twins (promotion; inspect once)
Usage: python ev_data.py OUT_DIR
"""
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "DOE_N1"))
import doe_n1_generator as G  # noqa: E402

G.N_LINES = 60
G.TOTAL = G.N_LINES * G.LW + G.QLEN
G.LAST = G.TOTAL - 1
G.NEAR_ZONE = [i for i in range(G.N_LINES) if G.LAST - G.LW * i <= 60]
G.FAR_ZONE = [i for i in range(G.N_LINES) if G.LAST - G.LW * i >= 240]
G.ELIG = {0: 20, 1: 60}
N_DEV, N_PROMO = 1024, 72


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rng, dev, k = random.Random("EV-DEV-train"), [], 0
    for combo in itertools.product((0, 1), repeat=7):
        lv = dict(zip(G.FACTORS, combo))
        for j in range(N_DEV // 128):
            dev.append(G.scenario(rng, lv, ("FAM1", "FAM2")[j % 2], "train", "YES" if (j // 2) % 2 == 0 else "NO", f"EVD-S{k:05d}"))
            k += 1
    random.Random("EV-DEV-train-order").shuffle(dev)
    rng, trng, promo, twins = random.Random("EV-PROMO-test"), random.Random("EV-PROMO-twins"), [], []
    for c in G.design_matrix():
        lv = {f: c[f] for f in G.FACTORS}
        for j in range(N_PROMO):
            ex = G.scenario(rng, lv, ("FAM3", "FAM4")[j % 2], "test", "YES" if (j // 2) % 2 == 0 else "NO", f"EVP-{c['cell']}-S{j:03d}")
            ex["cell"] = c["cell"]
            promo.append(ex)
            if lv["E"] == 1 and lv["F"] == 0:
                twins.append(G.twin(ex, trng))
    for name, rows in (("EV_DEV_train", dev), ("EV_PROMO_test", promo), ("EV_PROMO_twins", twins)):
        with open(out / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    lens = {len(r["rendered_input"]) for r in dev + promo + twins}
    assert lens == {G.TOTAL}, lens
    assert not ({r["rendered_input"] for r in dev} & {r["rendered_input"] for r in promo})
    man = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.jsonl"))}
    (out / "EV_DATA_MANIFEST.json").write_text(json.dumps({"input_length": G.TOTAL, "near_zone": [min(G.NEAR_ZONE), max(G.NEAR_ZONE)],
        "far_zone": [min(G.FAR_ZONE), max(G.FAR_ZONE)], "elig": G.ELIG, "n_dev": len(dev), "n_promo": len(promo),
        "n_twins": len(twins), "sha256": man}, indent=1) + "\n", encoding="utf-8")
    print(len(dev), len(promo), len(twins), G.TOTAL)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
