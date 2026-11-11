#!/usr/bin/env python3
"""Stage-0 forward work (owner-approved budget 2.0 h normal / 2.5 h absolute; GEN4/STAGE0_AUDIT.md, L1_CARD_DRAFT.md).
(1) PC-SHIFT1 unit tests: identity to TG at W_prev = 0, causality, shift input exactly x_{t-1} (zero at t = 0), W_prev gets gradient.
(2) Profiling: seconds per training update for TG and PC-SHIFT1 -> 24k estimate.
(3) Harness check on shortcut policies (no model), then TG H85 (24k) s6-9 natural far baseline.
(4) E2 query switch on S1 Oq-m s10 / s11: the same two centre rows forced (bypass) while the query switches, per pair type.
(5) Row-side probes (descriptive): from a D3-band row's D position, decode its C letter, D letter and verb; TG H85 s6-9, SF2 H88 s6-9.
Usage (WSL venv): python stage0_fwd.py -> GEN4/RESULTS_STAGE0/STAGE0_FWD.json (refuses overwrite)"""
from __future__ import annotations

import copy
import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h98_metrics as M  # noqa: E402
import h99_prep as H  # noqa: E402
import h90_near_pair as P  # noqa: E402
import s1_eval as E  # noqa: E402
import s1_train as T1  # noqa: E402
import stage0_audit as A0  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_model as LM  # noqa: E402
from ld_h6064 import LAMBDA, OPT  # noqa: E402

RES = HERE / "RESULTS_STAGE0"
OUT = RES / "STAGE0_FWD.json"
RES85 = HERE / "RESULTS_H85"
N_BASE, N_E2, N_PROBE_FIT, N_PROBE_TEST = 500, 300, 4000, 1000


def build(seed, shift):
    M1.VOCAB = G2.VOCAB
    torch.manual_seed(seed)
    m = M1.Net("TG")
    head = torch.nn.Linear(64, G2.N_SLOT)
    if shift:
        LM.install_shift(m)
    return m, head


def unit_tests():
    rng = random.Random("L1-unit")
    toks = [G2.example_v3(rng, "D3")[0] for _ in range(8)]
    ids = torch.tensor([G2.ids(t) for t in toks])
    tg, _ = build(20, False)
    sh, _ = build(20, True)
    with torch.no_grad():
        identity = float((tg(ids) - sh(ids)).abs().max())
    for b in sh.blocks:
        torch.nn.init.normal_(b.attn.shift.weight, std=0.1)
    cap = {}
    sh.nf.register_forward_hook(lambda m, i, o: cap.__setitem__("x", o))
    att0 = sh.blocks[0].attn
    hs = [att0.register_forward_pre_hook(lambda m, a: cap.__setitem__("in", a[0])),
          att0.shift.register_forward_pre_hook(lambda m, a: cap.__setitem__("prev", a[0]))]
    with torch.no_grad():
        sh(ids)
        x0, xin, prev = cap["x"].clone(), cap["in"], cap["prev"]
        j = 100
        ids2 = ids.clone()
        ids2[:, j] = (ids2[:, j] + 1) % len(G2.VOCAB)
        sh(ids2)
        x1 = cap["x"]
    for h in hs:
        h.remove()
    causal_before = float((x0[:, :j] - x1[:, :j]).abs().max())
    changed_at_j = float((x0[:, j] - x1[:, j]).abs().max())
    shift_is_t_minus_1 = bool(torch.equal(prev[:, 1:], xin[:, :-1])) and float(prev[:, 0].abs().max()) == 0.0
    sh2, head2 = build(20, True)
    zc = {}
    sh2.nf.register_forward_hook(lambda m, i, o: zc.__setitem__("z", o[:, -1]))
    ex = [G2.example_v3(rng, "D3") for _ in range(16)]
    loss = F.cross_entropy(sh2(torch.tensor([G2.ids(e[0]) for e in ex])), torch.tensor([e[1] for e in ex])) \
        + LAMBDA * F.cross_entropy(head2(zc["z"]), torch.tensor([e[2] for e in ex]))
    loss.backward()
    grad_wprev = [float(b.attn.shift.weight.grad.abs().max()) for b in sh2.blocks]
    tg_b, head_b = build(20, False)
    sh_b, head_s = build(20, True)
    same_init = all(torch.equal(a, b) for a, b in zip(list(tg_b.parameters()) + list(head_b.parameters()),
                                                     [p for n, p in sh_b.named_parameters() if ".shift." not in n] + list(head_s.parameters())))
    out = {"identity_maxdiff_W0": identity, "causal_maxdiff_before_j": causal_before, "changed_at_j": changed_at_j,
           "shift_input_is_x_t_minus_1_and_zero_at_0": shift_is_t_minus_1, "grad_W_prev_max_at_init": grad_wprev,
           "init_equal_to_TG_except_shift": same_init}
    out["pass"] = identity == 0.0 and causal_before == 0.0 and changed_at_j > 0 and shift_is_t_minus_1 and min(grad_wprev) > 0 and same_init
    return out


