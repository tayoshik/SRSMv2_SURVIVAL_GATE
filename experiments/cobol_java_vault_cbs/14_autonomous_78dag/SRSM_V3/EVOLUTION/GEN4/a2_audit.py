#!/usr/bin/env python3
"""A2 feasibility audit after S1 = O1 (GEN4/A2_AUDIT_REGISTRATION.md). No training, no parameter update.
Item 1: linear probes for both query letters at the decision position (block-1 input, final z) and at 181.
Item 2: (a) autograd on the per-key salience after hard top-k: signal only on selected keys; (b) reach rate of the queried row in the far top-k at 182.
Item 3: S1 Oq-m gate values, forced-position mass with / without bypass, far C_m with the queried row forced without bypass.
Check C: copy vs match in S1 Oq-m (E0 queried row, E1 alternative centre row only, E2 both), sham descriptive.
Usage (WSL venv): python a2_audit.py [--check] -> GEN4/RESULTS_A2/A2_AUDIT.json (refuses overwrite)"""
from __future__ import annotations

import contextlib
import json
import math
import random
import sys
import time
import types
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h98_metrics as M  # noqa: E402
import h99_prep as H  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h91_forward_diag as D  # noqa: E402
import s1_eval as E  # noqa: E402

RES = HERE / "RESULTS_A2"
OUT = RES / "A2_AUDIT.json"
RES_S1 = HERE / "RESULTS_S1"
NEXT = {"H": "P1", "P1": "P2", "P2": "H"}
N_FIT, N_TEST, N_REACH, N_COPY, N_MASS, BS = 10000, 2000, 1000, 500, 200, 250
PROBE_BAR, REACH_BAR, COPY_BAR, MATCH_ALT, MATCH_Q, BYPASS_HI, BYPASS_LO = 0.90, 0.20, 0.90, 0.50, 0.90, 0.90, 0.10


# ------------------------------------------------------------------ models
def models():
    out = {f"H88_s{s}": H.install(P.load("SF2", X.RES88, s)) for s in X.SEEDS}
    for arm in ("oq", "sham"):
        for s in E.SEEDS:
            out[f"S1_{arm}_s{s}"] = E.load(RES_S1 / f"S1_{arm}_s{s}.pt")
    return out


def init_model(seed):
    return H.install(D.build("SF2", seed)[0])


def far_items(tag, n):
    rng, raw = random.Random(tag), []
    while len(raw) < n:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        if ex[3]:
            raw.append((ex, meta))
    return X.items(raw)


# ------------------------------------------------------------------ item 1
def reps(model, toks):
    cap = {}
    hs = [model.blocks[1].register_forward_pre_hook(lambda m, a: cap.__setitem__("b1", a[0])),
          model.nf.register_forward_hook(lambda m, i, o: cap.__setitem__("z", o))]
    out = {"b1_182": [], "z_182": [], "b1_181": []}
    with torch.no_grad():
        for k in range(0, len(toks), BS):
            model(torch.tensor([G2.ids(t) for t in toks[k:k + BS]]))
            out["b1_182"].append(cap["b1"][:, -1].clone())
            out["z_182"].append(cap["z"][:, -1].clone())
            out["b1_181"].append(cap["b1"][:, -2].clone())
    for h in hs:
        h.remove()
    return {k: torch.cat(v) for k, v in out.items()}


