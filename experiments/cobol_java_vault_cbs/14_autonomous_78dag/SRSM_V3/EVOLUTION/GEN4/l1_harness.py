#!/usr/bin/env python3
"""Natural-condition counterfactual harness for the L1 series (GEN4/STAGE0_AUDIT.md section 3, L1_CARD_DRAFT.md section 4).
The same 30 rows are evaluated under the H, P1 and P2 queries, with the 3 centre verbs in all 6 permutations (h98_metrics.per_context).
Measures: C_m per query and min_q C_m (context bootstrap, min taken inside each resample), triple over all 6 permutations,
single-evaluation triple, L1 / L2 pairs, and one-letter competition discrimination:
  disc_H_P1 (H = ab vs P1 = ad share letter 1, so separating them needs letter 2) and
  disc_H_P2 (H = ab vs P2 = cb share letter 2, so separating them needs letter 1);
  disc(a, b) = mean over q in {a, b} of follow_q / (follow_q + follow_other), over (context, query) with a non-zero denominator.
A letter-2-only reader gives disc_H_P1 = 1 and disc_H_P2 = 0.5; a two-letter matcher gives 1 and 1."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h95_diag as X  # noqa: E402
import h98_metrics as M  # noqa: E402

ROLES = X.ROLES


def model_fn(model):
    """logit_fn(items, role) for a model in the natural condition (no forcing)."""
    def f(items, role):
        return list(X.logits_for(model, items, role))
    return f


def disc(rows, a, b):
    v = []
    for r in rows:
        if r["q"] not in (a, b):
            continue
        o = b if r["q"] == a else a
        d = r["cnt"][r["q"]] + r["cnt"][o]
        if d:
            v.append(r["cnt"][r["q"]] / d)
    return sum(v) / len(v) if v else None


def per_ctx_cm(rows, n):
    out = [{} for _ in range(n)]
    for r in rows:
        out[r["ctx"]][r["q"]] = r["cnt"][r["q"]] / 6 - max(r["cnt"][o] / 6 for o in ROLES if o != r["q"])
    return out


def boot_min_q(cm, tag, n_boot=2000):
    """min over queries of the mean C_m; context bootstrap with the min taken inside each resample."""
    n, rng = len(cm), random.Random(f"L1-minq-{tag}")
    point = min(sum(c[q] for c in cm) / n for q in ROLES)
    bs = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        bs.append(min(sum(cm[i][q] for i in idx) / n for q in ROLES))
    bs.sort()
    return {"point": point, "lo": bs[int(0.025 * n_boot)], "hi": bs[int(0.975 * n_boot) - 1]}


def evaluate(fn, its, tag):
    rows = M.per_context(fn, its)[0]
    n = len(its)
    cm = per_ctx_cm(rows, n)
    pred = {r: [int(x.argmax()) for x in fn(its, r)] for r in ROLES}
    ok = {r: [int(pred[r][i] == its[i]["lab"][r]) for i in range(n)] for r in ROLES}
    return {"min_q_C_m": boot_min_q(cm, tag), "C_m_by_query": {q: sum(c[q] for c in cm) / n for q in ROLES},
            "triple_perm_all6": sum(all(r["cnt"][r["q"]] == 6 for r in rows if r["ctx"] == i) for i in range(n)) / n,
            "triple_single": sum(ok["H"][i] * ok["P1"][i] * ok["P2"][i] for i in range(n)) / n,
            "L1_pair": sum(ok["H"][i] * ok["P2"][i] for i in range(n)) / n, "L2_pair": sum(ok["H"][i] * ok["P1"][i] for i in range(n)) / n,
            "acc_by_role": {r: sum(ok[r]) / n for r in ROLES},
            "disc_H_P1": disc(rows, "H", "P1"), "disc_H_P2": disc(rows, "H", "P2"),
            "same_answer_3q": sum(pred["H"][i] == pred["P1"][i] == pred["P2"][i] for i in range(n)) / n}