def profile(n_steps=30):
    train = T1.make_train(20, 2000)
    o = OPT["BASE"]
    out = {}
    for name, shift in (("TG", False), ("PC_SHIFT1", True)):
        m, head = build(20, shift)
        cap = {}
        m.nf.register_forward_hook(lambda mod, i, out_: cap.__setitem__("z", out_[:, -1]))
        params = list(m.parameters()) + list(head.parameters())
        opt = torch.optim.AdamW(params, lr=o["lr"], weight_decay=0.0, betas=o["betas"])
        order = random.Random("L1-profile")
        t0 = time.time()
        for _ in range(n_steps):
            exs = order.sample(train, o["bs"])
            loss = F.cross_entropy(m(torch.tensor([G2.ids(e[0][0]) for e in exs])), torch.tensor([e[0][1] for e in exs])) \
                + LAMBDA * F.cross_entropy(head(cap["z"]), torch.tensor([e[0][2] for e in exs]))
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
        sps = (time.time() - t0) / n_steps
        out[name] = {"s_per_update": sps, "est_h_24k": sps * 24000 / 3600}
    return out


def harness_check(its):
    out = {}
    for kind in ("match", "l1_rand", "l2_rand", "l2_fixed", "fixed_role_H"):
        r = LH.evaluate(A0.policy_fn(kind), its, f"chk-{kind}")
        out[kind] = {"min_q": r["min_q_C_m"]["point"], "disc_H_P1": r["disc_H_P1"], "disc_H_P2": r["disc_H_P2"], "triple_perm": r["triple_perm_all6"]}
    return out


def tg_baseline(its):
    out = {}
    for s in X.SEEDS:
        m = P.load("TG", RES85, s)
        out[f"TG_H85_s{s}"] = LH.evaluate(LH.model_fn(m), its, f"tg{s}")
        print("tg", s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[f"TG_H85_s{s}"].items() if not isinstance(v, dict)}, flush=True)
    return out


def e2_switch(its):
    out = {}
    pairs = (("H", "P1"), ("H", "P2"), ("P1", "P2"))
    for s in E.SEEDS:
        m = E.load(HERE / "RESULTS_S1" / f"S1_oq_s{s}.pt")
        r = {}
        for a, b in pairs:
            fn = A2_force(m, a, b)
            rows = M.per_context(fn, its)[0]
            fq = {q: sum(x["cnt"][q] for x in rows if x["q"] == q) / (6 * len(its)) for q in (a, b)}
            r[f"{a}+{b}"] = {"follow_queried_when_q_is_" + q: fq[q] for q in (a, b)}
            r[f"{a}+{b}"]["switch_effect"] = (fq[a] + fq[b]) / 2 - 0.5
        out[f"oq_s{s}"] = r
        print("e2", s, json.dumps(r), flush=True)
    return out


def A2_force(model, a, b):
    """Forces the rows of roles a and b (bypass) whatever the query; logits for the queried role."""
    def f(items, role):
        res = []
        with torch.no_grad():
            for k in range(0, len(items), 100):
                ch = items[k:k + 100]
                fm = torch.zeros(len(ch), G2.T, dtype=torch.bool)
                for j, it in enumerate(ch):
                    rs = S.role_slots(it)
                    for r in (a, b):
                        fm[j, H.offsets(rs[r])] = True
                H.CFG.update(force=fm, bypass=True)
                res += list(model(torch.tensor([G2.ids(it["toks"][:-2] + list(it["tri"][role])) for it in ch])))
        H.CFG.update(force=None, bypass=False)
        return res
    return f


