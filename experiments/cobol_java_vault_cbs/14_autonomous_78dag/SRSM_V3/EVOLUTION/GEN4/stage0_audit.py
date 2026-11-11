#!/usr/bin/env python3
"""Stage-0 audit after the SF2 line closing (owner-forwarded SF2_next_series_direction_discussion.md, autonomous items 1-3).
(a) Shortcut table: values of the candidate primary metrics under shortcut policies (no model; real D3 far items):
    perfect matcher, letter-1 only, letter-2 only (random or fixed tie-break), query-ignoring (fixed role), fixed label.
(b) Oq-m near collapse re-tabulation (forward only, existing S1 checkpoints, s1_eval near items, natural condition):
    same-answer rate across the 3 queries, per-query accuracy, predicted-label distribution, near C_m.
Usage (WSL venv): python stage0_audit.py -> GEN4/RESULTS_STAGE0/STAGE0_AUDIT.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h98_metrics as M  # noqa: E402
import h99_prep as H  # noqa: E402
import s1_eval as E  # noqa: E402

RES = HERE / "RESULTS_STAGE0"
OUT = RES / "STAGE0_AUDIT.json"
N_SHORT = 1000


def policy_fn(kind, seed=0):
    """logit_fn(items, role) for a shortcut policy; ties among candidate rows broken at random or by slot order."""
    rng = random.Random(f"stage0-{kind}-{seed}")

    def f(items, role):
        out = []
        for it in items:
            rs = S.role_slots(it)
            lab = {r: G2.LABELS.index(it["toks"][rs[r] * 6 + 2]) for r in X.ROLES}
            q = it["tri"][role]
            if kind == "match":
                cand = [role]
            elif kind.startswith("l1") or kind.startswith("l2"):
                k = 0 if kind.startswith("l1") else 1
                cand = [r for r in X.ROLES if it["tri"][r][k] == q[k]]
            elif kind == "fixed_role_H":
                cand = ["H"]
            else:                                   # fixed_label: always label 0
                out.append(torch.tensor([1.0, 0.0, 0.0]))
                continue
            cand = sorted(cand, key=lambda r: rs[r])
            pick = rng.choice(cand) if kind.endswith("rand") else cand[0]
            out.append(torch.nn.functional.one_hot(torch.tensor(lab[pick]), 3).float())
        return out
    return f


def summary(rows, n_ctx, single):
    cm_q = {q: sum(r["cnt"][q] / 6 - max(r["cnt"][o] / 6 for o in X.ROLES if o != q) for r in rows if r["q"] == q) / n_ctx for q in X.ROLES}
    tri_perm = sum(all(r["cnt"][r["q"]] == 6 for r in rows if r["ctx"] == i) for i in range(n_ctx)) / n_ctx
    return {"C_m_mean": sum(cm_q.values()) / 3, "C_m_by_query": cm_q, "min_q_C_m": min(cm_q.values()),
            "triple_perm_all6": tri_perm, **single}


def single_eval(fn, its):
    """One forward per query on the original verbs: triple, L1 pair (H & P2), L2 pair (H & P1), role-balanced accuracy."""
    pred = {r: [int(x.argmax()) for x in fn(its, r)] for r in X.ROLES}
    ok = {r: [int(pred[r][i] == its[i]["lab"][r]) for i in range(len(its))] for r in X.ROLES}
    n = len(its)
    return {"triple_single": sum(ok["H"][i] * ok["P1"][i] * ok["P2"][i] for i in range(n)) / n,
            "L1_pair": sum(ok["H"][i] * ok["P2"][i] for i in range(n)) / n, "L2_pair": sum(ok["H"][i] * ok["P1"][i] for i in range(n)) / n,
            "rb_acc": sum(ok[r][i] for r in X.ROLES for i in range(n)) / (3 * n),
            "same_answer_3q": sum(pred["H"][i] == pred["P1"][i] == pred["P2"][i] for i in range(n)) / n}


def shortcuts(its):
    out = {}
    for kind in ("match", "l1_rand", "l1_fixed", "l2_rand", "l2_fixed", "fixed_role_H", "fixed_label"):
        rows = M.per_context(policy_fn(kind), its)[0]
        out[kind] = summary(rows, len(its), single_eval(policy_fn(kind, 1), its))
        print(kind, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[kind].items() if k != "C_m_by_query"}, flush=True)
    return out


def near_collapse(near):
    out = {}
    for arm in ("oq", "sham"):
        for s in E.SEEDS:
            m = E.load(HERE / "RESULTS_S1" / f"S1_{arm}_s{s}.pt")
            fn = lambda items, role, m=m: list(X.logits_for(m, items, role))   # natural: no forcing, no bypass
            single = single_eval(fn, near)
            pred_all = Counter(int(x.argmax()) for r in X.ROLES for x in fn(near, r))
            rows = M.per_context(fn, near)[0]
            out[f"{arm}_s{s}"] = {**summary(rows, len(near), single), "acc_by_role": {r: sum(int(x.argmax()) == it["lab"][r] for x, it in zip(fn(near, r), near)) / len(near) for r in X.ROLES},
                                  "pred_label_share": {G2.LABELS[k]: v / (3 * len(near)) for k, v in sorted(pred_all.items())}}
            print("near", arm, s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[f"{arm}_s{s}"].items() if not isinstance(v, dict)}, flush=True)
    return out


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    t0 = time.time()
    rng, raw = random.Random("MTv3d2l-STAGE0-shortcut"), []
    while len(raw) < N_SHORT:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        if ex[3]:
            raw.append((ex, meta))
    res = {"source": "SF2_next_series_direction_discussion.md (autonomous items 1-3)", "shortcuts": shortcuts(X.items(raw))}
    _, near = E.items()
    res["near_collapse"] = near_collapse(near)
    res["seconds"] = round(time.time() - t0)
    RES.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
