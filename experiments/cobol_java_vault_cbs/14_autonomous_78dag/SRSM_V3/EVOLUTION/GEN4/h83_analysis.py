#!/usr/bin/env python3
"""H83 analysis (H83 card sections 2-3). Inference only. Per-run definitions are h74_analysis.analyse, with a fitted linear probe on z
in place of the aux head; the same probe procedure is applied to the paired H81 ON checkpoints.
Usage (WSL venv): python h83_analysis.py          -> GEN4/RESULTS_H83/H83_ANALYSIS.json (refuses overwrite)
                  python h83_analysis.py --check  -> test branch() and fit the probe on H81 D3 s7, write nothing"""
from __future__ import annotations

import json
import random
import sys

import numpy as np
import torch
import torch.nn.functional as F

import h74_analysis as A
import ld_h81 as D
from h66_analysis import learned_by

G, GC = A.G, A.GC
RES81 = A.HERE / "RESULTS_H81"
RES = A.HERE / "RESULTS_H83"
OUT = RES / "H83_ANALYSIS.json"
CELLS, SEEDS = D.CELLS, D.SEEDS
N_FIT = 20000
_load = A.load


def branch(k_d3):
    if k_d3 >= 4:
        return "P1", "H60_NOT_REQUIRED_SIGNAL_D3"
    if k_d3 >= 2:
        return "P2", "H60_PARTIAL_DEPENDENCE_D3"
    return "P3", "H60_DEPENDENCE_SIGNAL_D3"


def fit_probe(m, cap, cell):
    rng = random.Random(f"MTv3d-probefit-{cell}")
    ex = [G.example_v3(rng, cell) for _ in range(N_FIT)]
    zs = []
    with torch.no_grad():
        for i in range(0, N_FIT, 500):
            m(torch.tensor([G.ids(t) for t, *_ in ex[i:i + 500]]))
            zs.append(cap["z"].clone())
    z, slot = torch.cat(zs), torch.tensor([e[2] for e in ex])
    torch.manual_seed(0)
    probe = torch.nn.Linear(64, G.N_SLOT)
    opt = torch.optim.LBFGS(probe.parameters(), lr=1, max_iter=300, history_size=20, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(probe(z), slot) + 1e-4 * probe.weight.pow(2).sum()
        loss.backward()
        return loss
    with torch.enable_grad():
        opt.step(closure)
    probe.eval()
    with torch.no_grad():
        acc = float((probe(z).argmax(1) == slot).float().mean())
    return probe, acc


def probe_load(fit_acc):
    def load(cell, seed):
        m, _, cap = _load(cell, seed)
        probe, acc = fit_probe(m, cap, cell)
        fit_acc[(cell, seed)] = acc
        return m, probe, cap
    return load


def analyse_probe(res_dir, cell, seed):
    acc = {}
    A.RES, A.load = res_dir, probe_load(acc)
    with torch.no_grad():
        r = A.analyse(cell, seed)
    r["secondary"]["probe_fit_top1"] = acc[(cell, seed)]
    return r


def main():
    torch.set_num_threads(6)
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in (0, 1, 2, 3, 4, 5)] == ["P3", "P3", "P2", "P2", "P1", "P1"]
        r = analyse_probe(RES81, "D3", 7)
        print("CHECK OK probe on H81 D3 s7:", r["secondary"]["probe_fit_top1"], r["secondary"]["class"], r["secondary"]["a"]["p"], r["secondary"]["s"]["p"], flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    missing = [f"{c}_s{s}" for c in CELLS for s in SEEDS if not (RES / f"H68_{c}_s{s}.json").exists()]
    if missing:
        raise SystemExit(f"STOP: missing runs {missing}")
    for c in CELLS:
        for s in SEEDS:
            assert json.loads((RES / f"H83_{c}_s{s}_h60.json").read_text()) == {"h60": "OFF", "lambda": 0.0}, (c, s)
            fp = [json.loads((d / f"H81_{c}_s{s}_train_fp.json").read_text())["fingerprint"] for d in (RES81, RES)]
            assert fp[0] == fp[1], (c, s, "training items differ from H81")
    off = {c: [analyse_probe(RES, c, s) for s in SEEDS] for c in CELLS}
    on = {c: [analyse_probe(RES81, c, s) for s in SEEDS] for c in CELLS}
    on_class = {c: {r["seed"]: r["primary"]["class"] for r in rs} for c, rs in on.items()}
    kc = {c: sum(r["primary"]["class"] == "LEARNABLE" for r in rs) for c, rs in off.items()}
    bc, bl = branch(kc["D3"])
    flags = []
    if kc["D5"] >= 4:
        flags.append(["D5_OFF_MAJORITY"])
    if kc["D5"] == 0:
        flags.append(["D5_OFF_NONE"])
    flags += [["UNLOCALIZED_LEARNER", c, r["seed"]] for c in CELLS for r in off[c] if r["primary"]["class"] == "LEARNABLE"
              and (r["secondary"]["class"] != "LOCALIZED" or r["secondary"]["main_acc_vs_variant_oracle"] < 0.80)]
    flags += [["OFF_ONLY_LEARNER", c, r["seed"]] for c in CELLS for r in off[c] if r["primary"]["class"] == "LEARNABLE" and on_class[c][r["seed"]] != "LEARNABLE"]
    paired = {c: {str(s): {"on": on_class[c][s], "off": r["primary"]["class"],
                           "on_first_learnable": a["onset"]["first_learnable_ckpt"], "off_first_learnable": r["onset"]["first_learnable_ckpt"]}
                  for s, r, a in zip(SEEDS, off[c], on[c])} for c in CELLS}
    curves = {(c, s): json.loads((RES / f"H68_{c}_s{s}.json").read_text())["curve"] for c in CELLS for s in SEEDS}
    res = {"card": "GEN4/H83_H60_OFF_CARD.md", "off_runs": off, "on_runs_probe": on, "summary_off": {c: A.summary(rs) for c, rs in off.items()},
           "k_off_by_cell": kc, "branch": bc, "label": bl, "flags": flags, "paired": paired,
           "cumulative_learnable_ckpt_off": {str(t): sum(learned_by(v, t) for v in curves.values()) for t in range(1000, 24001, 1000)}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    sha = {f"RESULTS_H83/H68_{c}_s{s}.pt": GC.file_sha256(RES / f"H68_{c}_s{s}.pt") for c in CELLS for s in SEEDS}
    (RES / "PT_SHA256.json").write_text(json.dumps(sha, indent=1) + "\n")
    print(bc, bl, flags, kc, flush=True)


if __name__ == "__main__":
    main()
