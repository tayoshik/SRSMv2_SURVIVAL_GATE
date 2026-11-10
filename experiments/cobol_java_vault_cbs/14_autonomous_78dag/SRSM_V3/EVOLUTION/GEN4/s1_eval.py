#!/usr/bin/env python3
"""Stage 1 evaluation (GEN4/S1_CARD.md). Opened only after all four runs are valid. Forward only.
Primary: far C_m with the true Oq positions forced and gate-bypassed in both arms; paired context bootstrap Oq - sham per seed.
Per-seed classes S1 / SDelta / SR / S1' / SQ / S0 and overall branch O1 / O2 / O3c / ODelta / O1' / O3b / O3a (card section 4).
Usage (WSL venv): python s1_eval.py OUTDIR [--check] -> OUTDIR/S1_EVAL.json (refuses overwrite)"""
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
import h95_diag as X  # noqa: E402
import h98_metrics as M  # noqa: E402
import h99_prep as H  # noqa: E402
import h100_oqm_infer as O  # noqa: E402

SEEDS, N_FAR, N_NEAR, DELTA, NEAR_FLAG = [10, 11], 1000, 500, 0.10, -0.05


def items():
    rng = random.Random("MTv3d2l-S1-D3")
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, N_FAR) if ex[3] else (near, N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    return X.items(far), X.items(near)


def load(path):
    M1.VOCAB = G2.VOCAB
    m = M1.Net("SF2")
    st = torch.load(path, map_location="cpu", weights_only=False)
    m.load_state_dict(st["state"])
    return H.install(m.eval())


def boot_mean(xs, tag, n_boot=2000):
    n, rng = len(xs), random.Random(f"S1-{tag}")
    ms = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return {"mean": sum(xs) / n, "lo": ms[int(0.025 * n_boot)], "hi": ms[int(0.975 * n_boot) - 1]}


def condition(model, its, arm):
    rows = M.per_context(O.forced_fn(model, arm), its)[0]
    return {"cm": H.per_context_cm(rows, len(its)), "triple": O.triple(rows, len(its)), "measures": M.measures(rows)}


def near_metrics(model, its):
    L = {r: X.logits_for(model, its, r).argmax(-1).tolist() for r in X.ROLES}
    ok = {r: [int(L[r][i] == it["lab"][r]) for i, it in enumerate(its)] for r in X.ROLES}
    return {"rb": [(ok["H"][i] + ok["P1"][i] + ok["P2"][i]) / 3 for i in range(len(its))],
            "triple": [float(ok["H"][i] and ok["P1"][i] and ok["P2"][i]) for i in range(len(its))]}


def classify(d, q, s):
    if d["lo"] > 0 and d["diff"] > DELTA and q["lo"] > 0:
        return "S1"
    if d["lo"] > 0 and q["lo"] > 0:
        return "SDelta"
    if d["hi"] < 0:
        return "SR"
    if q["lo"] > 0 and s["lo"] > 0:
        return "S1prime"
    if q["lo"] > 0:
        return "SQ"
    return "S0"


def branch(classes):
    n1 = classes.count("S1")
    if n1 == 2:
        return "O1"
    if n1 == 1:
        return "O2"
    for c, b in (("SR", "O3c"), ("SDelta", "ODelta"), ("S1prime", "O1prime"), ("SQ", "O3b")):
        if c in classes:
            return b
    return "O3a"


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    far, near = items()
    if "--check" in sys.argv:
        m = H.install(__import__("h90_near_pair").load("SF2", X.RES88, 6))
        c = condition(m, far[:30], "oq")
        print("CHECK", len(far), len(near), round(sum(c["cm"]) / 30, 3), classify({"lo": 0.01, "diff": 0.2}, {"lo": 0.01}, {"lo": -0.1}),
              branch(["S1", "S0"]), branch(["SQ", "S0"]), flush=True)
        return
    res_path = out / "S1_EVAL.json"
    if res_path.exists():
        raise SystemExit("STOP: exists")
    for s in SEEDS:
        for arm in ("oq", "sham"):
            assert (out / f"S1_{arm}_s{s}.pt").exists(), f"missing run {arm} s{s}"
    t0, res = time.time(), {"card": "GEN4/S1_CARD.md", "n_far": N_FAR, "n_near": N_NEAR, "seeds": []}
    for s in SEEDS:
        mo, ms_ = load(out / f"S1_oq_s{s}.pt"), load(out / f"S1_sham_s{s}.pt")
        pr = {"oq": condition(mo, far, "oq"), "sham": condition(ms_, far, "oq")}
        nat = {"oq": condition(mo, far, None), "sham": condition(ms_, far, None)}
        own = {"oq": pr["oq"], "sham": condition(ms_, far, "sham")}
        nr = {"oq": near_metrics(mo, near), "sham": near_metrics(ms_, near)}
        d = H.paired_boot(pr["oq"]["cm"], pr["sham"]["cm"], f"D{s}")
        q, sh = boot_mean(pr["oq"]["cm"], f"Q{s}"), boot_mean(pr["sham"]["cm"], f"S{s}")
        cls = classify(d, q, sh)
        near_d = H.paired_boot(nr["oq"]["triple"], nr["sham"]["triple"], f"N{s}")
        res["seeds"].append({
            "seed": s, "class": cls, "D_cm": d, "Q_cm": q, "S_cm": sh,
            "secondary_A_triple": {"diff": H.paired_boot(pr["oq"]["triple"], pr["sham"]["triple"], f"T{s}"), "oq_abs": boot_mean(pr["oq"]["triple"], f"TA{s}"),
                                   "floor": 1 / 6},
            "natural": {k: {"cm": sum(v["cm"]) / N_FAR, "triple": sum(v["triple"]) / N_FAR} for k, v in nat.items()},
            "own_arm": {k: {"cm": boot_mean(v["cm"], f"own{k}{s}"), "triple": sum(v["triple"]) / N_FAR} for k, v in own.items()},
            "measures_primary": {k: v["measures"] for k, v in pr.items()},
            "near": {k: {"rb": sum(v["rb"]) / N_NEAR, "triple": sum(v["triple"]) / N_NEAR} for k, v in nr.items()},
            "near_triple_oq_minus_sham": near_d, "near_loss_flag": near_d["diff"] <= NEAR_FLAG})
        print("SEED", s, cls, {k: round(v, 3) for k, v in d.items()}, round(time.time() - t0), flush=True)
    res["branch"] = branch([r["class"] for r in res["seeds"]])
    res["seconds"] = round(time.time() - t0)
    res_path.write_text(json.dumps(res, indent=1) + "\n")
    print("BRANCH", res["branch"], flush=True)


if __name__ == "__main__":
    main()
