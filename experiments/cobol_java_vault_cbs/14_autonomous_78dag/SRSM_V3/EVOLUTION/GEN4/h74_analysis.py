#!/usr/bin/env python3
"""H74 seed replication analysis (H74 card sections 2-6). Inference only; definitions as H68, per seed.
Usage (WSL venv): python h74_analysis.py          -> GEN4/RESULTS_H74/H74_ANALYSIS.json (refuses overwrite)
                  python h74_analysis.py --check  -> reproduce D2 seed 1 against H68_ANALYSIS.json, write nothing"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from statistics import median

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h68_analysis as H  # noqa: E402
from h68_analysis import G, GC, M1, infer, loc_class, prop, topk_hit, with_query  # noqa: E402

RES = H.RES
OUT_DIR = HERE / "RESULTS_H74"
OUT = OUT_DIR / "H74_ANALYSIS.json"
SEEDS = [1, 2, 3, 4, 5]
NEW = [2, 3, 4, 5]
STATS = {"target_band_auc": lambda r: r["primary"]["target_band_auc"], "near_auc": lambda r: r["primary"]["near_auc"],
         "a": lambda r: r["secondary"]["a"]["p"], "s": lambda r: r["secondary"]["s"]["p"], "m": lambda r: r["secondary"]["m"],
         "main_acc_vs_variant_oracle": lambda r: r["secondary"]["main_acc_vs_variant_oracle"]}


def load(cell, seed):
    ck = torch.load(RES / f"H68_{cell}_s{seed}.pt", map_location="cpu")
    assert ck["cell"] == cell and ck["seed"] == seed
    M1.VOCAB = G.VOCAB
    m = M1.Net("TG")
    m.load_state_dict(ck["state"])
    head = torch.nn.Linear(64, G.N_SLOT)
    head.load_state_dict(ck["aux_head"])
    m.eval(); head.eval()
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    return m, head, cap


def analyse(cell, seed):
    net = load(cell, seed)
    tr = json.loads((RES / f"H68_{cell}_s{seed}.json").read_text())
    rng = random.Random(f"MTv3d-diag-{cell}")
    diag = [G.example_v3(rng, cell, with_meta=True) for _ in range(H.N_DIAG)]
    toks = [e[0][0] for e in diag]
    y = np.array([e[0][1] for e in diag]); slot = np.array([e[0][2] for e in diag]); far = np.array([e[0][3] for e in diag])
    L, A = infer(net, toks)
    idx = np.flatnonzero(far)
    order = [int(i) for i in idx]
    random.Random("H68-qshuf").shuffle(order)
    donor = {order[i]: order[(i + 1) % len(order)] for i in range(len(order))}
    _, Aq = infer(net, [with_query(toks[i], G.query(toks[donor[i]])) for i in idx])
    b = prop(Aq.argmax(1) == slot[idx])
    sw, ss, sy = [], [], []
    for i in idx:
        for s in diag[i][1]["centre_slots"]:
            t = with_query(toks[i], G.row_ids(toks[i], s)[2])
            sw.append(t); ss.append(s); sy.append(G.oracle(t))
    Ls, As = infer(net, sw)
    ss, sy = np.array(ss), np.array(sy)
    s = prop(As.argmax(1) == ss)
    a = prop(A[idx].argmax(1) == slot[idx])
    band = G.BANDS[cell]
    f = tr["final"]
    return {"seed": seed, "primary": {
                "target_band_auc": f["far_auc"], "ci95": tr["final_target_band_auc_ci95"], "near_auc": f["near_auc"], "dev_loss": f["dev_loss"],
                "share": f["far_max_pred_share"], "max_over_checkpoints": tr["max_far_auc_over_checkpoints"], "class": tr["class"], "seconds": tr["seconds"]},
            "secondary": {"n_target": len(idx), "a": a, "b": b, "delta": a["p"] - b["p"], "s": s, "chance_1_over_30": 1 / 30, "band_only": 1 / len(band),
                          "top3": prop(topk_hit(A[idx], slot[idx], 3)), "top5": prop(topk_hit(A[idx], slot[idx], 5)),
                          "near_top1": prop((A.argmax(1) == slot)[~far]), "m": GC.macro_auc(L[far], y[far]), "near_auc_diag": GC.macro_auc(L[~far], y[~far]),
                          "main_acc_vs_variant_oracle": float((Ls.argmax(1) == sy).mean()),
                          "class": loc_class(a, b, s["p"])},
            "onset": onset(tr["curve"])}


def first_two(curve, ok):
    return next((curve[i]["step"] for i in range(len(curve) - 1) if ok(curve[i]) and ok(curve[i + 1])), None)


def first_one(curve, ok):
    return next((c["step"] for c in curve if ok(c)), None)


def onset(curve):
    aux = next((curve[i]["step"] for i in range(4, len(curve)) if median(c["train_aux_loss"] for c in curve[i - 4:i + 1]) <= 1.0), None)
    main = first_two(curve, lambda c: c["dev_loss"] <= 1.05)
    return {"departure": first_two(curve, lambda c: c["far_auc"] >= 0.55),
            "first_marginal_ckpt": first_one(curve, lambda c: c["far_auc"] >= 0.60 and c["far_max_pred_share"] < 0.90),
            "first_learnable_ckpt": first_one(curve, lambda c: c["far_auc"] >= 0.65 and c["far_max_pred_share"] < 0.90),
            "aux_onset": aux, "main_onset": main, "lag": main - aux if main is not None and aux is not None else None}


def seed_boot(v):
    rng = np.random.default_rng(np.frombuffer(b"H74-seedboot", dtype=np.uint8))
    v = np.array(v)
    m = v[rng.integers(0, len(v), (10000, len(v)))].mean(1)
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def summary(runs):
    out = {}
    for name, f in STATS.items():
        v = [f(r) for r in runs]
        out[name] = {"values": v, "mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)), "median": float(np.median(v)),
                     "min": min(v), "max": max(v), "seed_boot_ci95": seed_boot(v)}
    out["onset"] = {}
    for k in runs[0]["onset"]:
        v = [r["onset"][k] for r in runs]
        ev = sorted(x for x in v if x is not None)
        if k == "lag":
            out["onset"][k] = {"values": v, "n_event": len(ev), "median": float(np.median(ev)) if ev else None}
        else:
            full = sorted(v, key=lambda x: float("inf") if x is None else x)
            out["onset"][k] = {"values": v, "n_event": len(ev), "median": full[len(v) // 2]}   # None = > 12,000
    return out


def branch(n):
    if n["D2"] >= 3 and n["D3"] >= 3:
        main = ("R1", "REPLICATED_CLEAN_FAR_LEARNABLE_REGIME (candidate)")
    elif n["D2"] == 0 and n["D3"] == 0:
        main = ("R5", "NON_REPLICATED_DISCOVERY_SIGNAL")
    else:
        main = ("R2", "SEED_SENSITIVE_LEARNABILITY")
    flags = []
    if n["D1"] >= 1 or n["D4"] >= 1:
        flags.append(("R3", "DISTANCE_PATTERN_NOT_REPLICATED"))
    if n["D5"] >= 2:
        flags.append(("R4", "DISTANCE_LIMITATION_WEAKENED"))
    return main, flags


def check_seed1(cell, r, ref):
    p, q = r["primary"], ref["primary"]
    x, z = r["secondary"], ref["secondary"]
    assert p["target_band_auc"] == q["target_band_auc"] and p["class"] == q["class"]
    assert x["class"] == z["class"]
    for k in ("a", "b", "s", "top3", "top5", "near_top1"):
        assert x[k]["k"] == z[k]["k"], (cell, k)
    for k in ("m", "near_auc_diag", "main_acc_vs_variant_oracle"):
        assert abs(x[k] - z[k]) < 1e-4, (cell, k)


def main():
    torch.set_num_threads(6)
    ref = json.loads((RES / "H68_ANALYSIS.json").read_text())["cells"]
    if "--check" in sys.argv:
        r = analyse("D2", 1)
        check_seed1("D2", r, ref["D2"])
        print("CHECK OK", r["onset"], flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in G.BANDS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    OUT_DIR.mkdir(exist_ok=True)
    runs = {c: [analyse(c, s) for s in SEEDS] for c in G.BANDS}
    for c, rs in runs.items():
        check_seed1(c, rs[0], ref[c])
    n = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs if r["seed"] in NEW) for c, rs in runs.items()}
    k5 = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in runs.items()}
    (mc, ml), flags = branch(n)
    res = {"card": "GEN4/H74_SEED_REPLICATION_CARD.md", "runs": runs, "summary": {c: summary(rs) for c, rs in runs.items()},
           "learnable_of_4_new_seeds": n, "learnable_of_5_seeds": k5, "main_case": mc, "main_label": ml, "flags": flags}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H68/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in G.BANDS for s in NEW}
    (OUT_DIR / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(mc, ml, flags, n, k5, flush=True)


if __name__ == "__main__":
    main()