def fit_probe(z, y):
    """H87 recipe: linear probe, LBFGS, small L2."""
    torch.manual_seed(0)
    probe = torch.nn.Linear(z.shape[1], len(G2.LET))
    opt = torch.optim.LBFGS(probe.parameters(), lr=1, max_iter=300, history_size=20, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(probe(z), y) + 1e-4 * probe.weight.pow(2).sum()
        loss.backward()
        return loss
    with torch.enable_grad():
        opt.step(closure)
    return probe


def item1(ms, n_fit, n_test):
    rf, rt = random.Random("MTv3d2l-A2-probe-fit"), random.Random("MTv3d2l-A2-probe-test")
    fit = [G2.example_v3(rf, "D3")[0] for _ in range(n_fit)]
    test = [G2.example_v3(rt, "D3")[0] for _ in range(n_test)]
    ys = {k: (torch.tensor([G2.LET.index(t[-2 + k]) for t in fit]), torch.tensor([G2.LET.index(t[-2 + k]) for t in test])) for k in (0, 1)}
    out = {}
    for name, m in ms.items():
        zf, zt = reps(m, fit), reps(m, test)
        r = {}
        for rep in zf:
            for k in (0, 1):
                p = fit_probe(zf[rep], ys[k][0])
                with torch.no_grad():
                    r[f"{rep}_q{k + 1}"] = float((p(zt[rep]).argmax(1) == ys[k][1]).float().mean())
        out[name] = r
        print("item1", name, {k: round(v, 3) for k, v in r.items()}, flush=True)
    l1 = [v["b1_182_q1"] >= PROBE_BAR for v in out.values()]
    l2 = [v["b1_182_q2"] >= PROBE_BAR for v in out.values()]
    verdict = "PASS" if all(l1) and all(l2) else ("FAIL" if not any(l1) else "PARTIAL")
    return {"models": out, "bar": PROBE_BAR, "chance": 1 / 16, "verdict": verdict}


# ------------------------------------------------------------------ item 2
def fwd_cap(self, h):
    """h99_prep.fwd (frozen SF2 equations, no forcing) that also keeps the per-key salience (grad retained) and the selection."""
    B, T, Dm = h.shape
    lam = self.laminar(h)[0]
    i = torch.arange(T)
    causal = i[None, :] <= i[:, None]
    local = causal & (i[None, :] > i[:, None] - self.window)
    far = causal & ~local
    sal = self.salience(h).squeeze(-1) * lam
    if sal.requires_grad:
        sal.retain_grad()
    cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
    top = cand.topk(self.topk, dim=-1).indices
    sel = torch.zeros(B, T, T, dtype=torch.bool).scatter_(-1, top, True) & far[None]
    self._sal, self._sel = sal, sel
    mask, bias = (local[None] | sel)[:, None], sal[:, None, None, :] * sel[:, None].float()
    qh = self.q_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    kh = self.k_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    vh = self.v_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    scores = qh @ kh.transpose(-2, -1) * self.d_head ** -0.5 + bias
    w = self.cap(self.normalize(scores, mask, sel[:, None]), mask)
    out = self.o_proj((w @ vh).transpose(1, 2).contiguous().view(B, T, Dm))
    return out + self.state(h, lam), None


def install_cap(model):
    for b in model.blocks:
        b.attn.forward = types.MethodType(fwd_cap, b.attn)
    return model


def unit_2a(model, its):
    """Autograd of the main loss on the per-key salience; keys selected at 182 vs keys selected by no query position."""
    install_cap(model)
    ids = torch.tensor([G2.ids(it["toks"]) for it in its])
    y = torch.tensor([it["y"] for it in its])
    with torch.enable_grad():
        model.zero_grad()
        F.cross_entropy(model(ids), y).backward()
    out = []
    for blk in model.blocks:
        g, sel = blk.attn._sal.grad.abs(), blk.attn._sel
        at182, anywhere = sel[:, -1], sel.any(1)
        out.append({"mean_abs_grad_selected_at_182": float(g[at182].mean()),
                    "share_selected_at_182_nonzero": float((g[at182] > 0).float().mean()),
                    "max_abs_grad_never_selected": float(g[~anywhere].max()), "n_never_selected": int((~anywhere).sum())})
    model.zero_grad()
    H.install(model)
    return out


def reach(model, its):
    install_cap(model)
    hit = [[], []]
    with torch.no_grad():
        for k in range(0, len(its), 100):
            ch = its[k:k + 100]
            model(torch.tensor([G2.ids(it["toks"]) for it in ch]))
            for l, blk in enumerate(model.blocks):
                s182 = blk.attn._sel[:, -1]
                hit[l] += [float(s182[b, it["ev"]].any()) for b, it in enumerate(ch)]
    H.install(model)
    return [sum(h) / len(h) for h in hit]


def item2(ms, its):
    nfar = G2.T - 16
    ref = 1 - math.comb(nfar - 3, 16) / math.comb(nfar, 16)
    inits = {f"init_s{s}": init_model(s) for s in E.SEEDS}
    unit = {"init_s10": unit_2a(inits["init_s10"], its[:16]), "H88_s6": unit_2a(ms["H88_s6"], its[:16])}
    unit_ok = all(l["max_abs_grad_never_selected"] == 0.0 and l["mean_abs_grad_selected_at_182"] > 0 for u in unit.values() for l in u)
    rates = {name: reach(m, its) for name, m in list(inits.items()) + list(ms.items())}
    print("item2", unit_ok, {k: [round(x, 3) for x in v] for k, v in rates.items()}, flush=True)
    rate_ok = all(rates[f"init_s{s}"][1] >= REACH_BAR for s in E.SEEDS)
    verdict = "FAIL" if not unit_ok else ("PASS" if rate_ok else "SPARSE")
    return {"unit_2a": unit, "unit_as_expected": unit_ok, "reach_rate_by_layer": rates, "random_reference": ref,
            "bar_init_layer1": REACH_BAR, "verdict": verdict}


# ------------------------------------------------------------------ item 3 and check C
def logit_fn(model, rows_fn, bypass):
    """logit_fn(items, role): forces rows_fn(item, role) (slots); bypass gives the forced positions scale 1."""
    def f(items, role):
        out = []
        with torch.no_grad():
            for k in range(0, len(items), 100):
                ch = items[k:k + 100]
                fm = torch.zeros(len(ch), G2.T, dtype=torch.bool)
                for b, it in enumerate(ch):
                    for s in rows_fn(it, role):
                        fm[b, H.offsets(s)] = True
                H.CFG.update(force=fm, bypass=bypass)
                out += list(model(torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][role])) for it in ch])))
        H.CFG.update(force=None, bypass=False)
        return out
    return f


