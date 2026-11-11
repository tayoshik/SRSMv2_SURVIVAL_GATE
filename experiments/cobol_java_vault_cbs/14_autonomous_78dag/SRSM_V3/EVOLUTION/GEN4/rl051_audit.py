#!/usr/bin/env python3
"""RL-051 audit (owner 2026-11-12, step 1). Forward only; changes no verdict.
(1) Reload reproducibility: reload each confirmation .pt and recompute the card and addendum-A statistics with the frozen
    functions; compare with the stored JSONs exactly.
(2) Independence: confirmation items vs development evaluation items vs the training sets of seeds 30-33, on full inputs,
    on contexts without the query, and on every evaluated variant (6 verb permutations x 3 queries).
(3) Seed sharing: what runs with the same seed number share (data, order, initial weights).
(4) Dump of per-context outputs for the step-2 reading: per (context, query) counts, mean probabilities, the 6 predictions
    and correct-label margins, row distances by role. Written as RESULTS_RL051/dump_<run>.json.gz.
Usage (WSL venv): python rl051_audit.py -> RESULTS_RL051/RL051_AUDIT.json (refuses overwrite)"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h98_metrics as M  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_eval as LE  # noqa: E402
import l1_train as LT  # noqa: E402
import l1_confirm_eval as CE  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402
import s1_train as T1  # noqa: E402

RES, OUT = HERE / "RESULTS_L1C", HERE / "RESULTS_RL051"
RUNS = [("shiftqkv", s) for s in CE.CAND] + [("tg", s) for s in CE.CONTROL]


def raw(name):
    rng = random.Random(name)
    far, near = [], []
    while len(far) < CE.N_FAR or len(near) < CE.N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, CE.N_FAR) if ex[3] else (near, CE.N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    return far, near


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def reload_check(far, near):
    card = json.loads((RES / "L1_CONFIRM_EVAL.json").read_text())
    addA = json.loads((RES / "L1_CONFIRM_EVAL_A.json").read_text())
    out = {}
    for arm, s in RUNS:
        k = f"{arm}_s{s}"
        p = RES / f"L1_{arm}_s{s}.pt"
        m = LE.load(p, arm, s)
        fn = LH.model_fn(m)
        rc = {"far": LH.evaluate(fn, far, f"cf-far-{arm}{s}"), "near": LH.evaluate(fn, near, f"cf-near-{arm}{s}")}
        rc["checks"] = CE.checks(rc)
        ra = {"far": CA.one(fn, far, f"far-{arm}{s}"), "near": CA.one(fn, near, f"near-{arm}{s}")}
        ra["checks"] = CA.far_checks(ra["far"])
        ra["NEAR_COLLAPSE"] = ra["near"]["min_q_C_m"]["lo"] < CA.NEAR_COLLAPSE
        rc, ra = json.loads(json.dumps(rc)), json.loads(json.dumps(ra))
        out[k] = {"pt_sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16],
                  "card_identical": same(rc, card["runs"][k]), "addA_identical": same(ra, addA["runs"][k])}
        dump(fn, far, near, k)
        print("RELOAD", k, out[k], flush=True)
    return out


def dump(fn, far, near, k):
    rec = []
    for band, its in (("far", far), ("near", near)):
        rows, lg, flat, meta = M.per_context(fn, its)
        for i, it in enumerate(its):
            rs = S.role_slots(it)
            e = {"band": band, "i": i, "orig_role": next(r for r in X.ROLES if rs[r] == it["cs0"]),
                 "dist": {r: G2.dist(rs[r]) for r in X.ROLES}, "q": {}}
            for q in X.ROLES:
                row = next(r for r in rows[i * 3:(i + 1) * 3] if r["q"] == q)
                preds, margins = [], []
                for j in range(6):
                    kk = i * 6 + j
                    v, ms = flat[kk], meta[kk]
                    lab = {r: G2.LABELS.index(v["toks"][ms[r] * 6 + 2]) for r in X.ROLES}
                    L = lg[q][kk]
                    pr = int(L.argmax())
                    preds.append(next(r for r in X.ROLES if lab[r] == pr))
                    other = max(float(L[c]) for c in range(3) if c != lab[q])
                    margins.append(round(float(L[lab[q]]) - other, 5))
                e["q"][q] = {"cnt": row["cnt"], "prob": {r: round(x, 5) for r, x in row["prob"].items()},
                             "pred_role": preds, "margin": margins}
            rec.append(e)
    with gzip.open(OUT / f"dump_{k}.json.gz", "wt") as f:
        json.dump(rec, f)


def independence(cf_far, cf_near):
    conf = cf_far + cf_near
    dev_far, dev_near = [], []
    rng = random.Random("MTv3d2l-L1-dev-eval")
    while len(dev_far) < CE.N_FAR or len(dev_near) < CE.N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (dev_far, CE.N_FAR) if ex[3] else (dev_near, CE.N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    full = lambda xs: {tuple(e[0][0]) for e in xs}  # noqa: E731
    ctx = lambda xs: {tuple(e[0][0][:-2]) for e in xs}  # noqa: E731
    cits = X.items(cf_far) + X.items(cf_near)
    var = set()
    for it in cits:
        rs = S.role_slots(it)
        for v in S.variants(it, [rs[r] for r in X.ROLES]):
            for q in X.ROLES:
                var.add(tuple(v["toks"][:-2] + list(it["tri"][q])))
    res = {"n_conf": len(conf), "conf_unique_full": len(full(conf)), "conf_unique_ctx": len(ctx(conf)), "n_variants": len(var),
           "dev_vs_conf": {"full": len(full(conf) & full(dev_far + dev_near)), "ctx": len(ctx(conf) & ctx(dev_far + dev_near))}}
    for s in CE.CAND:
        tr = T1.make_train(s)
        tf, tc = full(tr), ctx(tr)
        res[f"train_s{s}"] = {"n": len(tr), "full": len(full(conf) & tf), "ctx": len(ctx(conf) & tc), "variants": len(var & tf)}
        print("INDEP", s, res[f"train_s{s}"], flush=True)
    return res


def seed_sharing():
    res = {}
    for s in sorted(set(CE.CAND) | set(CE.CONTROL)):
        mt, ht = LT.build("tg", s)
        ms, hs = LT.build("shiftqkv", s)
        st, ss = mt.state_dict(), ms.state_dict()
        common = [k for k in st if k in ss]
        res[f"s{s}"] = {"backbone_init_identical": all(torch.equal(st[k], ss[k]) for k in common) and len(common) == len(st),
                        "head_init_identical": all(torch.equal(a, b) for a, b in zip(ht.state_dict().values(), hs.state_dict().values())),
                        "shift_params": [k for k in ss if k not in st],
                        "shift_all_zero": all(float(ss[k].abs().max()) == 0.0 for k in ss if k not in st),
                        "dropout_modules_p>0": sum(1 for x in ms.modules() if isinstance(x, torch.nn.Dropout) and x.p > 0)}
    res["data_and_order"] = ("same seed number -> same training list T1.make_train(seed) (RNG 'MTv3d2l-train-D3-d<seed>') and same "
                             "order RNG 'MTv3d-order-D3-<seed>' for every arm (l1_train.py, code reading)")
    return res


def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    p = OUT / "RL051_AUDIT.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    t0 = time.time()
    rf, rn = raw("MTv3d2l-L1-confirm-eval")
    far, near = CE.items()
    assert [it["toks"] for it in X.items(rf)] == [it["toks"] for it in far]
    res = {"seed_sharing": seed_sharing()}
    print("SEEDS", res["seed_sharing"], flush=True)
    res["independence"] = independence(rf, rn)
    res["reload"] = reload_check(far, near)
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
