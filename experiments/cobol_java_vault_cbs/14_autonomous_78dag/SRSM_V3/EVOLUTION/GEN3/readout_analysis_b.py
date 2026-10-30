#!/usr/bin/env python3
"""A3b addendum probes (READOUT_ANALYSIS_PLAN.md, Addendum A3b; frozen before running). -> A3B_READOUT_ANALYSIS.json"""
import json
import math
from pathlib import Path

import numpy as np
import torch

import mt_subj as M
from readout_analysis import far_auc, test_items, RES, SEEDS, T, NR

HERE = Path(__file__).resolve().parent


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


@torch.no_grad()
def seed_probe(seed, items, meta, y, far):
    model = M.Net("READOUT")
    model.load_state_dict(torch.load(RES / f"MT_SUBJ_READOUT_s{seed}.pt")["state"])
    model.eval()
    L = {"INTACT": [], "QSHUF": [], "QCONST": []}
    A = []
    for i in range(0, len(items), 100):
        ids = M.batchify(items[i:i + 100])[0]
        x = model.emb(ids) + model.pos(torch.arange(T))[None]
        for b in model.blocks:
            x = b(x)
        x = model.nf(x)
        z = x[:, -1]
        k, v = model.rk(x), model.rv(x)
        for mode, q in (("INTACT", model.rq(z)), ("QSHUF", model.rq(z.roll(1, 0))),
                        ("QCONST", model.rq(z.mean(0, keepdim=True)).expand_as(z))):
            a = ((q[:, None] * k).sum(-1) / math.sqrt(x.shape[-1])).softmax(-1)
            if mode == "INTACT":
                A.append(a)
            L[mode].append(model.head(z + (a[..., None] * v).sum(1)))
    L = {m: torch.cat(v).numpy() for m, v in L.items()}
    A = torch.cat(A).numpy()
    res = {m: {"far_auc": far_auc(L[m][far], y[far])} for m in L}
    for m in L:
        res[m]["d_far_auc"] = res[m]["far_auc"] - res["INTACT"]["far_auc"]
    scv, rpv = [], []
    for i, (text, *_rest) in enumerate(items):
        if not meta[i]["far"]:
            continue
        for r in range(NR):
            if r != meta[i]["rel"]:
                (scv if text[6 * r + 2] in "sck" else rpv).append(A[i, 6 * r + 2])
    res["verbset_mass_sck"] = float(np.mean(scv))
    res["verbset_mass_rpnw"] = float(np.mean(rpv))
    res["verbset_ratio"] = res["verbset_mass_sck"] / res["verbset_mass_rpnw"]
    Lf = L["INTACT"][far]
    s = np.stack([Lf[:, c] - np.log(np.exp(np.delete(Lf, c, 1)).sum(1)) for c in range(3)], 1)
    return res, s


def main():
    out = HERE / "A3B_READOUT_ANALYSIS.json"
    if out.exists():
        raise SystemExit("STOP: exists (run once)")
    items, meta = test_items()
    y = np.array([e["y"] for e in meta]); far = np.array([e["far"] for e in meta])
    cnt = np.array([[sum(t[6 * r + 2] == c for r in range(NR)) for c in "sck"] for t, *_ in items], float)
    cnt_ex = np.array([[sum(t[6 * r + 2] == c for r in range(NR) if r != e["rel"]) for c in "sck"]
                       for (t, *_), e in zip(items, meta)], float)
    rng = np.random.default_rng(20263701)

    def rule_acc(C):
        return float(((C + rng.random(C.shape) * 1e-3).argmax(1) == y)[far].mean())     # uniform tie-breaking
    gen = {"COUNT_far_auc": far_auc(cnt[far], y[far]), "COUNT_far_acc": rule_acc(cnt),
           "COUNT_EXCL_far_auc": far_auc(cnt_ex[far], y[far]), "COUNT_EXCL_far_acc": rule_acc(cnt_ex),
           "COUNT_all_items_auc": far_auc(cnt, y)}
    per = {}
    for s in SEEDS:
        r, sc = seed_probe(s, items, meta, y, far)
        r["spearman_score_vs_count_far"] = spearman(sc.ravel(), cnt[far].ravel())
        per[s] = r
        print(s, json.dumps(r), flush=True)

    def d(m):
        return np.array([per[s][m]["d_far_auc"] for s in SEEDS])

    def eff(m):
        return bool(d(m).mean() <= -0.02 and (d(m) < 0).sum() >= 5)
    vr = float(np.mean([per[s]["verbset_ratio"] for s in SEEDS]))
    qd = eff("QSHUF") and eff("QCONST")
    avail = gen["COUNT_far_auc"] >= 0.55
    reading = {"QSHUF": {"mean_d": float(d("QSHUF").mean()), "neg": int((d("QSHUF") < 0).sum()), "EFFECT": eff("QSHUF")},
               "QCONST": {"mean_d": float(d("QCONST").mean()), "neg": int((d("QCONST") < 0).sum()), "EFFECT": eff("QCONST")},
               "QUERY_DEPENDENT": qd, "COUNT_SHORTCUT_AVAILABLE": avail, "verbset_ratio_mean": vr,
               "COUNT_SHORTCUT_USED_supported": bool(avail and not qd and vr >= 2)}
    out.write_text(json.dumps({"addendum": "A3b", "generator": gen, "reading": reading, "per_seed": per}, indent=1) + "\n")
    print(json.dumps({"generator": gen, "reading": reading}, indent=1))


if __name__ == "__main__":
    main()