ROWS = {"E0": lambda it, q: [S.role_slots(it)[q]],
        "E1": lambda it, q: [S.role_slots(it)[NEXT[q]]],
        "E2": lambda it, q: [S.role_slots(it)[q], S.role_slots(it)[NEXT[q]]]}


def follow(rows):
    n = len(rows)
    return {"follow_q": sum(r["cnt"][r["q"]] for r in rows) / (6 * n), "follow_alt": sum(r["cnt"][NEXT[r["q"]]] for r in rows) / (6 * n),
            "C_m": sum(r["cnt"][r["q"]] / 6 - max(r["cnt"][o] / 6 for o in X.ROLES if o != r["q"]) for r in rows) / n}


def item3(ms, its, mass_its):
    out = {}
    for s in E.SEEDS:
        m = ms[f"S1_oq_s{s}"]
        rows = M.per_context(logit_fn(m, ROWS["E0"], False), its)[0]
        out[f"s{s}"] = {"sigmoid_gate": [float(torch.sigmoid(b.attn.far_gate)) for b in m.blocks],
                        "mass_bypass": H.eff_mass(m, mass_its, "oq", True), "mass_no_bypass": H.eff_mass(m, mass_its, "oq", False),
                        "no_bypass": follow(rows), "no_bypass_cm_ctx": E.boot_mean(H.per_context_cm(rows, len(its)), f"A2-3-{s}")}
        print("item3", s, json.dumps(out[f"s{s}"])[:300], flush=True)
    cms = [out[f"s{s}"]["no_bypass"]["C_m"] for s in E.SEEDS]
    out["verdict"] = "BYPASS_NOT_NEEDED" if min(cms) >= BYPASS_HI else ("BYPASS_ESSENTIAL" if max(cms) <= BYPASS_LO else "PARTIAL")
    return out


def check_c(ms, its):
    out = {}
    for arm in ("oq", "sham"):
        for s in E.SEEDS:
            m = ms[f"S1_{arm}_s{s}"]
            out[f"{arm}_s{s}"] = {e: follow(M.per_context(logit_fn(m, fn, True), its)[0]) for e, fn in ROWS.items()}
            print("checkC", arm, s, {e: {k: round(v, 3) for k, v in r.items()} for e, r in out[f"{arm}_s{s}"].items()}, flush=True)
    oq = [out[f"oq_s{s}"] for s in E.SEEDS]
    if all(r["E1"]["follow_alt"] >= COPY_BAR for r in oq):
        v = "COPY"
    elif all(r["E1"]["follow_alt"] <= MATCH_ALT and r["E2"]["follow_q"] >= MATCH_Q for r in oq):
        v = "MATCH"
    else:
        v = "MIXED"
    out["verdict"] = v
    return out


def main():
    torch.set_num_threads(2)
    chk = "--check" in sys.argv
    if not chk and OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    t0 = time.time()
    ms = models()
    far_r = far_items("MTv3d2l-A2-reach", 40 if chk else N_REACH)
    far_c = far_items("MTv3d2l-A2-copy", 20 if chk else N_COPY)
    res = {"registration": "GEN4/A2_AUDIT_REGISTRATION.md", "check": chk}
    steps = (("item2", lambda: item2(ms, far_r)), ("item3", lambda: item3(ms, far_c, far_r[:20 if chk else N_MASS])),
             ("checkC", lambda: check_c(ms, far_c)), ("item1", lambda: item1(ms, 300 if chk else N_FIT, 100 if chk else N_TEST)))
    for name, fn in steps:
        if chk:   # code check on small samples: no values are shown (no peek before the registered run)
            with open("/dev/null", "w") as dn, contextlib.redirect_stdout(dn):
                res[name] = fn()
            print("CHECK_OK", name, round(time.time() - t0), flush=True)
        else:
            res[name] = fn()
    res["seconds"] = round(time.time() - t0)
    if chk:
        return
    print("VERDICTS", res["item1"]["verdict"], res["item2"]["verdict"], res["item3"]["verdict"], res["checkC"]["verdict"], res["seconds"], flush=True)
    RES.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
