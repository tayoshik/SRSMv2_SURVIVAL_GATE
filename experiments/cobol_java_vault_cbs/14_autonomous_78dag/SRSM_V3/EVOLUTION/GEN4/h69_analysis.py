#!/usr/bin/env python3
"""H69 far-failure decomposition (GEN4/H69_ANALYSIS_PLAN.md, frozen in 2019980). EXPLORATORY_POST_HOC_DIAGNOSTIC.
Inference only on the existing L30C x H60 ON checkpoints; no training. The `test` split is not evaluated.
Usage (WSL venv): python h69_analysis.py -> GEN4/RESULTS_H69/H69_RESULTS.json (refuses overwrite)"""
from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
sys.path.insert(0, str(HERE.parent / "BENCH_GATE"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3 as G  # noqa: E402
import gate_core as GC  # noqa: E402
from ld_ladder import make, N_TRAIN, N_DEV, BOOT_SEED  # noqa: E402

CELL = "L30C"
RES6 = HERE / "RESULTS_H6064"
OUT = HERE / "RESULTS_H69" / "H69_RESULTS.json"
GATE = HERE / "MT_SUBJ_V3_GATE_RESULTS.json"
N_DIAG, N_TRAIN_S = 20000, 20000
BINS = {"F1": range(0, 4), "F2": range(4, 8), "F3": range(8, 12), "F4": range(12, 16), "N": range(25, 30)}
JSON_AUX = {"BASE": 0.5475, "IMP": 0.8625}
BS = 200


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]


def prop(mask):
    k, n = int(mask.sum()), int(mask.size)
    return {"k": k, "n": n, "p": k / n if n else None, "ci95": wilson(k, n)}


def spearman(a, b):
    def rank(x):
        _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
        end = np.cumsum(cnt)
        return ((end - cnt + 1 + end) / 2)[inv]
    return float(np.corrcoef(rank(a), rank(b))[0, 1])


def with_query(toks, x):
    return toks[:-2] + [x[0], x[1]]


def load(h64):
    tag = f"H6064_{CELL}_ON_{h64}_s1"
    p = RES6 / f"{tag}.pt"
    sha = json.loads((RES6 / "PT_SHA256.json").read_text())[f"RESULTS_H6064/{tag}.pt"]
    assert GC.file_sha256(p) == sha, "checkpoint hash mismatch"
    ck = torch.load(p, map_location="cpu")
    assert (ck["cell"], ck["h60"], ck["h64"], ck["seed"]) == (CELL, "ON", h64, 1)
    M1.VOCAB = G.VOCAB
    m = M1.Net("TG")
    m.load_state_dict(ck["state"])
    head = torch.nn.Linear(64, G.N_SLOT)
    head.load_state_dict(ck["aux_head"])
    m.eval(); head.eval()
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    return m, head, cap, sha


@torch.no_grad()
def infer(net, toks):
    m, head, cap = net
    Ls, As = [], []
    for i in range(0, len(toks), BS):
        Ls.append(m(torch.tensor([G.ids(t) for t in toks[i:i + BS]])))
        As.append(head(cap["z"]))
    return torch.cat(Ls).numpy(), torch.cat(As).numpy()


def topk_hit(A, slot, k):
    return (np.argsort(-A, 1)[:, :k] == slot[:, None]).any(1)


def slot_block(A, slot):
    return {"chance_1_over_30": 1 / 30, **{f"top{k}": prop(topk_hit(A, slot, k)) for k in (1, 3, 5)}}


def confidence(A, slot):
    P = torch.tensor(A).softmax(1).numpy()
    s = np.sort(P, 1)
    return {"p_correct": P[np.arange(len(slot)), slot],
            "entropy": -(P * np.log(np.clip(P, 1e-12, None))).sum(1), "margin": s[:, -1] - s[:, -2]}


def auc_block(L, y, rng):
    n = len(y)
    a = GC.macro_auc(L, y) if n >= 100 else None
    if a is None:
        return {"n": n, "macro_auc": None, "acc": None, "ci95": None, "note": "NA (n < 100 or class absent)"}
    bs = [GC.macro_auc(L[s], y[s]) for s in (rng.integers(0, n, n) for _ in range(2000))]
    bs = [b for b in bs if b is not None]
    return {"n": n, "macro_auc": a, "acc": float((L.argmax(1) == y).mean()),
            "ci95": [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]}


def classify_ckpt(a, b, s, m):
    d = a["p"] - b["p"]
    if d < 0.03 and s < 0.40:
        return "LOC_ABSENT"
    if d >= 0.15 and s >= 0.60 and a["ci95"][0] > b["ci95"][1] and m < 0.60:
        return "LOC_PRESENT"
    return "LOC_AMBIGUOUS"


def analyse(h64, diag, dev, train_s):
    t0 = time.time()
    m, head, cap, sha = load(h64)
    net = (m, head, cap)
    rng = np.random.default_rng(BOOT_SEED)
    out = {"pt_sha256": sha}

    # integrity: stored dev logits and dev aux accuracy reproduce
    Ld, Ad = infer(net, [e[0] for e in dev])
    st = json.loads((RES6 / f"H6064_{CELL}_ON_{h64}_s1_dev_logits.json").read_text())
    dmax = float(np.abs(Ld - np.array(st["logits"])).max())
    sd = np.array([e[2] for e in dev])
    adev = float((Ad.argmax(1) == sd).mean())
    assert dmax < 1e-3, f"dev logits differ {dmax}"
    assert abs(adev - JSON_AUX[h64]) <= 1 / N_DEV, f"dev aux acc {adev}"
    out["integrity"] = {"dev_logit_max_abs_diff": dmax, "dev_aux_acc": adev}

    toks = [e[0][0] for e in diag]
    y = np.array([e[0][1] for e in diag]); slot = np.array([e[0][2] for e in diag]); far = np.array([e[0][3] for e in diag])
    L, A = infer(net, toks)

    # 1. aux by band
    out["aux_by_band"] = {"overall": slot_block(A, slot), "near": slot_block(A[~far], slot[~far]), "far": slot_block(A[far], slot[far])}
    out["main"] = {"far_auc": GC.macro_auc(L[far], y[far]), "near_auc": GC.macro_auc(L[~far], y[~far]),
                   "far_acc": float((L.argmax(1) == y)[far].mean()), "near_acc": float((L.argmax(1) == y)[~far].mean())}

    # 2. dev consistency
    fd = np.array([e[3] for e in dev])
    out["dev_consistency"] = {"far_top1": prop((Ad.argmax(1) == sd)[fd]), "near_top1": prop((Ad.argmax(1) == sd)[~fd])}

    # 3. conditional main head (far)
    idx = np.flatnonzero(far)
    hit = A[idx].argmax(1) == slot[idx]
    out["conditional_main_far"] = {"aux_correct": auc_block(L[idx][hit], y[idx][hit], rng),
                                   "aux_wrong": auc_block(L[idx][~hit], y[idx][~hit], rng)}

    # 4. confidence vs distance
    conf = confidence(A, slot)
    dist = np.array([G.dist(int(s)) for s in slot])
    bins = {}
    for name, r in BINS.items():
        mk = np.isin(slot, list(r))
        bins[name] = {"slots": [r[0], r[-1]], "distance": [G.dist(r[-1]), G.dist(r[0])], "n": int(mk.sum()),
                      "top1": prop(topk_hit(A[mk], slot[mk], 1)), "top5": prop(topk_hit(A[mk], slot[mk], 5)),
                      "mean_p_correct": float(conf["p_correct"][mk].mean()), "mean_entropy": float(conf["entropy"][mk].mean()),
                      "mean_margin": float(conf["margin"][mk].mean())}
    out["distance_bins"] = bins
    out["spearman_far_distance_vs_p_correct"] = spearman(dist[far], conf["p_correct"][far])

    # baselines: QSHUF
    order = [int(i) for i in idx]
    random.Random("H69-qshuf").shuffle(order)
    donor = {order[i]: order[(i + 1) % len(order)] for i in range(len(order))}
    qs = [with_query(toks[i], G.query(toks[donor[i]])) for i in idx]
    _, Aq = infer(net, qs)
    out["qshuf"] = prop(Aq.argmax(1) == slot[idx])
    out["qshuf_query_present_as_target_share"] = float(np.mean([G.oracle(t) is not None for t in qs]))

    # 5. query switch (far)
    sw, sy, ss, sid = [], [], [], []
    for i in idx:
        cs = diag[i][1]["centre_slots"]
        for s in cs:
            t = with_query(toks[i], G.row_ids(toks[i], s)[2])
            v = G.oracle(t)
            assert v is not None and G.row_ids(t, s)[1] == G.LABELS[v]
            sw.append(t); sy.append(v); ss.append(s); sid.append(i)
    Ls, As = infer(net, sw)
    sy, ss = np.array(sy), np.array(ss)
    pred = Ls.argmax(1)
    p3 = pred.reshape(-1, 3)
    out["query_switch"] = {"aux_hit": prop(As.argmax(1) == ss), "chance": 1 / 3, "main_acc_vs_variant_oracle": float((pred == sy).mean()),
                           "main_pred_changes_across_queries_share": float((p3.max(1) != p3.min(1)).mean())}

    # 6. fit vs generalisation
    ttoks = [e[0] for e in train_s]
    ty = np.array([e[1] for e in train_s]); ts = np.array([e[2] for e in train_s]); tf = np.array([e[3] for e in train_s])
    Lt, At = infer(net, ttoks)
    out["fit_vs_generalisation"] = {"train_s": {"far_auc": GC.macro_auc(Lt[tf], ty[tf]), "near_auc": GC.macro_auc(Lt[~tf], ty[~tf]),
                                                "aux_far_top1": prop((At.argmax(1) == ts)[tf]), "aux_near_top1": prop((At.argmax(1) == ts)[~tf])},
                                    "diag": {"far_auc": out["main"]["far_auc"], "near_auc": out["main"]["near_auc"],
                                             "aux_far_top1": out["aux_by_band"]["far"]["top1"], "aux_near_top1": out["aux_by_band"]["near"]["top1"]}}

    a, b = out["aux_by_band"]["far"]["top1"], out["qshuf"]
    s = out["query_switch"]["aux_hit"]["p"]
    out["classification_inputs"] = {"a": a["p"], "b": b["p"], "delta": a["p"] - b["p"], "s": s, "m": out["main"]["far_auc"]}
    out["class"] = classify_ckpt(a, b, s, out["main"]["far_auc"])
    out["seconds"] = round(time.time() - t0)
    print(h64, "done", out["seconds"], flush=True)
    return out


def main():
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    OUT.parent.mkdir(exist_ok=True)
    gate = json.loads(GATE.read_text())
    assert gate["configs"][CELL]["PASS"] and gate["hashes"]["mt_subj_v3.py"] == GC.file_sha256(HERE / "mt_subj_v3.py"), "generator changed"
    torch.set_num_threads(4)

    rng = random.Random(f"MTv3-H69diag-{CELL}")
    diag = [G.example_v3(rng, CELL, with_meta=True) for _ in range(N_DIAG)]
    dev = make("dev", CELL, N_DEV)
    rng = random.Random(f"MTv3-dev-{CELL}")
    assert [G.example_v3(rng, CELL, with_meta=True)[0] for _ in range(N_DEV)] == dev, "with_meta path differs from make()"
    train_s = make("train", CELL, N_TRAIN)[:N_TRAIN_S]
    assert all(G.oracle(e[0][0]) == e[0][1] for e in diag)

    fdiag = [e[0] for e in diag if e[0][3]]
    bv = float(np.mean([1 / sum(G.row_ids(t, s)[1] in G.LABELS for s in G.FAR) for t, *_ in fdiag]))
    res = {"plan": "GEN4/H69_ANALYSIS_PLAN.md (2019980)", "status": "EXPLORATORY_POST_HOC_DIAGNOSTIC", "cell": CELL,
           "hashes": {"h69_analysis.py": GC.file_sha256(Path(__file__)), "mt_subj_v3.py": GC.file_sha256(HERE / "mt_subj_v3.py")},
           "fingerprints": {"diag": GC.fingerprint([(" ".join(e[0][0]), e[0][1]) for e in diag]), "dev": GC.fingerprint([(" ".join(e[0]), e[1]) for e in dev])},
           "n": {"diag": N_DIAG, "diag_far": len(fdiag), "dev": N_DEV, "train_s": N_TRAIN_S},
           "baselines": {"chance_1_over_30": 1 / 30, "band_only": 1 / 16, "band_plus_verb": bv, "query_switch_chance": 1 / 3}}
    res["checkpoints"] = {h: analyse(h, diag, dev, train_s) for h in ("BASE", "IMP")}
    cls = {h: v["class"] for h, v in res["checkpoints"].items()}
    res["branch"] = ("H69-A" if set(cls.values()) == {"LOC_ABSENT"} else "H69-B" if set(cls.values()) == {"LOC_PRESENT"} else "H69-C")
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("BRANCH", res["branch"], cls, flush=True)


if __name__ == "__main__":
    main()
