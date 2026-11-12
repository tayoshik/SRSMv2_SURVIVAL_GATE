#!/usr/bin/env python3
"""SF2 diagnosis battery for the SF2 port runs (GEN4/SF2_DIAG_CARD.md). Forward only. New items, RNG 'MTv3d2l-SF2P-diag'.
Output-level tests T1-T5 as e0_battery (same constructions); thresholds RE-DERIVED here from synthetic operating characteristics:
  for each test, threshold = midpoint between the near-ceiling random-error policy (noise_0.15, point value) and the 50 % context-level
  mixture of the test's designed shortcut (point value); applied to the same bound side as E0 (LB for T1-T4 diff, UB for capture / leak).
Self-check: the grid of e0_battery with the derived thresholds; complementarity: primary FAR_PASS (L1 addendum-A statistics) of every
synthetic policy, cross-tabulated with the battery verdict.
SF2-specific selection diagnostics (models only, descriptive): at the decision position 182, per layer, whether the queried row's target
positions are among the selected far keys, the attention mass on the queried row, and sigmoid(far_gate).
Usage: python sf2_diag.py selfcheck -> RESULTS_SF2P/SF2_DIAG_SELFCHECK.json ; python sf2_diag.py models -> RESULTS_SF2P/SF2_DIAG_RESULT.json"""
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
import mt_subj_v3d2l as G2  # noqa: E402
import e0_battery as E  # noqa: E402
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402

OUT = HERE / "RESULTS_SF2P"
N_FAR, N_NEAR = 1000, 500
SEEDS, CONDS = [40, 41], ["B", "a", "b"]
DESIGN = {"T1_cf_cond_LB": ("T1_cf_cond", "position", "lo"), "T2_acc_LB": ("T2_acc", "queryignore", "lo"),
          "T3_diff_LB": ("T3_diff", "position", "lo"), "T4_diff_LB": ("T4a_diff", "letter1", "lo"),
          "T4_capture_UB": ("T4a_capture", "letter1", "hi"), "T5_leak_UB": ("T5_leak", "position", "hi")}


def raw(name):
    rng = random.Random(name)
    far, near = [], []
    while len(far) < N_FAR or len(near) < N_NEAR:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, N_FAR) if ex[3] else (near, N_NEAR)
        if len(b) < cap:
            b.append((ex, meta))
    return far, near


def ctx_dicts(rawlist, isfar):
    out = []
    for (toks, y, cs0, f), meta in rawlist:
        cs = meta["centre_slots"]; hub = meta["hub"]
        cen = {E.tgt(toks, s): s for s in cs}
        tri = {"H": hub, "P1": next(c for c in cen if c != hub and c[0] == hub[0]), "P2": next(c for c in cen if c != hub and c[1] == hub[1])}
        out.append({"toks": toks, "tri": tri, "slot": {r: cen[tri[r]] for r in E.ROLES}, "band": G2.BANDS["D3"] if isfar else list(G2.NEAR), "far": isfar})
    return out


def policy_fn(pol, its):
    """logit_fn(items, role) for l1 statistics from a synthetic policy (one-hot logits)."""
    def f(items, role):
        res = []
        for v in items:
            t = v["toks"][:-2] + list(v["tri"][role])
            rs = S.role_slots(v)
            rec = {"toks": t, "kind": "perm6", "ctx": v["ix"], "q": role, "aux": {"orig_slot": rs[role], "hub": v["tri"]["H"]}}
            p = pol(rec)
            res.append(torch.nn.functional.one_hot(torch.tensor(p), 3).float())
        return res
    return f


def policies():
    pols = {"match2": (E.match2, "PASS"), "noise_0.05": (E.noisy(0.05), "PASS"), "noise_0.15": (E.noisy(0.15), "PASS")}
    for k, f in E.SHORT.items():
        pols[k] = (f, "FAIL")
        for lvl in ("context", "query"):
            for m, exp in ((0.05, "PASS"), (0.25, "DESCRIPTIVE"), (0.50, "FAIL")):
                pols[f"mix_{k}_{lvl}_{m}"] = (E.mixed(f, m, lvl), exp)
    return pols