def row_probes():
    rf, rt = random.Random("MTv3d2l-L1-rowprobe-fit"), random.Random("MTv3d2l-L1-rowprobe-test")

    def data(rng, n):
        toks, pos = [], []
        while len(toks) < n:
            t = G2.example_v3(rng, "D3")[0]
            s = rng.choice(G2.BANDS["D3"])
            if t[s * 6] == "-":
                continue
            toks.append(t)
            pos.append(s * 6 + 4)
        return toks, pos
    fit, test = data(rf, N_PROBE_FIT), data(rt, N_PROBE_TEST)
    tgt = {"C": lambda t, p: G2.LET.index(t[p - 1]), "D": lambda t, p: G2.LET.index(t[p]), "verb": lambda t, p: G2.VERBS.index(t[p - 2])}
    out = {}
    for name, loader in [(f"TG_H85_s{s}", (lambda s=s: P.load("TG", RES85, s))) for s in X.SEEDS] + \
                        [(f"SF2_H88_s{s}", (lambda s=s: H.install(P.load("SF2", X.RES88, s)))) for s in X.SEEDS]:
        m = loader()
        reps = {}
        for split, (toks, pos) in (("fit", fit), ("test", test)):
            cap = {}
            hs = [m.blocks[1].register_forward_pre_hook(lambda mod, a: cap.__setitem__("b1", a[0])),
                  m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o))]
            b1, zz = [], []
            with torch.no_grad():
                for k in range(0, len(toks), 250):
                    m(torch.tensor([G2.ids(t) for t in toks[k:k + 250]]))
                    idx = torch.tensor(pos[k:k + 250])
                    ar = torch.arange(len(idx))
                    b1.append(cap["b1"][ar, idx].clone())
                    zz.append(cap["z"][ar, idx].clone())
            for h in hs:
                h.remove()
            reps[split] = {"block1_input": torch.cat(b1), "final": torch.cat(zz)}
        r = {}
        for rep in ("block1_input", "final"):
            for tn, fn in tgt.items():
                yf = torch.tensor([fn(t, p) for t, p in zip(*fit)])
                yt = torch.tensor([fn(t, p) for t, p in zip(*test)])
                probe = probe_fit(reps["fit"][rep], yf, 16 if tn != "verb" else len(G2.VERBS))
                with torch.no_grad():
                    r[f"{rep}_{tn}"] = float((probe(reps["test"][rep]).argmax(1) == yt).float().mean())
        out[name] = r
        print("probe", name, {k: round(v, 3) for k, v in r.items()}, flush=True)
    return out


def probe_fit(z, y, n_cls):
    torch.manual_seed(0)
    probe = torch.nn.Linear(z.shape[1], n_cls)
    opt = torch.optim.LBFGS(probe.parameters(), lr=1, max_iter=300, history_size=20, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(probe(z), y) + 1e-4 * probe.weight.pow(2).sum()
        loss.backward()
        return loss
    with torch.enable_grad():
        opt.step(closure)
    return probe


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    t0 = time.time()
    res = {"source": "owner-approved stage 0 (2.0 h normal)", "unit": unit_tests()}
    print("unit", json.dumps(res["unit"]), round(time.time() - t0), flush=True)
    res["profile"] = profile()
    print("profile", json.dumps(res["profile"]), round(time.time() - t0), flush=True)
    rng, raw = random.Random("MTv3d2l-L1-stage0-far"), []
    while len(raw) < N_BASE:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        if ex[3]:
            raw.append((ex, meta))
    its = X.items(raw)
    res["harness_check"] = harness_check(its)
    print("harness", json.dumps(res["harness_check"]), round(time.time() - t0), flush=True)
    res["tg_baseline_24k"] = tg_baseline(its)
    res["e2_switch"] = e2_switch(its[:N_E2])
    res["row_probes"] = row_probes()
    res["seconds"] = round(time.time() - t0)
    RES.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
