#!/usr/bin/env python3
"""H96 post-hoc descriptive tabulations after H95 (owner-forwarded integrated review, 2026-11-09). Labelled POST HOC: none of these
was in a pre-fixed list; nothing here enters any rule. Existing checkpoints and the H94 items only; no training, no new intervention.
(a) triple accuracy, within-pair prediction change by correctness; (b) TG contexts with a correct L1 pair: margins, rerun identity;
(c) gate dL/dg on far / near / mixed batches of 16 (training batch size), finite-difference sign check;
(d) near-far gradient cosine by parameter group, norms, |g_n + g_f| ratio, same-distribution noise baseline.
Usage (WSL venv): python h96_posthoc.py -> GEN4/RESULTS_H96/H96_POSTHOC.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h95_diag as X  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h91_forward_diag as D  # noqa: E402
import h94_analysis as A  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H96"
OUT = RES / "H96_POSTHOC.json"


def logits3(model, its):
    return {r: X.logits_for(model, its, r) for r in X.ROLES}


def behaviour(model, its):
    L = logits3(model, its)
    pr = {r: L[r].argmax(-1).tolist() for r in X.ROLES}
    n = len(its)
    ok = {r: [int(pr[r][i] == it["lab"][r]) for i, it in enumerate(its)] for r in X.ROLES}
    tri = [ok["H"][i] * ok["P1"][i] * ok["P2"][i] for i in range(n)]
    out = {"triple": X.mean(tri), "triple_n": sum(tri), "n": n}
    for name, o in (("L1_H_P2", "P2"), ("L2_H_P1", "P1")):
        ch = [float(pr["H"][i] != pr[o][i]) for i in range(n)]
        hc = [i for i in range(n) if ok["H"][i]]
        hw = [i for i in range(n) if not ok["H"][i]]
        out[name] = {"change_rate": X.mean(ch), "change_rate_H_correct": X.mean([ch[i] for i in hc]) if hc else None,
                     "change_rate_H_wrong": X.mean([ch[i] for i in hw]) if hw else None,
                     "change_rate_by_H_label": [X.mean([ch[i] for i in range(n) if its[i]["lab"]["H"] == c] or [float("nan")]) for c in range(3)]}
    return out, L, ok


def margin_of(L, i):
    v = L[i].sort(descending=True).values
    return float(v[0] - v[1])


def tg_l1_cases(model, its):
    _, L, ok = behaviour(model, its)
    _, L2, _ = behaviour(model, its)
    same = all(torch.equal(L[r], L2[r]) for r in X.ROLES)
    cases = [{"i": i, "margin_H": margin_of(L["H"], i), "margin_P2": margin_of(L["P2"], i),
              "query_H": its[i]["tri"]["H"], "query_P2": its[i]["tri"]["P2"]} for i in range(len(its)) if ok["H"][i] and ok["P2"][i]]
    med = sorted(min(margin_of(L["H"], i), margin_of(L["P2"], i)) for i in range(len(its)))
    return {"rerun_identical": same, "cases": cases, "all_contexts_min_margin_median": med[len(med) // 2],
            "queries_differ_only_in_letter1": all(it["tri"]["H"][1] == it["tri"]["P2"][1] and it["tri"]["H"][0] != it["tri"]["P2"][0] for it in its)}


def trained(res, s):
    m, _ = D.build("SF2", s, res / f"H68_{X.CELL}_s{s}.pt")
    head = torch.nn.Linear(64, G2.N_SLOT)
    head.load_state_dict(torch.load(res / f"H68_{X.CELL}_s{s}.pt", map_location="cpu", weights_only=False)["aux_head"])
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))

    def loss(batch):
        ids = torch.tensor([G2.ids(it["toks"]) for it in batch])
        return F.cross_entropy(m(ids), torch.tensor([it["y"] for it in batch])) + \
            F.cross_entropy(head(cap["z"]), torch.tensor([it["cs0"] for it in batch]))
    named = [(n, p) for n, p in m.named_parameters()] + [(f"aux.{n}", p) for n, p in head.named_parameters()]
    return m, loss, named


def gate_grads(res, s, far, near):
    m, loss, named = trained(res, s)
    gates = [b.attn.far_gate for b in m.blocks]
    rng = random.Random(f"H96-mix-{s}")
    out = {}
    for kind in ("far", "near", "mixed"):
        gs = [[], []]
        for j in range(20):
            if kind == "mixed":
                b = [rng.choice(far) if rng.random() < 0.5 else rng.choice(near) for _ in range(16)]
            else:
                src = far if kind == "far" else near
                b = src[j * 16:(j + 1) * 16]
            g = torch.autograd.grad(loss(b), gates)
            for l in range(2):
                gs[l].append(float(g[l]))
        out[kind] = [{"mean": X.mean(v), "share_positive_closes": X.mean([float(x > 0) for x in v]),
                      "se": (sum((x - X.mean(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5 / len(v) ** 0.5} for v in gs]
    b, eps, fd = far[:16], 1e-3, []
    with torch.no_grad():
        for l in range(2):
            g0 = float(gates[l])
            gates[l].fill_(g0 + eps)
            lp = float(loss(b))
            gates[l].fill_(g0 - eps)
            lm = float(loss(b))
            gates[l].fill_(g0)
            fd.append((lp - lm) / (2 * eps))
    ad = [float(x) for x in torch.autograd.grad(loss(b), gates)]
    out["finite_difference"] = {"fd": fd, "autograd": ad, "sign_agrees": [(a > 0) == (f > 0) for a, f in zip(ad, fd)]}
    return out


def group(n):
    if n.startswith("aux."):
        return "aux_head"
    if n.startswith(("emb", "pos")):
        return "embeddings"
    if n.startswith(("nf", "head")):
        return "output"
    l = n.split(".")[1]
    if ".attn." in n:
        part = n.split(".")[3]
        if part in ("q_proj", "k_proj", "v_proj", "o_proj"):
            return f"L{l}_qkvo"
        if part in ("salience", "far_gate"):
            return f"L{l}_sal_gate"
        return f"L{l}_attn_other"
    return f"L{l}_other"


def cosine_decomp(res, s, far, near):
    m, loss, named = trained(res, s)
    params = [p for _, p in named]
    groups = sorted({group(n) for n, _ in named})

    def grad(b):
        g = torch.autograd.grad(loss(b), params, allow_unused=True)
        return [torch.zeros_like(p) if x is None else x for x, p in zip(g, params)]

    def flat(g, sel=None):
        return torch.cat([x.reshape(-1) for (n, _), x in zip(named, g) if sel is None or sel(n)])

    def cos(a, b):
        return float((a @ b) / (a.norm() * b.norm()).clamp(min=1e-30))
    rec = {"all": [], "no_output_aux": [], "ratio_sum_norm": [], "norm_near": [], "norm_far": [], "dot": [], "noise_far_far": [], "noise_near_near": []}
    per = {g: [] for g in groups}
    for j in range(10):
        gf, gn = grad(far[j * 50:(j + 1) * 50]), grad(near[j * 50:(j + 1) * 50])
        a, b = flat(gn), flat(gf)
        rec["all"].append(cos(a, b))
        sel = lambda n: group(n) not in ("output", "aux_head")  # noqa: E731
        rec["no_output_aux"].append(cos(flat(gn, sel), flat(gf, sel)))
        rec["norm_near"].append(float(a.norm()))
        rec["norm_far"].append(float(b.norm()))
        rec["dot"].append(float(a @ b))
        rec["ratio_sum_norm"].append(float((a + b).norm() / (a.norm() + b.norm())))
        for g in groups:
            per[g].append(cos(flat(gn, lambda n, g=g: group(n) == g), flat(gf, lambda n, g=g: group(n) == g)))
        if j < 5:
            f2, n2 = grad(far[(j + 5) * 50:(j + 6) * 50]), grad(near[(j + 5) * 50:(j + 6) * 50])
            rec["noise_far_far"].append(cos(flat(gf), flat(f2)))
            rec["noise_near_near"].append(cos(flat(gn), flat(n2)))
    return {k: {"mean": X.mean(v), "min": min(v), "max": max(v)} for k, v in rec.items()} | {"by_group_mean": {g: X.mean(v) for g, v in per.items()}}


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    far_raw, near_raw = A.contexts()
    far, near = X.items(far_raw), X.items(near_raw)
    t0, res = time.time(), {"label": "POST HOC descriptive (not pre-fixed; enters no rule)", "behaviour": [], "tg_l1": [], "gate": [], "cosine": []}
    for arm, rd, seeds, kind in (("SF2-H94", X.RES94, X.SEEDS, "SF2"), ("SF2-H88", X.RES88, X.SEEDS, "SF2"), ("TG-H86", X.RES86, [6, 7, 8, 9, 10], "TG")):
        for s in seeds:
            m = P.load(kind, rd, s)
            res["behaviour"].append({"arm": arm, "seed": s, "far": behaviour(m, far)[0], "near": behaviour(m, near)[0]})
            if kind == "TG":
                res["tg_l1"].append({"seed": s, "far": tg_l1_cases(m, far), "near": tg_l1_cases(m, near)})
            print("B", arm, s, round(res["behaviour"][-1]["far"]["triple"], 3), round(res["behaviour"][-1]["near"]["triple"], 3), round(time.time() - t0), flush=True)
    for arm, rd in (("H94", X.RES94), ("H88", X.RES88)):
        for s in X.SEEDS:
            res["gate"].append({"arm": arm, "seed": s, **gate_grads(rd, s, far, near)})
            res["cosine"].append({"arm": arm, "seed": s, **cosine_decomp(rd, s, far, near)})
            g = res["gate"][-1]
            print("G", arm, s, {k: [round(x["mean"], 4) for x in g[k]] for k in ("far", "near", "mixed")}, g["finite_difference"]["sign_agrees"],
                  "cos", round(res["cosine"][-1]["all"]["mean"], 3), round(res["cosine"][-1]["ratio_sum_norm"]["mean"], 3), round(time.time() - t0), flush=True)
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