def selfcheck():
    OUT.mkdir(exist_ok=True)
    p = OUT / "SF2_DIAG_SELFCHECK.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    rf, rn = raw("MTv3d2l-SF2P-diag")
    recs = E.variants(ctx_dicts(rf, True))
    pols = policies()
    vals = {}
    for name, (f, _) in pols.items():
        vals[name] = E.metrics(recs, [f(r) for r in recs], N_FAR, f"sd-{name}")
    # derive thresholds
    th = {}
    for key, (stat, short, side) in DESIGN.items():
        a = vals["noise_0.15"][stat]["point"]
        b = vals[f"mix_{short}_context_0.5"][stat]["point"]
        th[key] = (a + b) / 2
    E.TH = th
    # re-judge with derived thresholds
    res = {"derived_thresholds": th, "derivation": {k: {"pass_ref_noise_0.15": vals["noise_0.15"][v[0]]["point"],
                                                     "fail_ref": f"mix_{v[1]}_context_0.5", "fail_ref_value": vals[f"mix_{v[1]}_context_0.5"][v[0]]["point"]}
                                                 for k, v in DESIGN.items()}, "policies": {}}
    far_items = X.items(rf)
    for i, it in enumerate(far_items):
        it["ix"] = i
    ok_all = True
    for name, (f, exp) in pols.items():
        m = E.metrics(recs, [f(r) for r in recs], N_FAR, f"sd2-{name}")
        got = "PASS" if m["checks"]["E0_PASS"] else "FAIL"
        ok = exp == "DESCRIPTIVE" or exp == got
        if name in E.SHORT:
            ok = ok and not m["checks"][E.DESIGNED[name]]
        ok_all &= ok
        prim = CA.one(policy_fn(f, far_items), far_items, f"sdp-{name}")
        pc = CA.far_checks(prim)
        res["policies"][name] = {"expected": exp, "battery": got, "ok": ok, "checks": m["checks"], "primary_FAR_PASS": pc["FAR_PASS"],
                                 "primary": {"min_q_lo": prim["min_q_C_m"]["lo"], "triple_lo": prim["triple_perm_all6"]["lo"],
                                             "disc1_lo": prim["disc_H_P1"]["lo"], "disc2_lo": prim["disc_H_P2"]["lo"]}}
        print(f"{name:32s} exp {exp:11s} battery {got} ok {ok}  primary {pc['FAR_PASS']}", flush=True)
    tab = {}
    for name, r in res["policies"].items():
        key = f"battery_{r['battery']}_primary_{'PASS' if r['primary_FAR_PASS'] else 'FAIL'}"
        tab.setdefault(key, []).append(name)
    res["complementarity"] = tab
    res["shortcut_policies_passing_both"] = [n for n in tab.get("battery_PASS_primary_PASS", []) if n not in ("match2", "noise_0.05", "noise_0.15")]
    res["SELFCHECK_PASS"] = ok_all
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("THRESHOLDS", {k: round(v, 4) for k, v in th.items()})
    print("COMPLEMENTARITY", {k: len(v) for k, v in tab.items()}, "both-pass shortcuts:", res["shortcut_policies_passing_both"])
    print("SELFCHECK_PASS", ok_all)


def selection(model, ctxs, n=300):
    """Decision position 182: per layer, share of contexts whose queried row target (6s+3, 6s+4) is in the selected far set,
    and mean attention mass (|w| summed over heads / n_heads) on the queried row's 6 tokens."""
    import torch.nn.functional as F  # noqa: F401
    res = {l: {"sel_any": 0, "sel_both": 0, "mass": 0.0} for l in range(len(model.blocks))}
    cap = {}
    hooks = []
    for l, b in enumerate(model.blocks):
        def pre(mod, inp, l=l):
            h = mod.n1(inp[0])
            att = mod.attn
            lam = att.laminar(h)[0] if att.flags["stream_regularity"] else None
            mask, bias, far = att.allowed_mask(h, lam)
            cap[l] = far[:, 0, -1]                                    # [B, T] selected far keys of the decision position
        hooks.append(b.register_forward_pre_hook(pre))
        orig = b.attn.normalize

        def norm(scores, mask, far=None, orig=orig, l=l):
            w = orig(scores, mask, far)
            cap[f"w{l}"] = w[:, :, -1].abs().mean(1)                  # [B, T]
            return w
        b.attn.normalize = norm
    with torch.no_grad():
        for c in ctxs[:n]:
            for q in E.ROLES:
                t = E.with_query(c["toks"], c["tri"][q])
                model(torch.tensor([G2.ids(t)]))
                s = c["slot"][q]
                for l in res:
                    sel = cap[l][0]
                    res[l]["sel_any"] += int(bool(sel[6 * s + 3] or sel[6 * s + 4]))
                    res[l]["sel_both"] += int(bool(sel[6 * s + 3] and sel[6 * s + 4]))
                    res[l]["mass"] += float(cap[f"w{l}"][0, 6 * s:6 * s + 6].sum())
    for h in hooks:
        h.remove()
    for b in model.blocks:
        del b.attn.normalize
    k = 3 * min(n, len(ctxs))
    return {l: {"sel_any": v["sel_any"] / k, "sel_both": v["sel_both"] / k, "mass_on_row": v["mass"] / k,
                "gate": float(torch.sigmoid(model.blocks[l].attn.far_gate))} for l, v in res.items()}


def models():
    import sf2p_train as ST
    sc = json.loads((OUT / "SF2_DIAG_SELFCHECK.json").read_text())
    assert sc["SELFCHECK_PASS"]
    E.TH = sc["derived_thresholds"]
    p = OUT / "SF2_DIAG_RESULT.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    torch.set_num_threads(2)
    rf, rn = raw("MTv3d2l-SF2P-diag")
    cf, cn = ctx_dicts(rf, True), ctx_dicts(rn, False)
    sets = {"far": (E.variants(cf), N_FAR, cf), "near": (E.variants(cn), N_NEAR, cn)}
    res, t0 = {"card": "GEN4/SF2_DIAG_CARD.md", "thresholds": E.TH, "runs": {}}, time.time()
    for c in CONDS:
        for s in SEEDS:
            m = ST.load(OUT / f"SF2P_{ST.NAME[c]}_s{s}.pt", c, s)
            r = {}
            for band, (recs, n, ctxs) in sets.items():
                L = X.logits_for(m, [{"toks": x["toks"], "oracle": []} for x in recs], "orig")
                r[band] = E.metrics(recs, L.argmax(-1).tolist(), n, f"sf2d-{c}{s}-{band}")
                r[band]["selection"] = selection(m, ctxs)
            res["runs"][f"{c}_s{s}"] = r
            print("RUN", c, s, r["far"]["checks"], round(time.time() - t0), flush=True)
    p.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    selfcheck() if sys.argv[1] == "selfcheck" else models()
