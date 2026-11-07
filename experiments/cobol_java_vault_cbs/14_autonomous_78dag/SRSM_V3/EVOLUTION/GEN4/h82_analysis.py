#!/usr/bin/env python3
"""H82 analysis (H82 card sections 1-3). Inference only; per-run definitions are the h74_analysis functions, pointed at RESULTS_H82.
Usage (WSL venv): python h82_analysis.py          -> GEN4/RESULTS_H82/H82_ANALYSIS.json (refuses overwrite)
                  python h82_analysis.py --check  -> test outcome() and branch(), write nothing"""
from __future__ import annotations

import json
import sys

import torch

import h74_analysis as A
from ld_h82 import RUNS

RES81 = A.HERE / "RESULTS_H81"
RES = A.HERE / "RESULTS_H82"
OUT = RES / "H82_ANALYSIS.json"


def outcome(r):
    if r["primary"]["class"] != "LEARNABLE":
        return "REGRESSED"
    if r["secondary"]["class"] == "LOCALIZED" and r["secondary"]["main_acc_vs_variant_oracle"] >= 0.80:
        return "RESOLVED"
    return "PERSISTENT_PARTIAL"


def branch(outcomes):
    n = sum(o == "RESOLVED" for o in outcomes)
    return {2: ("T1", "FLAGS_TRANSITIONAL"), 1: ("T2", "FLAG_MIXED"), 0: ("T3", "FLAGS_PERSIST")}[n]


def pairing(c, s):
    a = json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"][:48]
    b = json.loads((RES81 / f"H68_{c}_s{s}.json").read_text())["curve"]
    assert [x["step"] for x in a] == [x["step"] for x in b]
    return max(abs(x["far_auc"] - y["far_auc"]) for x, y in zip(a, b))


def fake(cls, loc, qs):
    return {"primary": {"class": cls}, "secondary": {"class": loc, "main_acc_vs_variant_oracle": qs}}


def main():
    if "--check" in sys.argv:
        o = [outcome(fake("LEARNABLE", "LOCALIZED", 0.80)), outcome(fake("LEARNABLE", "LOCALIZED", 0.79)),
             outcome(fake("LEARNABLE", "PARTIAL", 0.95)), outcome(fake("NOT_LEARNABLE", "LOCALIZED", 0.95))]
        assert o == ["RESOLVED", "PERSISTENT_PARTIAL", "PERSISTENT_PARTIAL", "REGRESSED"], o
        assert [branch(x)[0] for x in (["RESOLVED"] * 2, ["RESOLVED", "REGRESSED"], ["PERSISTENT_PARTIAL"] * 2)] == ["T1", "T2", "T3"]
        print("CHECK OK", flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c, s in RUNS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    for c, s in RUNS:
        fp = [json.loads((d / f"H81_{c}_s{s}_train_fp.json").read_text())["fingerprint"] for d in (RES81, RES)]
        assert fp[0] == fp[1], (c, s, "training items differ from H81")
    torch.set_num_threads(6)
    A.RES = RES
    runs = {f"{c}_s{s}": A.analyse(c, s) for c, s in RUNS}
    out = {k: outcome(r) for k, r in runs.items()}
    bc, bl = branch(list(out.values()))
    res = {"card": "GEN4/H82_TRANSITION_CARD.md", "runs": runs, "outcome": out, "branch": bc, "label": bl,
           "pairing_max_abs_auc_diff_first_24000": {f"{c}_s{s}": pairing(c, s) for c, s in RUNS}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H82/H68_{c}_s{s}.pt": A.GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c, s in RUNS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, out, flush=True)


if __name__ == "__main__":
    main()
