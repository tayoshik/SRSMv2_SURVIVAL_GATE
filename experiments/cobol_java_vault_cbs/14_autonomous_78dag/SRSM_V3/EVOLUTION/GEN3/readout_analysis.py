#!/usr/bin/env python3
"""A3 READOUT checkpoint-only analysis (READOUT_ANALYSIS_PLAN.md, frozen before any output). Also H54 split.
Usage (WSL venv): python readout_analysis.py   -> A3_READOUT_ANALYSIS.json (refuses to overwrite)"""
import json
import math
import random
from pathlib import Path

import numpy as np
import torch

import mt_subj as M

HERE = Path(__file__).resolve().parent
RES = HERE / "RESULTS"
T, LW, NR = M.T, M.LW, M.N_EV
SEEDS = [1, 2, 3, 4, 5, 6]
MODES = ["INTACT", "OFF", "UNIFORM", "MASK_ID", "MASK_VERB", "MASK_ROW", "MASK_DROW", "MASK_DVERB", "MASK_QUERY"]


def far_auc(L, y):
    """FAR-EVIDENCE AUC (STABILITY_AUDIT_PLAN.md): 3-class macro OvR, s_c = logit_c - logsumexp(others), ties 1/2."""
    out = []
    for c in range(3):
        o = np.delete(L, c, 1)
        m = o.max(1, keepdims=True)
        s = L[:, c] - (m + np.log(np.exp(o - m).sum(1, keepdims=True)))[:, 0]
        pos = y == c
        n1, n0 = pos.sum(), (~pos).sum()
        if n1 == 0 or n0 == 0:
            return None
        order = np.argsort(s, kind="mergesort")
        ss = s[order]
        ranks = np.empty(len(s))
        i = 0
        while i < len(ss):
            j = i
            while j + 1 < len(ss) and ss[j + 1] == ss[i]:
                j += 1
            ranks[i:j + 1] = (i + j) / 2 + 1
            i = j + 1
        r = np.empty(len(s)); r[order] = ranks
        out.append((r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
    return float(np.mean(out))


def test_items():
    rt = random.Random("GEN3-MT-test-False")
    items = [M.example(rt, False) for _ in range(2000)]
    meta = []
    for i, (text, y, rel, far) in enumerate(items):
        x = text[-2:]
        tg = [text[6 * r + 3:6 * r + 5] for r in range(NR)]
        nm = [r != rel and (tg[r][0] == x[0]) != (tg[r][1] == x[1]) for r in range(NR)]
        hard = all(nm[r] for r in range(NR) if r != rel)
        drow = random.Random(f"A3-drow-{i}").choice([r for r in range(NR) if r != rel])
        meta.append({"rel": rel, "far": far, "y": y, "nm": nm, "hard": hard, "drow": drow})
    return items, meta


def masks(meta_b, mode):
    m = torch.zeros(len(meta_b), T, dtype=torch.bool)
    for b, e in enumerate(meta_b):
        r, d = 6 * e["rel"], 6 * e["drow"]
        if mode == "MASK_ID":
            m[b, r + 3:r + 5] = True
        elif mode == "MASK_VERB":
            m[b, r + 2] = True
        elif mode == "MASK_ROW":
            m[b, r:r + 6] = True
        elif mode == "MASK_DROW":
            m[b, d:d + 6] = True
        elif mode == "MASK_DVERB":
            m[b, d + 2] = True
        elif mode == "MASK_QUERY":
            m[b, T - 3:] = True
    return m


@torch.no_grad()
def run_seed(seed, items, meta):
    model = M.Net("READOUT")
    model.load_state_dict(torch.load(RES / f"MT_SUBJ_READOUT_s{seed}.pt")["state"])
    model.eval()
    logits = {k: [] for k in MODES}
    A, maxdiff = [], 0.0
    for i in range(0, len(items), 100):
        ids = M.batchify(items[i:i + 100])[0]
        ref = model(ids)
        x = model.emb(ids) + model.pos(torch.arange(T))[None]
        for b in model.blocks:
            x = b(x)
        x = model.nf(x)
        z = x[:, -1]
        s = (model.rq(z)[:, None] * model.rk(x)).sum(-1) / math.sqrt(x.shape[-1])
        v = model.rv(x)
        for mode in MODES:
            if mode == "OFF":
                zz = z
            else:
                if mode == "UNIFORM":
                    a = torch.full_like(s, 1.0 / T)
                else:
                    a = s.masked_fill(masks(meta[i:i + 100], mode), float("-inf")).softmax(-1)
                zz = z + (a[..., None] * v).sum(1)
                if mode == "INTACT":
                    A.append(a)
            out = model.head(zz)
            if mode == "INTACT":
                maxdiff = max(maxdiff, float((out - ref).abs().max()))
            logits[mode].append(out)
    A = torch.cat(A).numpy()
    return {k: torch.cat(v).numpy() for k, v in logits.items()}, A, maxdiff


def mass_stats(A, meta, sel):
    acc = {k: [] for k in ["rel_row", "rel_actor", "rel_verb", "rel_target_id", "rel_sep", "query", "q_mark",
                           "q_x0", "q_self", "distractor_row_mean", "distractor_row_max"]}
    nmr, clr = [], []
    for i, e in enumerate(meta):
        if not sel(e):
            continue
        a, r = A[i], 6 * e["rel"]
        acc["rel_row"].append(a[r:r + 6].sum()); acc["rel_actor"].append(a[r:r + 2].sum())
        acc["rel_verb"].append(a[r + 2]); acc["rel_target_id"].append(a[r + 3:r + 5].sum()); acc["rel_sep"].append(a[r + 5])
        acc["query"].append(a[T - 3:].sum()); acc["q_mark"].append(a[T - 3]); acc["q_x0"].append(a[T - 2]); acc["q_self"].append(a[T - 1])
        rows = [a[6 * k:6 * k + 6].sum() for k in range(NR) if k != e["rel"]]
        acc["distractor_row_mean"].append(np.mean(rows)); acc["distractor_row_max"].append(np.max(rows))
        for k in range(NR):
            if k != e["rel"]:
                (nmr if e["nm"][k] else clr).append(a[6 * k:6 * k + 6].sum())
    out = {k: float(np.mean(v)) for k, v in acc.items()}
    out["nearmiss_row_mean"] = float(np.mean(nmr)) if nmr else None
    out["clean_row_mean"] = float(np.mean(clr)) if clr else None
    out["uniform_row"], out["uniform_pos"] = 6 / T, 1 / T
    return out


def h54(meta):
    rows = []
    hard = np.array([e["hard"] for e in meta]); far = np.array([e["far"] for e in meta])
    for f in sorted(RES.glob("MT_SUBJ_*_test_logits.json")):
        d = json.loads(f.read_text())
        if any(d["far"][i] != meta[i]["far"] or d["y"][i] != meta[i]["y"] for i in range(len(meta))):
            continue      # query-first files use another TEST set; H54 is defined on the query-last TEST
        ok = np.array(d["logits"]).argmax(1) == np.array(d["y"])
        rows.append({"file": f.name, "near_acc_nearmiss": float(ok[~far & hard].mean()),
                     "near_acc_clean": float(ok[~far & ~hard].mean()), "n_nearmiss": int((~far & hard).sum()),
                     "n_clean": int((~far & ~hard).sum())})
    gap = float(np.mean([r["near_acc_clean"] - r["near_acc_nearmiss"] for r in rows]))
    return {"rows": rows, "mean_gap_clean_minus_nearmiss": gap,
            "H54_verdict": "FALSIFIED" if gap <= 0.05 else "NOT_FALSIFIED"}


def main():
    out = HERE / "A3_READOUT_ANALYSIS.json"
    if out.exists():
        raise SystemExit("STOP: exists (run once)")
    items, meta = test_items()
    y = np.array([e["y"] for e in meta]); far = np.array([e["far"] for e in meta])
    per, gate = {}, {}
    for s in SEEDS:
        L, A, md = run_seed(s, items, meta)
        gate[s] = md
        if md >= 1e-4:
            out.write_text(json.dumps({"sanity_gate": "FAIL", "maxdiff": gate}, indent=1))
            raise SystemExit(f"IMPLEMENTATION_BUG: INTACT differs from model() by {md}")
        modes = {}
        for k, Lk in L.items():
            ok = Lk.argmax(1) == y
            modes[k] = {"far_auc": far_auc(Lk[far], y[far]), "far_acc": float(ok[far].mean()),
                        "near_acc": float(ok[~far].mean()), "acc": float(ok.mean())}
        for k in MODES:
            modes[k]["d_far_auc"] = modes[k]["far_auc"] - modes["INTACT"]["far_auc"]
        per[s] = {"modes": modes, "mass_far": mass_stats(A, meta, lambda e: e["far"]),
                  "mass_near": mass_stats(A, meta, lambda e: not e["far"]), "mass_all": mass_stats(A, meta, lambda e: True)}
        print(s, {k: round(v["far_auc"], 4) for k, v in modes.items()}, flush=True)

    def d(mode):
        return np.array([per[s]["modes"][mode]["d_far_auc"] for s in SEEDS])

    def effect(mode):
        return bool(d(mode).mean() <= -0.02 and (d(mode) < 0).sum() >= 5)
    agg = {m: {"mean_d_far_auc": float(d(m).mean()), "n_seeds_negative": int((d(m) < 0).sum()), "EFFECT": effect(m)}
           for m in MODES if m != "INTACT"}
    rules = {
        "Q1_readout_used_for_far": effect("OFF"),
        "Q2_query_conditioning_needed": effect("UNIFORM"),
        "Q2_note_pooled_only": bool(effect("OFF") and not effect("UNIFORM")),
        "Q3_relevant_row_retrieval": bool(effect("MASK_ROW") and d("MASK_ROW").mean() < d("MASK_DROW").mean() - 0.02),
        "Q4_verb_position_read": bool(effect("MASK_VERB") and d("MASK_VERB").mean() < d("MASK_DVERB").mean() - 0.02),
        "Q5_target_id_positions_read": bool(effect("MASK_ID") and d("MASK_ID").mean() < d("MASK_DROW").mean() - 0.02),
        "Q6_query_self_read": effect("MASK_QUERY"),
    }
    mass_keys = per[1]["mass_far"].keys()
    mass_mean = {g: {k: (float(np.mean([per[s][g][k] for s in SEEDS])) if per[1][g][k] is not None else None)
                     for k in mass_keys} for g in ("mass_far", "mass_near", "mass_all")}
    res = {"plan": "READOUT_ANALYSIS_PLAN.md", "sanity_gate": {"PASS": True, "maxdiff": gate},
           "aggregate_modes": agg, "reading_rules": rules, "mass_mean_over_seeds": mass_mean,
           "per_seed": per, "H54": h54(meta)}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"aggregate_modes": agg, "reading_rules": rules, "H54": res["H54"]["H54_verdict"],
                      "H54_gap": res["H54"]["mean_gap_clean_minus_nearmiss"]}, indent=1))


if __name__ == "__main__":
    main()
