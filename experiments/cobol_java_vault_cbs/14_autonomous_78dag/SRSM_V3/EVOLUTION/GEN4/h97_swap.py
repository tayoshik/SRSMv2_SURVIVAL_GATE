#!/usr/bin/env python3
"""H97 exploratory diagnostics (GEN4/H97_REGISTRATION.md). Existing checkpoints; no training, no new arm.
(1) verb-permutation diagnostic: the three centre-row verbs are permuted (all 6 permutations); per (context, query) the prediction
    is classified as consistent-match / consistent-misattribution (to a fixed other centre row) / unstable; 3x3 role confusion;
    mean follow-margin. Sham: the same permutation on three non-centre rows (a matching model is invariant).
    Synthetic rule models check that the classes separate. (2) selection rate of the queried row's two target letters at the
    decision position vs uniform and token-type-matched random baselines. (3) gate / salience gradient split into main and aux loss.
Usage (WSL venv): python h97_swap.py [check] -> GEN4/RESULTS_H97/H97_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import itertools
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

RES = HERE / "RESULTS_H97"
OUT = RES / "H97_ANALYSIS.json"
PERMS = list(itertools.permutations(range(3)))
N_CTX = 300


def role_slots(it):
    t = it["toks"]
    cs = sorted({p // 6 for p in it["oracle"]})
    return {r: next(s for s in cs if t[s * 6 + 3] + t[s * 6 + 4] == it["tri"][r]) for r in X.ROLES}


def variants(it, slots):
    """For each permutation: a copy of the item whose verbs at `slots` are permuted; label of each slot after permutation."""
    out = []
    for p in PERMS:
        t = list(it["toks"])
        old = [it["toks"][s * 6 + 2] for s in slots]
        for i, s in enumerate(slots):
            t[s * 6 + 2] = old[p[i]]
        out.append(dict(it, toks=t))
    return out


def classify(follow):
    """follow: list over perms of the followed role (or None). Returns class and role."""
    if any(f is None for f in follow):
        return "unstable", None
    return ("consistent", follow[0]) if len(set(follow)) == 1 else ("unstable", None)


def centre_swap(predict_fn, its):
    """predict_fn(list_of_items, role) -> list of (pred_label, logits or None)."""
    res = {"match": 0, "misattr": 0, "unstable": 0, "n": 0, "confusion": {r: {q: 0 for q in X.ROLES} for r in X.ROLES}, "follow_margin": []}
    flat, meta = [], []
    for i, it in enumerate(its):
        rs = role_slots(it)
        slots = [rs[r] for r in X.ROLES]
        for v in variants(it, slots):
            flat.append(v)
            meta.append((i, rs))
    for r in X.ROLES:
        out = predict_fn(flat, r)
        for i in range(len(its)):
            follow, fm = [], []
            for j in range(len(PERMS)):
                k = i * len(PERMS) + j
                v, (_, rs) = flat[k], meta[k]
                lab_of = {q: G2.LABELS.index(v["toks"][rs[q] * 6 + 2]) for q in X.ROLES}
                pred, L = out[k]
                fol = next((q for q in X.ROLES if lab_of[q] == pred), None)
                follow.append(fol)
                if fol is not None:
                    res["confusion"][r][fol] += 1
                if L is not None:
                    c = lab_of[r]
                    fm.append(float(L[c] - max(L[o] for o in range(3) if o != c)))
            cls, role = classify(follow)
            res["n"] += 1
            if cls == "unstable":
                res["unstable"] += 1
            elif role == r:
                res["match"] += 1
            else:
                res["misattr"] += 1
            if fm:
                res["follow_margin"].append(sum(fm) / len(fm))
    n = res["n"]
    res |= {"match_rate": res["match"] / n, "misattr_rate": res["misattr"] / n, "unstable_rate": res["unstable"] / n,
            "follow_margin": sum(res["follow_margin"]) / len(res["follow_margin"]) if res["follow_margin"] else None}
    return res


def sham_swap(predict_fn, its):
    flat = []
    for it in its:
        slots = sorted({p // 6 for p in it["sham"]})
        flat += variants(it, slots)
    inv = []
    for r in X.ROLES:
        out = predict_fn(flat, r)
        for i in range(len(its)):
            ps = [out[i * len(PERMS) + j][0] for j in range(len(PERMS))]
            inv.append(float(len(set(ps)) == 1))
    return {"invariant_rate": sum(inv) / len(inv)}


def model_fn(model, **kw):
    def f(items, role):
        L = X.logits_for(model, items, role, **kw)
        return [(int(l.argmax()), l) for l in L]
    return f


def rule_fn(kind):
    def f(items, role):
        out = []
        for it in items:
            q = it["tri"][role]
            t = it["toks"]
            cs = sorted({p // 6 for p in it["oracle"]})
            if kind == "perfect":
                s = next(s for s in cs if t[s * 6 + 3] + t[s * 6 + 4] == q)
            elif kind == "letter2":
                s = next(s for s in cs if t[s * 6 + 4] == q[1])
            else:
                out.append((0, None))
                continue
            out.append((G2.LABELS.index(t[s * 6 + 2]), None))
        return out
    return f


def selection_baseline(model, its):
    ids = torch.tensor([G2.ids(it["toks"]) for it in its])
    hs = D.capture(model, ids)
    far_max = X.LAST - 16
    tgt_pos = [s * 6 + o for s in range(G2.N_SLOT) for o in (3, 4) if s * 6 + o <= far_max]
    M = len(tgt_pos)
    out = []
    for l, (blk, h) in enumerate(zip(model.blocks, hs)):
        with torch.no_grad():
            sel, _ = D.sf2_layer(blk.attn, h)
        obs, typ = [], []
        for b, it in enumerate(its):
            ev = it["ev"][1:]                       # queried row's two target letters
            obs.append(float(all(sel[b, p] for p in ev)))
            m = int(sum(bool(sel[b, p]) for p in tgt_pos))
            typ.append(m * (m - 1) / (M * (M - 1)))
        out.append({"layer": l, "observed_both_targets": X.mean(obs), "uniform_baseline": 16 * 15 / ((far_max + 1) * far_max),
                    "type_matched_baseline": X.mean(typ)})
    return out


def grad_split(res, s, far, near):
    m, _ = D.build("SF2", s, res / f"H68_{X.CELL}_s{s}.pt")
    head = torch.nn.Linear(64, G2.N_SLOT)
    head.load_state_dict(torch.load(res / f"H68_{X.CELL}_s{s}.pt", map_location="cpu", weights_only=False)["aux_head"])
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    tgt = {f"L{l}_{n}": p for l, b in enumerate(m.blocks) for n, p in (("gate", b.attn.far_gate), ("salience", b.attn.salience.weight))}
    rng = random.Random(f"H97-mix-{s}")
    acc = {k: {"main_norm": [], "aux_norm": [], "cos_main_aux": []} for k in tgt}
    for _ in range(20):
        b = [rng.choice(far) if rng.random() < 0.5 else rng.choice(near) for _ in range(16)]
        ids = torch.tensor([G2.ids(it["toks"]) for it in b])
        lm = F.cross_entropy(m(ids), torch.tensor([it["y"] for it in b]))
        la = F.cross_entropy(head(cap["z"]), torch.tensor([it["cs0"] for it in b]))
        gm = torch.autograd.grad(lm, list(tgt.values()), retain_graph=True)
        ga = torch.autograd.grad(la, list(tgt.values()))
        for (k, _), x, y in zip(tgt.items(), gm, ga):
            x, y = x.reshape(-1), y.reshape(-1)
            acc[k]["main_norm"].append(float(x.norm()))
            acc[k]["aux_norm"].append(float(y.norm()))
            acc[k]["cos_main_aux"].append(float((x @ y) / (x.norm() * y.norm()).clamp(min=1e-30)))
    return {k: {a: X.mean(v) for a, v in d.items()} for k, d in acc.items()}


def main():
    torch.set_num_threads(2)
    far_raw, near_raw = A.contexts()
    far, near = X.items(far_raw), X.items(near_raw)
    fs, ns = far[:N_CTX], near[:N_CTX]
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        for k in ("perfect", "letter2", "constant"):
            r = centre_swap(rule_fn(k), fs[:50])
            print("SYNTH", k, round(r["match_rate"], 3), round(r["misattr_rate"], 3), round(r["unstable_rate"], 3), flush=True)
        m = X.load_sf2(X.RES94, 6)
        print("CHECK model", {k: round(v, 3) for k, v in centre_swap(model_fn(m), fs[:20]).items() if k.endswith("rate")}, flush=True)
        return
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0 = time.time()
    res = {"registration": "GEN4/H97_REGISTRATION.md", "n_ctx": N_CTX,
           "synthetic": {k: {a: v for a, v in centre_swap(rule_fn(k), fs).items() if a.endswith("rate")} for k in ("perfect", "letter2", "constant")},
           "swap": [], "selection": [], "grad_split": []}
    print("SYNTH", res["synthetic"], round(time.time() - t0), flush=True)
    for arm, rd in (("H94", X.RES94), ("H88", X.RES88)):
        for s in X.SEEDS:
            m = X.load_sf2(rd, s)
            r = {"arm": arm, "seed": s, "far": centre_swap(model_fn(m), fs), "near": centre_swap(model_fn(m), ns),
                 "far_oracle": centre_swap(model_fn(m, force="oracle"), fs), "far_sham": sham_swap(model_fn(m), fs), "near_sham": sham_swap(model_fn(m), ns)}
            res["swap"].append(r)
            res["selection"].append({"arm": arm, "seed": s, "layers": selection_baseline(P.load("SF2", rd, s), far[:500])})
            res["grad_split"].append({"arm": arm, "seed": s, **grad_split(rd, s, far, near)})
            print("S", arm, s, {k: (round(r[k]["match_rate"], 3), round(r[k]["misattr_rate"], 3), round(r[k]["unstable_rate"], 3)) for k in ("far", "near", "far_oracle")},
                  round(r["far_sham"]["invariant_rate"], 3), round(time.time() - t0), flush=True)
    for s in [6, 7, 8, 9, 10]:
        m = P.load("TG", X.RES86, s)
        res["swap"].append({"arm": "TG", "seed": s, "far": centre_swap(model_fn(m), fs), "near": centre_swap(model_fn(m), ns)})
        print("TG", s, round(time.time() - t0), flush=True)
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
