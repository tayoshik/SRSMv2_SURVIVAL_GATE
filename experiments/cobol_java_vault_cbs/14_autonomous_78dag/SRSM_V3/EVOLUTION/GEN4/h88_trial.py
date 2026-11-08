#!/usr/bin/env python3
"""H88 compatibility and speed trial (card section 2). Seed 10, D3, 1,000 updates into a scratch folder; the model is discarded and its
accuracy is never read. Writes GEN4/RESULTS_H88/H88_TRIAL.json with the checks, the timings, the per-run estimate and start_ok.
Usage (WSL venv): python h88_trial.py SCRATCH_DIR"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import ld_h88 as X
import h85_analysis as B
import h87_analysis as P
from srsm_sf2_attention import SF2Attention

T, M1, A = X.T, X.M1, B.A
OUT = T.HERE / "RESULTS_H88" / "H88_TRIAL.json"
SEED, STEPS = 10, 1000
LIMIT_MIN, RSS_MAX, H87_CAP_MIN = 80, 1400, 14


def compat():
    torch.manual_seed(SEED)
    M1.VOCAB = T.G.VOCAB
    m = M1.Net("TG")
    assert m.arm == "SF2" and all(isinstance(b.attn, SF2Attention) for b in m.blocks)
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    head = torch.nn.Linear(64, T.G.N_SLOT)
    ex = X.E.make("dev", X.CELL, 16)
    ids, y = T.batch(ex)
    main = F.cross_entropy(m(ids), y)
    aux = F.cross_entropy(head(cap["z"]), torch.tensor([e[2] for e in ex]))
    (main + aux).backward()
    g_sal = [float(b.attn.salience.weight.grad.abs().sum()) for b in m.blocks]
    g_head = float(head.weight.grad.abs().sum())
    out = {"arm": m.arm, "z_shape": list(cap["z"].shape), "main_loss": float(main), "aux_loss": float(aux),
           "grad_salience_l1": g_sal, "grad_aux_head_l1": g_head,
           "n_params_SF2": sum(p.numel() for p in m.parameters()), "n_params_TG": sum(p.numel() for p in X._NET("TG").parameters())}
    out["ok"] = (out["z_shape"] == [16, 64] and torch.isfinite(main).item() and torch.isfinite(aux).item()
                 and all(g > 0 for g in g_sal) and g_head > 0)
    return out


def main():
    t_all = time.time()
    scratch = Path(sys.argv[1])
    scratch.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(exist_ok=True)
    res = {"card": "GEN4/H88_SF2_TWO_LETTER_CARD.md", "seed": SEED, "steps": STEPS, "scratch": str(scratch),
           "env": {"python": sys.version.split()[0], "torch": torch.__version__}}
    res["compat"] = compat()
    print("COMPAT", json.dumps(res["compat"]), flush=True)
    if not res["compat"]["ok"]:
        res["start_ok"] = False
        OUT.write_text(json.dumps(res, indent=1) + "\n")
        raise SystemExit("STOP: compatibility")
    T.STEPS, T.RES = STEPS, scratch
    sys.argv[1:] = [X.CELL, str(SEED)]
    t0 = time.time()
    T.main()
    wall_main = time.time() - t0
    tr = json.loads((scratch / f"H68_{X.CELL}_s{SEED}.json").read_text())
    s = [c["s"] for c in tr["curve"]]
    seg = [s[0], s[1] - s[0]]
    fixed = wall_main - s[-1]                    # data build + test fingerprint + bootstrap + save
    t1 = time.time()
    A.RES = scratch
    A.analyse(X.CELL, SEED)
    items = B.far_items(X.CELL)
    B.measure(X.CELL, SEED, items, B.ablations(items))
    t_an = time.time() - t1
    est = fixed + 48 * max(seg) + t_an
    res |= {"wall_main_s": wall_main, "segments_s": seg, "fixed_s": fixed, "analysis_s": t_an, "max_rss_mb": tr["max_rss_mb"],
            "per_run_estimate_min": est / 60, "limit_min": LIMIT_MIN}
    res["start_ok"] = est / 60 <= LIMIT_MIN and tr["max_rss_mb"] <= RSS_MAX
    t_h87 = None
    if res["start_ok"] and (time.time() - t_all) / 60 <= H87_CAP_MIN:
        t2 = time.time()
        it, abl, fit = P.material(X.CELL)
        P.measure(scratch, X.CELL, SEED, it, abl, fit)
        t_h87 = time.time() - t2
    res["h87_s"] = t_h87
    res["with_h87"] = t_h87 is not None and (est + t_h87) / 60 <= LIMIT_MIN
    res["trial_wall_min"] = (time.time() - t_all) / 60
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("TRIAL", json.dumps({k: v for k, v in res.items() if k not in ("compat", "env")}), flush=True)


if __name__ == "__main__":
    main()
