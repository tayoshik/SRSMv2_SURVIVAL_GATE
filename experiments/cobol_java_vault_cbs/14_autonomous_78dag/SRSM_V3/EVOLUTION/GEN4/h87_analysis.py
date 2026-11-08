#!/usr/bin/env python3
"""H87 IPER collision diagnostic (GEN4/H87_IPER_COLLISION_CARD.md). Inference only on H85 (24,000) and H86 (48,000) checkpoints.
Per run, on the H85 far DIAG items: I (influence of each query letter on z), P (linear decodability of each query letter from z),
E (det Gram of z under the three centre queries), R (exact float32 collisions of z_H and z_P2).
Usage (WSL venv): python h87_analysis.py          -> GEN4/RESULTS_H87/H87_ANALYSIS.json (refuses overwrite)
                  python h87_analysis.py --check  -> measures for H85 D3 s6 (not in the primary set), write nothing"""
from __future__ import annotations

import json
import random
import sys

import numpy as np
import torch
import torch.nn.functional as F

import h85_analysis as B

A, G2 = B.A, B.G2
RES85, RES86 = A.HERE / "RESULTS_H85", A.HERE / "RESULTS_H86"
RES = A.HERE / "RESULTS_H87"
OUT = RES / "H87_ANALYSIS.json"
CELLS, SEEDS = B.CELLS, B.SEEDS
LETTERS = B.LETTERS
N_FIT, BS = 20000, 500
EXACT_REL = 1e-6


def branch(k_col):
    if k_col >= 5:
        return "C1", "STATE_COLLISION_SIGNAL"
    if k_col >= 2:
        return "C2", "MIXED_COLLISION"
    return "C3", "READOUT_LIMIT_SIGNAL"


def run_class(acc_q1, acc_q2):
    if acc_q1 < 0.30 and acc_q2 >= 0.90:
        return "STATE_COLLISION"
    if acc_q1 >= 0.60:
        return "LETTER1_CARRIED"
    return "PARTIAL_CARRY"


def zs(net, toks):
    m, _, cap = net
    out = []
    with torch.no_grad():
        for i in range(0, len(toks), BS):
            m(torch.tensor([G2.ids(t) for t in toks[i:i + BS]]))
            out.append(cap["z"].clone())
    return torch.cat(out)


def letter_targets(toks, k):
    return torch.tensor([LETTERS.index(G2.query(t)[k]) for t in toks])


def fit_probe(z, y):
    torch.manual_seed(0)
    probe = torch.nn.Linear(64, len(LETTERS))
    opt = torch.optim.LBFGS(probe.parameters(), lr=1, max_iter=300, history_size=20, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(probe(z), y) + 1e-4 * probe.weight.pow(2).sum()
        loss.backward()
        return loss
    with torch.enable_grad():
        opt.step(closure)
    probe.eval()
    return probe


def roles_of(t, meta):
    ids = [G2.row_ids(t, s)[2] for s in meta["centre_slots"]]
    h = meta["hub"]
    return h, next(i for i in ids if i != h and i[0] == h[0]), next(i for i in ids if i != h and i[1] == h[1])


def measure(res_dir, cell, seed, items, abl, fit_toks):
    A.RES = res_dir
    net = A.load(cell, seed)
    toks = [e[0][0] for e in items]
    z0, zf = zs(net, toks), zs(net, fit_toks)
    out = {}
    for k in (0, 1):
        p = fit_probe(zf, letter_targets(fit_toks, k))
        with torch.no_grad():
            out[f"acc_q{k + 1}"] = float((p(z0).argmax(1) == letter_targets(toks, k)).float().mean())
            out[f"fit_acc_q{k + 1}"] = float((p(zf).argmax(1) == letter_targets(fit_toks, k)).float().mean())
    w1 = float((z0 - zs(net, abl["KEEP_2"])).pow(2).sum(1).mean())      # letter 1 replaced
    w2 = float((z0 - zs(net, abl["KEEP_1"])).pow(2).sum(1).mean())      # letter 2 replaced
    out |= {"w1": w1, "w2": w2, "rho": w1 / w2 if w2 else None, "z_sq_mean": float(z0.pow(2).sum(1).mean())}
    tri = [roles_of(e[0][0], e[1]) for e in items]
    zr = [zs(net, [A.with_query(t, r[j]) for t, r in zip(toks, tri)]) for j in range(3)]   # H, P1, P2
    mu = z0.mean(0)
    u = torch.stack([F.normalize(v - mu, dim=1) for v in zr], 1)                            # [n, 3, 64]
    gram = u @ u.transpose(1, 2)
    det = torch.linalg.det(gram.double()).numpy()
    cos_h_p2, cos_h_p1 = gram[:, 0, 2].numpy(), gram[:, 0, 1].numpy()
    diff = (zr[0] - zr[2]).norm(dim=1)
    out |= {"det_gram_median": float(np.median(det)), "det_gram_q10": float(np.quantile(det, 0.1)),
            "cos_H_P2_median": float(np.median(cos_h_p2)), "cos_H_P1_median": float(np.median(cos_h_p1)),
            "n_exact_H_P2": int((diff <= EXACT_REL * zr[0].norm(dim=1)).sum()), "n_items": len(items)}
    out["class"] = run_class(out["acc_q1"], out["acc_q2"])
    return out


def material(cell):
    items = B.far_items(cell)
    rng = random.Random(f"MTv3d2l-probefit-{cell}")
    return items, B.ablations(items), [G2.example_v3(rng, cell)[0] for _ in range(N_FIT)]


def main():
    torch.set_num_threads(4)
    if "--check" in sys.argv:
        assert [branch(k)[0] for k in range(7)] == ["C3", "C3", "C2", "C2", "C2", "C1", "C1"]
        assert run_class(0.1, 0.95) == "STATE_COLLISION" and run_class(0.7, 0.95) == "LETTER1_CARRIED" and run_class(0.4, 0.95) == "PARTIAL_CARRY"
        items, abl, fit = material("D3")
        print("CHECK", json.dumps(measure(RES85, "D3", 6, items, abl, fit)), flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    a85 = json.loads((RES85 / "H85_ANALYSIS.json").read_text())
    a86 = json.loads((RES86 / "H86_ANALYSIS.json").read_text())
    RES.mkdir(exist_ok=True)
    runs = {"H85": {}, "H86": {}}
    for c in CELLS:
        items, abl, fit = material(c)
        for tag, rd, an in (("H85", RES85, a85), ("H86", RES86, a86)):
            runs[tag][c] = []
            for r in an["runs"][c]:
                m = measure(rd, c, r["seed"], items, abl, fit)
                runs[tag][c].append({"seed": r["seed"], "class_far": r["primary"]["class"], "TWO_LETTER": r["TWO_LETTER"], **m})
                print(tag, c, r["seed"], m["class"], round(m["acc_q1"], 3), round(m["acc_q2"], 3), flush=True)
    primary = [x for c in CELLS for x in runs["H85"][c] if x["class_far"] == "LEARNABLE"]
    k_col = sum(x["class"] == "STATE_COLLISION" for x in primary)
    bc, bl = branch(k_col)
    res = {"card": "GEN4/H87_IPER_COLLISION_CARD.md", "primary_set": [[c, x["seed"]] for c in CELLS for x in runs["H85"][c] if x["class_far"] == "LEARNABLE"],
           "k_col": k_col, "n_primary": len(primary), "branch": bc, "label": bl, "runs": runs}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(bc, bl, k_col, len(primary), flush=True)


if __name__ == "__main__":
    main()
