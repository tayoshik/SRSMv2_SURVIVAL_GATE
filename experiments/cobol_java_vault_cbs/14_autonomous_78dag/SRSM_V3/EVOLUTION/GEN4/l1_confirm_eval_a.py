#!/usr/bin/env python3
"""L1 confirmation, addendum A evaluation (GEN4/L1_CONFIRM_ADDENDUM_A.md). Registered before the confirmation evaluation was opened.
Same items as l1_confirm_eval.py (RNG name MTv3d2l-L1-confirm-eval, 1,000 far / 500 near), same 48k models, natural condition.
Per shiftqkv seed FAR_PASS iff, all by context-bootstrap 95 % LB (2,000 resamples, context = unit):
  far min_q C_m LB >= 0.80, far triple_perm_all6 LB >= 0.80, far disc_H_P1 LB >= 0.90 and far disc_H_P2 LB >= 0.90.
Near is not gating: reported, with NEAR_COLLAPSE if near min_q C_m LB < 0.50.
Overall: A_MET (>= 3 / 4) "L1 確認基準達成", A_SPLIT (2 / 4) and A_NOT_MET (0-1 / 4) both "未達".
TG: same statistics reported; TG_AUDIT if any TG seed meets all far conditions (audit, not invalidation).
Usage (WSL venv): python l1_confirm_eval_a.py OUTDIR -> OUTDIR/L1_CONFIRM_EVAL_A.json (refuses overwrite)"""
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
import h98_metrics as M  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_eval as LE  # noqa: E402
import l1_confirm_eval as CE  # noqa: E402

CAND, CONTROL = CE.CAND, CE.CONTROL
MINQ, TRIPLE, DISC, NEAR_COLLAPSE = 0.80, 0.80, 0.90, 0.50
N_BOOT = 2000
ROLES = LH.ROLES


def ctx_stats(rows, n):
    """Per context: triple indicator and the disc ratios contributed by that context (pooled over its queries, as LH.disc)."""
    tri = [1] * n
    seen = [False] * n
    d = {("H", "P1"): [[] for _ in range(n)], ("H", "P2"): [[] for _ in range(n)]}
    for r in rows:
        i = r["ctx"]
        seen[i] = True
        if r["cnt"][r["q"]] != 6:
            tri[i] = 0
        for a, b in d:
            if r["q"] in (a, b):
                o = b if r["q"] == a else a
                den = r["cnt"][r["q"]] + r["cnt"][o]
                if den:
                    d[(a, b)][i].append(r["cnt"][r["q"]] / den)
    assert all(seen)
    return tri, d


def pooled(lists, idx):
    v = [x for i in idx for x in lists[i]]
    return sum(v) / len(v) if v else None


def boot(tri, d, tag):
    n, rng = len(tri), random.Random(f"L1A-boot-{tag}")
    full = list(range(n))
    bt, b1, b2 = [], [], []
    for _ in range(N_BOOT):
        idx = [rng.randrange(n) for _ in range(n)]
        bt.append(sum(tri[i] for i in idx) / n)
        b1.append(pooled(d[("H", "P1")], idx) or 0.0)
        b2.append(pooled(d[("H", "P2")], idx) or 0.0)

    def ci(point, bs):
        bs = sorted(bs)
        return {"point": point, "lo": bs[int(0.025 * N_BOOT)], "hi": bs[int(0.975 * N_BOOT) - 1]}
    return {"triple_perm_all6": ci(sum(tri) / n, bt), "disc_H_P1": ci(pooled(d[("H", "P1")], full), b1),
            "disc_H_P2": ci(pooled(d[("H", "P2")], full), b2)}


def errors(rows):
    """Where the 6 permutation counts of the wrong answers go: to which competitor role (descriptive)."""
    e = {q: {o: 0 for o in ROLES if o != q} for q in ROLES}
    for r in rows:
        for o in ROLES:
            if o != r["q"]:
                e[r["q"]][o] += r["cnt"][o]
    return e


def one(fn, its, tag):
    rows = M.per_context(fn, its)[0]
    n = len(its)
    cm = LH.per_ctx_cm(rows, n)
    tri, d = ctx_stats(rows, n)
    out = {"min_q_C_m": LH.boot_min_q(cm, f"A-{tag}"), "C_m_by_query": {q: sum(c[q] for c in cm) / n for q in ROLES},
           "errors_to_role": errors(rows)}
    out.update(boot(tri, d, tag))
    return out


def far_checks(f):
    c = {"minq_LB": f["min_q_C_m"]["lo"] >= MINQ, "triple_LB": f["triple_perm_all6"]["lo"] >= TRIPLE,
         "disc_LB": f["disc_H_P1"]["lo"] >= DISC and f["disc_H_P2"]["lo"] >= DISC}
    c["FAR_PASS"] = all(c.values())
    return c


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    res_path = out / "L1_CONFIRM_EVAL_A.json"
    if res_path.exists():
        raise SystemExit("STOP: exists")
    runs = [("shiftqkv", s) for s in CAND] + [("tg", s) for s in CONTROL]
    for arm, s in runs:
        assert (out / f"L1_{arm}_s{s}.pt").exists(), f"missing run {arm} s{s}"
    far, near = CE.items()
    t0, res = time.time(), {"card": "GEN4/L1_CONFIRM_ADDENDUM_A.md", "n_far": len(far), "n_near": len(near), "runs": {}}
    for arm, s in runs:
        m = LE.load(out / f"L1_{arm}_s{s}.pt", arm, s)
        fn = LH.model_fn(m)
        r = {"far": one(fn, far, f"far-{arm}{s}"), "near": one(fn, near, f"near-{arm}{s}")}
        r["checks"] = far_checks(r["far"])
        r["NEAR_COLLAPSE"] = r["near"]["min_q_C_m"]["lo"] < NEAR_COLLAPSE
        res["runs"][f"{arm}_s{s}"] = r
        print("RUN", arm, s, r["checks"], "near_collapse", r["NEAR_COLLAPSE"], round(time.time() - t0), flush=True)
    k = sum(res["runs"][f"shiftqkv_s{s}"]["checks"]["FAR_PASS"] for s in CAND)
    res["k_far_pass"] = k
    res["outcome"] = "A_MET" if k >= 3 else ("A_SPLIT" if k == 2 else "A_NOT_MET")
    res["TG_AUDIT"] = any(res["runs"][f"tg_s{s}"]["checks"]["FAR_PASS"] for s in CONTROL)
    res["seconds"] = round(time.time() - t0)
    res_path.write_text(json.dumps(res, indent=1) + "\n")
    print("OUTCOME_A", res["outcome"], k, res["TG_AUDIT"], flush=True)


if __name__ == "__main__":
    main()
