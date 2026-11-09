#!/usr/bin/env python3
"""H95 exploratory descriptors (GEN4/H95_ADDENDUM_1.md section 4). Same forward conditions as h95_diag (no new intervention);
outside rule D. Usage (WSL venv): python h95_explore.py -> GEN4/RESULTS_H95/H95_EXPLORE.json (refuses overwrite)"""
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
import h90_near_pair as P  # noqa: E402
import h94_analysis as A  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

OUT = X.RES / "H95_EXPLORE.json"


def preds(model, its, **kw):
    return {r: X.logits_for(model, its, r, **kw).argmax(-1).tolist() for r in X.ROLES}


def behaviour(model, its):
    pr = preds(model, its)
    n = len(its)
    ok = {r: [int(pr[r][i] == it["lab"][r]) for i, it in enumerate(its)] for r in X.ROLES}
    return {"role_acc": {r: X.mean(ok[r]) for r in X.ROLES},
            "same_answer_L1": X.mean([float(pr["H"][i] == pr["P2"][i]) for i in range(n)]),
            "same_answer_L2": X.mean([float(pr["H"][i] == pr["P1"][i]) for i in range(n)]),
            "pred_dist": {r: [pr[r].count(c) / n for c in range(3)] for r in X.ROLES},
            "pairs_L1": sum(ok["H"][i] * ok["P2"][i] for i in range(n)), "pairs_L2": sum(ok["H"][i] * ok["P1"][i] for i in range(n)), "n": n}


def last_sel(model, its, force):
    """Per layer, at the decision position: selected far set without forcing (actual run) and the forced run's weights."""
    def run(fk):
        hs = []
        hooks = [b.attn.register_forward_pre_hook(lambda mod, a: hs.append(a[0])) for b in model.blocks]
        X.logits_for(model, its, "orig", force=fk)
        for h in hooks:
            h.remove()
        L = len(model.blocks)
        return [torch.cat(hs[l::L]) for l in range(L)]
    h_act, h_f = run(None), run(force)
    fm = torch.zeros(len(its), G2.T, dtype=torch.bool)
    for b, it in enumerate(its):
        fm[b, it[force]] = True
    out = []
    for l, blk in enumerate(model.blocks):
        at = blk.attn
        res = []
        for h, f in ((h_act[l], None), (h_f[l], fm)):
            B, T, _ = h.shape
            with torch.no_grad():
                lam = at.laminar(h)[0]
                sal = at.salience(h).squeeze(-1) * lam
                i = torch.arange(T)
                far = (i[None, :] <= i[:, None]) & ~(i[None, :] > i[:, None] - at.window)
                cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
                if f is not None:
                    cand = cand + (f[:, None, :] & far[None]).float() * 1e9
                top = cand.topk(at.topk, dim=-1).indices
                sel = torch.zeros(B, T, T, dtype=torch.bool).scatter_(-1, top, True) & far[None]
                local = (i[None, :] <= i[:, None]) & (i[None, :] > i[:, None] - at.window)
                mask, bias = (local[None] | sel)[:, None], sal[:, None, None, :] * sel[:, None].float()
                qh = at.q_proj(h).view(B, T, at.n_heads, at.d_head).transpose(1, 2)
                kh = at.k_proj(h).view(B, T, at.n_heads, at.d_head).transpose(1, 2)
                w = at.cap(at.normalize(qh @ kh.transpose(-2, -1) * at.d_head ** -0.5 + bias, mask, sel[:, None]), mask)
            res.append((sel[:, X.LAST], w[:, :, X.LAST].abs()))
        (s_act, _), (s_f, w_f) = res
        already = (s_act & fm).sum(-1).float()
        mass = (w_f * fm[:, None].float()).sum(-1) / w_f.sum(-1).clamp(min=1e-12)
        out.append({"layer": l, "forced_already_selected": float(already.mean()), "effective_new": float((fm.sum(-1) - already).mean()),
                    "mass_on_inserted": float(mass.mean())})
    return out


