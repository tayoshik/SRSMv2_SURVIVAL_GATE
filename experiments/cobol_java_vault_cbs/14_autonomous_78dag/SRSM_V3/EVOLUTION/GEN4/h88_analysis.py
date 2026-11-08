#!/usr/bin/env python3
"""H88 analysis (card sections 3-4). Inference only; per-run measures are the h85_analysis ones (frozen h74_analysis definitions plus
role accuracy and query-letter ablation) on the SF2 checkpoints in RESULTS_H88; control audit against H85 TG; optional H87 measures.
Usage (WSL venv): python h88_analysis.py [--with-h87] -> GEN4/RESULTS_H88/H88_ANALYSIS.json (refuses overwrite)
                  python h88_analysis.py --check       -> test branch(), write nothing"""
from __future__ import annotations

import json
import sys

import torch

import ld_h88 as X
import h85_analysis as B
import h87_analysis as P

T, A, GC, E = X.T, B.A, B.GC, X.E
RES, RES85 = A.HERE / "RESULTS_H88", A.HERE / "RESULTS_H85"
OUT = RES / "H88_ANALYSIS.json"
CELL, SEEDS = X.CELL, X.SEEDS


def branch(k, invalid):
    if invalid:
        return "INVALID", "INVALID_ROUTE"
    if k >= 3:
        return "S1", "MULTI_SEED_BREAKTHROUGH_OBSERVED"
    if k >= 1:
        return "S2", "PARTIAL_BREAKTHROUGH_OBSERVED"
    return "S3", "NO_BREAKTHROUGH_AT_24000"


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


def main():
    if "--check" in sys.argv:
        assert [branch(k, False)[0] for k in range(5)] == ["S3", "S2", "S2", "S1", "S1"] and branch(4, True)[0] == "INVALID"
        print("CHECK OK", T.STEPS, T.RES.name, X.M1.Net("TG").arm, flush=True)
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
    if "--with-h87" in sys.argv:
        it, ab, fit = P.material(CELL)
        for r in runs:
            r["h87"] = P.measure(RES, CELL, r["seed"], it, ab, fit)
    k = sum(r["TWO_LETTER"] for r in runs)
    invalid = [r["seed"] for r in runs if r["two_letter"]["ablation"]["NONE"]["p"] >= B.NONE_MAX]
    bc, bl = branch(k, invalid)
    h85 = {r["seed"]: r for r in json.loads((RES85 / "H85_ANALYSIS.json").read_text())["runs"][CELL]}
    control = {str(s): {"class": h85[s]["primary"]["class"], "far_auc": h85[s]["primary"]["target_band_auc"], "TWO_LETTER": h85[s]["TWO_LETTER"],
                        "acc_H": h85[s]["two_letter"]["by_role"]["H"]["p"], "full": h85[s]["two_letter"]["full"]["p"]} for s in SEEDS + [10]}
    res = {"card": "GEN4/H88_SF2_TWO_LETTER_CARD.md", "arm": X.ARM, "cell": CELL, "generator": B.G2.VERSION, "runs": runs,
           "K_two_letter": k, "k_learnable": sum(r["primary"]["class"] == "LEARNABLE" for r in runs), "branch": bc, "label": bl,
           "invalid_route_seeds": invalid, "data_audit": data, "control_h85_tg": control,
           "env": {"python": sys.version.split()[0], "torch": torch.__version__, "threads": torch.get_num_threads()}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H88/H68_{CELL}_s{s}.pt": GC.file_sha256(RES / f"H68_{CELL}_s{s}.pt") for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, k, invalid, flush=True)


if __name__ == "__main__":
    main()
