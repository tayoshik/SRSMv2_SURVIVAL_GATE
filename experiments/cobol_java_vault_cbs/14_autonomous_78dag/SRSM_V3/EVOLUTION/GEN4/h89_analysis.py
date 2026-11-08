#!/usr/bin/env python3
"""H89 analysis (card sections 3-4). Inference only; per-run measures as H88 (h85_analysis definitions) on the SF2 checkpoints in
RESULTS_H89 at 48,000; control H86 TG 48,000 and H88 SF2 24,000; secondary: first LEARNABLE-AUC checkpoint and far_gate / mix values.
Usage (WSL venv): python h89_analysis.py         -> GEN4/RESULTS_H89/H89_ANALYSIS.json (refuses overwrite)
                  python h89_analysis.py --check -> test branch(), write nothing"""
from __future__ import annotations

import json
import sys

import torch

import ld_h89 as Y
import h85_analysis as B

X, T, A, GC, E = Y.X, Y.T, B.A, B.GC, Y.X.E
RES, RES85, RES86, RES88 = (A.HERE / f"RESULTS_H{n}" for n in (89, 85, 86, 88))
OUT = RES / "H89_ANALYSIS.json"
CELL, SEEDS = X.CELL, X.SEEDS
AUC_LEARN = 0.65


def branch(k, invalid):
    if invalid:
        return "INVALID", "INVALID_ROUTE"
    if k >= 3:
        return "T1", "MULTI_SEED_BREAKTHROUGH_AT_48000"
    if k >= 1:
        return "T2", "PARTIAL_BREAKTHROUGH_AT_48000"
    return "T3", "NO_BREAKTHROUGH_AT_48000"


def audit():
    ref = {"dev": B.digests(t for t, *_ in E.make("dev", CELL, T.N_DEV)), "test": B.digests(t for t, *_ in E.make("test", CELL, T.N_TEST)),
           "diag": B.digests(e[0][0] for e in B.diag(CELL))}
    out = {}
    for s in SEEDS:
        fresh = E.fresh_train(CELL, s)
        side = json.loads((RES / f"H85_{CELL}_s{s}_train_fp.json").read_text())
        side85 = json.loads((RES85 / f"H85_{CELL}_s{s}_train_fp.json").read_text())
        fp = GC.fingerprint([(" ".join(t), y) for t, y, *_ in fresh])
        assert side["n"] == T.N_TRAIN and side["fingerprint"] == fp, s
        f = B.digests(t for t, *_ in fresh)
        out[s] = {"fingerprint": fp, "equals_h85_tg": side85["fingerprint"] == fp, "n_unique": len(f)} | {f"overlap_{k}": len(f & v) for k, v in ref.items()}
    return out


def first_auc(s):
    log = json.loads((RES / f"H68_{CELL}_s{s}.json").read_text())
    assert log["steps"] == T.STEPS, log["steps"]
    return next((c["step"] for c in log["curve"] if c["far_auc"] >= AUC_LEARN), None)


def gates(s):
    sd = torch.load(RES / f"H68_{CELL}_s{s}.pt", map_location="cpu", weights_only=False)["state"]
    return {k: [round(x, 4) for x in v.float().flatten().tolist()] for k, v in sd.items() if k.endswith(("attn.far_gate", "attn.mix"))}


def control(path, key):
    d = json.loads(path.read_text())["runs"]
    runs = d[CELL] if isinstance(d, dict) else d
    by = {r["seed"]: r for r in runs}
    return {str(s): {"class": by[s]["primary"]["class"], "far_auc": by[s]["primary"]["target_band_auc"], "TWO_LETTER": by[s]["TWO_LETTER"],
                     "acc_H": by[s]["two_letter"]["by_role"]["H"]["p"], "full": by[s]["two_letter"]["full"]["p"]} for s in key if s in by}


def main():
    if "--check" in sys.argv:
        assert [branch(k, False)[0] for k in range(5)] == ["T3", "T2", "T2", "T1", "T1"] and branch(4, True)[0] == "INVALID"
        print("CHECK OK", T.STEPS, T.RES.name, X.M1.Net("TG").arm, X.M1.RSS_LIMIT_MB, flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [s for s in SEEDS if not (RES / f"H68_{CELL}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing} (INCOMPLETE)")
    torch.set_num_threads(2)
    B.RES = A.RES = RES
    data = audit()
    runs = [A.analyse(CELL, s) for s in SEEDS]
    items = B.far_items(CELL)
    abl = B.ablations(items)
    for r in runs:
        r["two_letter"] = B.measure(CELL, r["seed"], items, abl)
        r["TWO_LETTER"] = r["primary"]["class"] == "LEARNABLE" and r["two_letter"]["by_role"]["H"]["p"] >= B.ACC_H_MIN
        r["first_far_auc_065_step"] = first_auc(r["seed"])
        r["gates"] = gates(r["seed"])
    k = sum(r["TWO_LETTER"] for r in runs)
    invalid = [r["seed"] for r in runs if r["two_letter"]["ablation"]["NONE"]["p"] >= B.NONE_MAX]
    bc, bl = branch(k, invalid)
    res = {"card": "GEN4/H89_SF2_48K_CARD.md", "arm": X.ARM, "cell": CELL, "steps": T.STEPS, "generator": B.G2.VERSION, "runs": runs,
           "K_two_letter": k, "k_learnable": sum(r["primary"]["class"] == "LEARNABLE" for r in runs), "branch": bc, "label": bl,
           "invalid_route_seeds": invalid, "data_audit": data,
           "control_h86_tg_48000": control(RES86 / "H86_ANALYSIS.json", SEEDS + [10]),
           "reference_h88_sf2_24000": control(RES88 / "H88_ANALYSIS.json", SEEDS),
           "env": {"python": sys.version.split()[0], "torch": torch.__version__, "threads": torch.get_num_threads()}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H89/H68_{CELL}_s{s}.pt": GC.file_sha256(RES / f"H68_{CELL}_s{s}.pt") for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, k, invalid, flush=True)


if __name__ == "__main__":
    main()