def ratio_boot(num, den, tag):
    n, rng = len(num), random.Random(f"H95x-{tag}")
    vals = []
    for _ in range(2000):
        idx = [rng.randrange(n) for _ in range(n)]
        d = sum(den[i] for i in idx)
        vals.append(sum(num[i] for i in idx) / d if d else float("nan"))
    vals = sorted(v for v in vals if v == v)
    return {"share": sum(num) / sum(den), "lo": vals[int(0.025 * len(vals))], "hi": vals[int(0.975 * len(vals)) - 1]}


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    far_raw, near_raw = A.contexts()
    far, near = X.items(far_raw), X.items(near_raw)
    t0, res = time.time(), {"behaviour": [], "insertion": [], "near_recovery": [], "gate": []}
    for arm, rd, seeds, kind in (("SF2-H94", X.RES94, X.SEEDS, "SF2"), ("SF2-H88", X.RES88, X.SEEDS, "SF2"), ("TG-H86", X.RES86, [6, 7, 8, 9, 10], "TG")):
        for s in seeds:
            m = P.load(kind, rd, s)
            res["behaviour"].append({"arm": arm, "seed": s, "far": behaviour(m, far), "near": behaviour(m, near)})
            print("B", arm, s, round(time.time() - t0), flush=True)
    for arm, rd in (("H94", X.RES94), ("H88", X.RES88)):
        for s in X.SEEDS:
            m = X.load_sf2(rd, s)
            act, sham = X.score(m, far), X.score(m, far, force="sham")
            res["insertion"].append({"arm": arm, "seed": s, "oracle": [last_sel(m, far[k:k + 100], "oracle") for k in range(0, 500, 100)],
                                     "sham": [last_sel(m, far[k:k + 100], "sham") for k in range(0, 500, 100)],
                                     "none_minus_sham_pair": A.paired(act["pair"], sham["pair"], f"x-ns{arm}{s}")})
            print("I", arm, s, round(time.time() - t0), flush=True)
    for s in X.SEEDS:
        m94, m88 = X.load_sf2(X.RES94, s), X.load_sf2(X.RES88, s)
        act, a_, b_ = X.score(m94, near), X.score(m94, near, gate=-30.0), X.score(m94, near, mode="B")
        ref = X.score(m88, near)
        num = [a - c for a, c in zip(a_["rb"], act["rb"])]
        den = [r - c for r, c in zip(ref["rb"], act["rb"])]
        res["near_recovery"].append({"seed": s, "A_minus_B": A.paired(a_["rb"], b_["rb"], f"x-ab{s}"), "recovery_share": ratio_boot(num, den, f"rs{s}"),
                                     "A_vs_H88": A.paired(a_["rb"], ref["rb"], f"x-a88{s}"), "abs": {"actual": X.mean(act["rb"]), "A": X.mean(a_["rb"]),
                                     "B": X.mean(b_["rb"]), "H88": X.mean(ref["rb"])}})
        print("N", s, round(time.time() - t0), flush=True)
    for s in X.SEEDS:
        cur = json.loads((X.RES94 / f"H68_{X.CELL}_s{s}.json").read_text())["curve"]
        g12 = next(c["far_gate"] for c in cur if c["step"] == 12000)
        g88 = [float(v) for k, v in torch.load(X.RES88 / f"H68_{X.CELL}_s{s}.pt", map_location="cpu", weights_only=False)["state"].items() if k.endswith("far_gate")]
        res["gate"].append({"seed": s, "h94_init": [0.0, 0.0], "h94_12k": g12, "h94_24k": cur[-1]["far_gate"], "h94_slope_per_1k_12k_24k": X.gate_slope(s),
                            "h88_init": [-4.0, -4.0], "h88_24k": g88})
    res |= {"addendum": "GEN4/H95_ADDENDUM_1.md", "seconds": round(time.time() - t0)}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
