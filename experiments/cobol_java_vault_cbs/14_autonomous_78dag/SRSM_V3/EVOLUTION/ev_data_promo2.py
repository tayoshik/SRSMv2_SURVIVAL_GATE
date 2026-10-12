#!/usr/bin/env python3
"""Gen-1b fresh promotion set (EV_PROMO2): same frozen cells and logic as ev_data.py EV_PROMO, new seeds
EV-PROMO2-*, because EV_PROMO was already inspected under gen 1. Usage: python ev_data_promo2.py OUT_DIR"""
import hashlib
import json
import random
import sys
from pathlib import Path

import ev_data as E  # applies the 363-position configuration to the DOE-N1 generator

G = E.G


def main(out: Path):
    rng, trng, promo, twins = random.Random("EV-PROMO2-test"), random.Random("EV-PROMO2-twins"), [], []
    for c in G.design_matrix():
        lv = {f: c[f] for f in G.FACTORS}
        for j in range(E.N_PROMO):
            ex = G.scenario(rng, lv, ("FAM3", "FAM4")[j % 2], "test", "YES" if (j // 2) % 2 == 0 else "NO", f"EVP2-{c['cell']}-S{j:03d}")
            ex["cell"] = c["cell"]
            promo.append(ex)
            if lv["E"] == 1 and lv["F"] == 0:
                twins.append(G.twin(ex, trng))
    old = {json.loads(l)["rendered_input"] for f in ("EV_DEV_train.jsonl", "EV_PROMO_test.jsonl") for l in open(out / f)}
    assert not (old & {r["rendered_input"] for r in promo + twins}), "overlap with dev/promo"
    for name, rows in (("EV_PROMO2_test", promo), ("EV_PROMO2_twins", twins)):
        with open(out / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    print({p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(out.glob("EV_PROMO2_*"))}, len(promo), len(twins))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
