#!/usr/bin/env python3
"""H90 near-band pair test (GEN4/H90_NEAR_PAIR_CARD.md). Forward only on existing checkpoints (H88 SF2, H86 TG); no training.
Usage (WSL venv): python h90_near_pair.py [--check] -> GEN4/RESULTS_H90/H90_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H90"
OUT = RES / "H90_ANALYSIS.json"
CELL, N_CTX, N_BOOT = "D3", 1000, 2000
RATE_MIN, LB_MIN, TG_FLAG = 0.25, 0.15, 0.15
RUNS = [("SF2", HERE / "RESULTS_H88", s) for s in (6, 7, 8, 9)] + [("TG", HERE / "RESULTS_H86", s) for s in (6, 7, 8, 9, 10)]


def label_of(toks, q):
    """Label index of the verb in the row whose target equals q (rows: actor2, verb, target2, ';')."""
    hits = [toks[r * 6 + 2] for r in range(G2.N_SLOT) if toks[r * 6 + 3] == q[0] and toks[r * 6 + 4] == q[1]]
    assert len(hits) == 1, (q, hits)
    return G2.LABELS.index(hits[0])


def contexts(source):
    out = []
    if source == "fresh":
        rng = random.Random(f"MTv3d2l-H90-{CELL}")
        while len(out) < N_CTX:
            ex, meta = G2.example_v3(rng, CELL, with_meta=True)
            if not ex[3]:
                out.append((ex, meta))
    else:  # original dev items (ld_h85 data name), near only
        n = len(json.loads((HERE / "RESULTS_H88" / f"H68_{CELL}_s6_dev_logits.json").read_text())["y"])
        rng = random.Random(f"MTv3d2l-dev-{CELL}")
        out = [(ex, m) for ex, m in (G2.example_v3(rng, CELL, with_meta=True) for _ in range(n)) if not ex[3]]
    items = []
    for (toks, y, _, _), meta in out:
        h = meta["hub"]
        cen = [toks[s * 6 + 3] + toks[s * 6 + 4] for s in meta["centre_slots"]]
        assert h in cen
        tri = {"H": h, "P1": next(c for c in cen if c != h and c[0] == h[0]), "P2": next(c for c in cen if c != h and c[1] == h[1])}
        assert label_of(toks, toks[-2] + toks[-1]) == y
        far_slot = min(m for m in meta["centre_slots"])
        items.append({"toks": toks, "tri": tri, "lab": {r: label_of(toks, q) for r, q in tri.items()}, "dmax": G2.dist(far_slot)})
    return items


def predict(model, items):
    preds = {r: [] for r in ("H", "P1", "P2")}
    with torch.no_grad():
        for r in preds:
            for i in range(0, len(items), 100):
                ids = torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][r])) for it in items[i:i + 100]])
                preds[r] += model(ids).argmax(-1).tolist()
    return preds


def boot_lb(xs, tag):
    rng = random.Random(f"H90-boot-{tag}")
    n = len(xs)
    ms = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(N_BOOT))
    return ms[int(0.025 * N_BOOT)]


def measure(preds, items, tag):
    ok = {r: [int(preds[r][i] == it["lab"][r]) for i, it in enumerate(items)] for r in preds}
    l1 = [ok["H"][i] * ok["P2"][i] for i in range(len(items))]
    l2 = [ok["H"][i] * ok["P1"][i] for i in range(len(items))]
    acc = {r: sum(v) / len(v) for r, v in ok.items()}
    split = {}
    for name, sel in (("dmax32", lambda it: it["dmax"] == 32), ("dmax_le26", lambda it: it["dmax"] <= 26)):
        idx = [i for i, it in enumerate(items) if sel(it)]
        split[name] = {"n": len(idx), "L1": sum(l1[i] for i in idx) / max(len(idx), 1), "L2": sum(l2[i] for i in idx) / max(len(idx), 1)}
    return {"n": len(items), "L1": sum(l1) / len(l1), "L1_lb": boot_lb(l1, tag + "L1"), "L2": sum(l2) / len(l2), "L2_lb": boot_lb(l2, tag + "L2"),
            "acc": acc, "sum_H_P2": acc["H"] + acc["P2"], "sum_H_P1": acc["H"] + acc["P1"],
            "all3": sum(ok["H"][i] * ok["P1"][i] * ok["P2"][i] for i in range(len(items))) / len(items), "by_dmax": split}


def load(arm, res, s):
    M1.VOCAB = G2.VOCAB
    model = M1.Net(arm)
    ck = torch.load(res / f"H68_{CELL}_s{s}.pt", map_location="cpu", weights_only=False)
    assert ck["cell"] == CELL and ck["seed"] == s
    model.load_state_dict(ck["state"])
    return model.eval()


def main():
    torch.set_num_threads(2)
    fresh = contexts("fresh")
    if "--check" in sys.argv:
        print("CHECK OK", len(fresh), fresh[0]["tri"], fresh[0]["lab"], sorted({it["dmax"] for it in fresh}), flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    dev = contexts("dev")
    t0, runs = time.time(), []
    for arm, res, s in RUNS:
        m = load(arm, res, s)
        r = {"arm": arm, "source": res.name, "seed": s, "fresh": measure(predict(m, fresh), fresh, f"{arm}{s}f"), "dev_near": measure(predict(m, dev), dev, f"{arm}{s}d")}
        f = r["fresh"]
        r["success"] = f["L1"] >= RATE_MIN and f["L2"] >= RATE_MIN and f["L1_lb"] >= LB_MIN and f["L2_lb"] >= LB_MIN
        runs.append(r)
        print(arm, s, {k: round(f[k], 3) for k in ("L1", "L1_lb", "L2", "L2_lb", "sum_H_P2", "sum_H_P1", "all3")}, round(time.time() - t0), flush=True)
    k = sum(r["success"] for r in runs if r["arm"] == "SF2")
    tg_flag = [r["seed"] for r in runs if r["arm"] == "TG" and r["fresh"]["L1"] >= TG_FLAG]
    res = {"card": "GEN4/H90_NEAR_PAIR_CARD.md", "cell": CELL, "n_fresh": len(fresh), "n_dev_near": len(dev), "runs": runs, "k_sf2_success": k,
           "label": "SF2_NEAR_BOTH_LETTERS" if k >= 3 else "NOT_SHOWN", "TG_L1_NOT_NULL": tg_flag,
           "env": {"python": sys.version.split()[0], "torch": torch.__version__, "threads": torch.get_num_threads()}, "seconds": round(time.time() - t0)}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(res["label"], k, tg_flag, flush=True)


if __name__ == "__main__":
    main()
