#!/usr/bin/env python3
"""H100 inference-time Oq-m / sham3-m (gate bypass) on existing checkpoints (GEN4/H100_REGISTRATION.md). Forward only.
Usage (WSL venv): python h100_oqm_infer.py -> GEN4/RESULTS_H100/H100_ANALYSIS.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h95_diag as X  # noqa: E402
import h98_metrics as M  # noqa: E402
import h99_prep as H  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h94_analysis as A  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H100"
OUT = RES / "H100_ANALYSIS.json"
N = 300


def forced_rows(it, role, arm):
    """As h99_prep.forced_rows, but the sham hash excludes verb tokens, so the sham row is stable under verb permutation."""
    if arm == "oq":
        return H.forced_rows(it, role, "oq")
    t = it["toks"]
    cs = sorted({p // 6 for p in it["oracle"]})
    cand = [s for s in H.BAND if s not in cs]
    key = " ".join(x for j, x in enumerate(t[:-2]) if j % 6 != 2) + role
    return cand[int(H.hashlib.sha256(key.encode()).hexdigest(), 16) % len(cand)]


def forced_fn(model, arm):
    """logit_fn(items, role): forces the arm's row for that role with gate bypass; arm None = no forcing."""
    def f(items, role):
        out = []
        with torch.no_grad():
            for k in range(0, len(items), 100):
                ch = items[k:k + 100]
                fm = None
                if arm is not None:
                    fm = torch.zeros(len(ch), G2.T, dtype=torch.bool)
                    for b, it in enumerate(ch):
                        fm[b, H.offsets(forced_rows(it, role, arm))] = True
                H.CFG.update(force=fm, bypass=arm is not None)
                ids = torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][role])) for it in ch])
                out += list(model(ids))
        H.CFG.update(force=None, bypass=False)
        return out
    return f


def triple(rows, n):
    return [float(all(x["cnt"][x["q"]] == 6 for x in rows if x["ctx"] == i)) for i in range(n)]


def unit_checks(model, its):
    """Under forcing: count of selected far keys at the decision position, forced positions counted once, pushed-out keys."""
    model_attn = model.blocks[1].attn
    fm = torch.zeros(len(its), G2.T, dtype=torch.bool)
    for b, it in enumerate(its):
        fm[b, H.offsets(forced_rows(it, "H", "oq"))] = True
    caps = []
    hk = model_attn.register_forward_pre_hook(lambda mod, a: caps.append(a[0]))
    H.CFG.update(force=None, bypass=False)
    with torch.no_grad():
        model(torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"]["H"])) for it in its]))
    H.CFG.update(force=fm, bypass=True)
    with torch.no_grad():
        model(torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"]["H"])) for it in its]))
    H.CFG.update(force=None, bypass=False)
    hk.remove()
    out = []
    for h, f in ((caps[0], None), (caps[1], fm)):
        B, T, _ = h.shape
        with torch.no_grad():
            sal = model_attn.salience(h).squeeze(-1) * model_attn.laminar(h)[0]
            i = torch.arange(T)
            far = (i[None, :] <= i[:, None]) & ~(i[None, :] > i[:, None] - model_attn.window)
            cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
            if f is not None:
                cand = cand + (f[:, None, :] & far[None]).float() * 1e9
            top = cand.topk(model_attn.topk, dim=-1).indices[:, -1]
        out.append(top)
    a, b = out
    sel_n = [len(set(x.tolist())) for x in b]
    forced_in = [int(fm[j, b[j]].sum()) for j in range(len(its))]
    pushed = [len(set(a[j].tolist()) - set(b[j].tolist())) for j in range(len(its))]
    return {"selected_count_min_max": [min(sel_n), max(sel_n)], "forced_selected_min_max": [min(forced_in), max(forced_in)],
            "pushed_out_mean": sum(pushed) / len(pushed)}


def coverage(its):
    """Coverage of the paired C_m bootstrap on synthetic noisy matcher vs verb-ignoring model (truth from all contexts)."""
    big_a, _, _, _ = M.per_context(M.synth("match", 0.3, 11), its)
    big_b, _, _, _ = M.per_context(M.synth("ignore_verbs", 0.3, 12), its)
    ca, cb = H.per_context_cm(big_a, len(its)), H.per_context_cm(big_b, len(its))
    truth = sum(x - y for x, y in zip(ca, cb)) / len(ca)
    rng = random.Random("H100-cov")
    hits = 0
    for r in range(40):
        idx = [rng.randrange(len(its)) for _ in range(100)]
        b = H.paired_boot([ca[i] for i in idx], [cb[i] for i in idx], f"cov{r}", 1000)
        hits += b["lo"] <= truth <= b["hi"]
    return {"truth": truth, "reps": 40, "n_ctx": 100, "coverage": hits / 40}


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0 = time.time()
    far_raw, _ = A.contexts()
    far = X.items(far_raw)
    fs = far[:N]
    res = {"registration": "GEN4/H100_REGISTRATION.md", "n_ctx": N, "models": []}
    for arm, rd in (("H88", X.RES88), ("H94", X.RES94)):
        for s in X.SEEDS:
            m = H.install(P.load("SF2", rd, s))
            rows = {k: M.per_context(forced_fn(m, a), fs)[0] for k, a in (("actual", None), ("oq_m", "oq"), ("sham_m", "sham"))}
            cm = {k: H.per_context_cm(v, N) for k, v in rows.items()}
            tri = {k: triple(v, N) for k, v in rows.items()}
            r = {"arm": arm, "seed": s, "measures": {k: M.measures(v) for k, v in rows.items()},
                 "triple": {k: sum(v) / N for k, v in tri.items()},
                 "oq_minus_sham": H.paired_boot(cm["oq_m"], cm["sham_m"], f"h100os{arm}{s}"),
                 "oq_minus_actual": H.paired_boot(cm["oq_m"], cm["actual"], f"h100oa{arm}{s}")}
            r["recovered"] = r["oq_minus_sham"]["diff"] > 0.10 and r["oq_minus_sham"]["lo"] > 0
            if s == 6:
                r["unit"] = unit_checks(m, fs[:100])
            res["models"].append(r)
            print(arm, s, {k: round(v["C"], 3) for k, v in r["measures"].items()}, {k: round(v, 3) for k, v in r["oq_minus_sham"].items()},
                  r["recovered"], r.get("unit"), round(time.time() - t0), flush=True)
    for arm in ("H88", "H94"):
        k = sum(r["recovered"] for r in res["models"] if r["arm"] == arm)
        res[f"k_recovered_{arm}"] = k
    res["reconsider_stage1"] = any(res[f"k_recovered_{a}"] >= 3 for a in ("H88", "H94"))
    res["coverage"] = coverage(far[:300])
    res["aux_audit"] = {"loss": "ld_h68.py:65-67 main CE + 1.0 * CE(head(z), e[2]); z = nf output at the decision position (forward hook)",
                        "teacher": "e[2] = render cs[0] = slot of the queried centre row (30-way)",
                        "where": "on the final representation, not on attention or salience; no inf / mask issue (plain CE over 30 slots)",
                        "min_loss": "0 is achievable in principle (slot is a deterministic function of the input)",
                        "batch": "one query per example (the generator's queried role), batch 16"}
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["k_recovered_H88"], res["k_recovered_H94"], res["reconsider_stage1"], res["coverage"], res["seconds"], flush=True)


if __name__ == "__main__":
    main()
