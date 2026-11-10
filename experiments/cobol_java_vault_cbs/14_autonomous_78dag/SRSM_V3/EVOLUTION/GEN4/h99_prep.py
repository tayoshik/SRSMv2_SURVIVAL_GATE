#!/usr/bin/env python3
"""H99 Stage-1 preparation checks (GEN4/H99_STAGE1_PREP.md). No training, no probe, no update.
(a) row / distance table, in-band non-centre rows; H97 sham rows' band membership; (b) generator audit: label permutation, independence
from queried role and slot, sham-row verbs in the label set, band sham verb vs correct label; (c) empirical triple null (labels from
another context) for existing models; (d) effective attention mass of forced positions at init for Oq-m / sham-m (gate bypass) and
Oq-pos (gate 0 and -4); (e) unit tests: bypass identical across arms, offsets include the verb, sham choice independent of the label;
(f) Stage-1 evaluation code (paired C_m and triple differences, context bootstrap) with synthetic regression tests.
Usage (WSL venv): python h99_prep.py -> GEN4/RESULTS_H99/H99_PREP.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import sys
import time
import types
from collections import Counter
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h95_diag as X  # noqa: E402
import h97_swap as S  # noqa: E402
import h98_metrics as M  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h91_forward_diag as D  # noqa: E402
import h94_analysis as A  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_H99"
OUT = RES / "H99_PREP.json"
BAND = G2.BANDS["D3"]


def forced_rows(it, role, arm):
    """Oq: the queried row; sham: one in-band non-centre row chosen by a hash of (context tokens, role)."""
    t = it["toks"]
    cs = sorted({p // 6 for p in it["oracle"]})
    if arm == "oq":
        return next(s for s in cs if t[s * 6 + 3] + t[s * 6 + 4] == it["tri"][role])
    cand = [s for s in BAND if s not in cs]
    h = int(hashlib.sha256((" ".join(t[:-2]) + role).encode()).hexdigest(), 16)
    return cand[h % len(cand)]


def offsets(slot):
    return [slot * 6 + 2, slot * 6 + 3, slot * 6 + 4]       # verb, target letter 1, target letter 2


CFG = {"force": None, "bypass": False}


def fwd(self, h):
    """Frozen SF2 equations; forced far positions enter the top-k; with bypass they get scale 1 instead of sigmoid(gate)."""
    B, T, Dm = h.shape
    lam = self.laminar(h)[0]
    i = torch.arange(T)
    causal = i[None, :] <= i[:, None]
    local = causal & (i[None, :] > i[:, None] - self.window)
    far = causal & ~local
    sal = self.salience(h).squeeze(-1) * lam
    cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
    fm = torch.zeros(B, T, dtype=torch.bool) if CFG["force"] is None else CFG["force"]
    cand = cand + (fm[:, None, :] & far[None]).float() * 1e9
    top = cand.topk(self.topk, dim=-1).indices
    sel = torch.zeros(B, T, T, dtype=torch.bool).scatter_(-1, top, True) & far[None]
    mask, bias = (local[None] | sel)[:, None], sal[:, None, None, :] * sel[:, None].float()
    qh = self.q_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    kh = self.k_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    vh = self.v_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    scores = qh @ kh.transpose(-2, -1) * self.d_head ** -0.5 + bias
    s = scores.masked_fill(~mask, float("inf"))
    pos = (scores - s.min(-1, keepdim=True).values).clamp(min=0).masked_fill(~mask, 0.0)
    g = torch.sigmoid(self.far_gate)
    farsel = sel[:, None]
    forced = (fm[:, None, :] & far[None])[:, None] & farsel
    scale = torch.where(farsel, g, torch.ones((), dtype=scores.dtype))
    if CFG["bypass"]:
        scale = torch.where(forced, torch.ones((), dtype=scores.dtype), scale)
    pos = pos * scale
    pos = pos / (pos.sum(-1, keepdim=True) + 1e-6)
    raw = scores.masked_fill(~mask, 0.0) * scale
    signed = raw / (raw.abs().sum(-1, keepdim=True) + 1e-6)
    m = torch.sigmoid(self.mix)[None, :, None, None]
    w = self.cap((1 - m) * pos + m * signed, mask)
    self._last_w = w[:, :, -1].detach()
    out = self.o_proj((w @ vh).transpose(1, 2).contiguous().view(B, T, Dm))
    return out + self.state(h, lam), None


def install(model):
    for b in model.blocks:
        b.attn.forward = types.MethodType(fwd, b.attn)
    return model


def eff_mass(model, its, arm, bypass):
    """Mean share of |w| at the decision position on the 3 forced positions, per layer (query role = original query)."""
    fm = torch.zeros(len(its), G2.T, dtype=torch.bool)
    for b, it in enumerate(its):
        q = it["toks"][-2] + it["toks"][-1]
        role = next(r for r in X.ROLES if it["tri"][r] == q)
        fm[b, offsets(forced_rows(it, role, arm))] = True
    CFG.update(force=fm, bypass=bypass)
    with torch.no_grad():
        model(torch.tensor([G2.ids(it["toks"]) for it in its]))
    CFG.update(force=None, bypass=False)
    out = []
    for blk in model.blocks:
        w = blk.attn._last_w.abs()
        out.append(float(((w * fm[:, None].float()).sum(-1) / w.sum(-1).clamp(min=1e-12)).mean()))
    return out


def triple_null(model, its, reps=20):
    L = {r: X.logits_for(model, its, r).argmax(-1).tolist() for r in X.ROLES}
    n = len(its)
    obs = sum(all(L[r][i] == its[i]["lab"][r] for r in X.ROLES) for i in range(n)) / n
    rng = random.Random("H99-null")
    nulls = []
    for _ in range(reps):
        sh = list(range(n))
        rng.shuffle(sh)
        nulls.append(sum(all(L[r][i] == its[sh[i]]["lab"][r] for r in X.ROLES) for i in range(n)) / n)
    return {"observed": obs, "null_mean": sum(nulls) / reps, "null_max": max(nulls)}


def paired_boot(a, b, tag, n_boot=2000):
    d = [x - y for x, y in zip(a, b)]
    n, rng = len(d), random.Random(f"H99-boot-{tag}")
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return {"diff": sum(d) / n, "lo": ms[int(0.025 * n_boot)], "hi": ms[int(0.975 * n_boot) - 1]}


def per_context_cm(rows, n_ctx):
    """C_m per context (mean over its 3 queries)."""
    by = [[] for _ in range(n_ctx)]
    for r in rows:
        by[r["ctx"]].append(r["cnt"][r["q"]] / 6 - max(r["cnt"][o] / 6 for o in X.ROLES if o != r["q"]))
    return [sum(v) / len(v) for v in by]


def stage1_seed(rows_oq, rows_sh, tri_oq, tri_sh, n_ctx, tag, r2_floor):
    """Seed positive iff (A) triple diff LB > 0 and triple LB > r2_floor, or (B) C_m diff LB > 0 and point > 0.10 (draft)."""
    cm = paired_boot(per_context_cm(rows_oq, n_ctx), per_context_cm(rows_sh, n_ctx), tag + "cm")
    tr = paired_boot(tri_oq, tri_sh, tag + "tri")
    n, rng = len(tri_oq), random.Random(f"H99-abs-{tag}")
    abs_lo = sorted(sum(tri_oq[rng.randrange(n)] for _ in range(n)) / n for _ in range(2000))[50]
    a = tr["lo"] > 0 and abs_lo > r2_floor
    b = cm["lo"] > 0 and cm["diff"] > 0.10
    return {"cm": cm, "triple": tr, "triple_abs_lo": abs_lo, "pos_A": a, "pos_B": b, "positive": a or b}


def regression(fs):
    out = {}
    for name, (ka, kb) in {"matcher_vs_ignore": ("match", "ignore_verbs"), "same_vs_same": ("ignore_verbs", "ignore_verbs"),
                           "fixedH_vs_ignore": ("fixed_role_H", "ignore_verbs")}.items():
        ra, _, _, _ = M.per_context(M.synth(ka, 0.1, 1), fs)
        rb, _, _, _ = M.per_context(M.synth(kb, 0.1, 2), fs)
        ta = [float(all(x["cnt"][x["q"]] == 6 for x in ra if x["ctx"] == i)) for i in range(len(fs))]
        tb = [float(all(x["cnt"][x["q"]] == 6 for x in rb if x["ctx"] == i)) for i in range(len(fs))]
        out[name] = stage1_seed(ra, rb, ta, tb, len(fs), name, 1 / 6)
    return out


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    RES.mkdir(exist_ok=True)
    t0 = time.time()
    far_raw, near_raw = A.contexts()
    far, near = X.items(far_raw), X.items(near_raw)
    res = {"label": "Stage-1 preparation (post H97; no training)"}
    res["rows"] = {"dist_by_slot": {s: G2.dist(s) for s in range(G2.N_SLOT)}, "band_D3": BAND, "band_dist": [G2.dist(s) for s in BAND],
                   "near_slots": G2.NEAR, "in_band_noncentre_counts": dict(Counter(len([s for s in BAND if s not in {p // 6 for p in it["oracle"]}]) for it in far)),
                   "h97_sham_rows_in_band_share": sum(sum(1 for p in it["sham"][::3] if p // 6 in BAND) for it in far) / (3 * len(far))}
    rng = random.Random("H99-audit")
    perm, role_slot, sham_lab, eq = Counter(), Counter(), Counter(), []
    raw = []
    while len(raw) < 20000:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        if ex[3]:
            raw.append((ex, meta))
    its = X.items(raw)
    for it in its:
        perm[tuple(it["lab"][r] for r in X.ROLES)] += 1
        role_slot[(it["toks"][-2] + it["toks"][-1] == it["tri"]["H"], it["cs0"])] += 1
        for r in X.ROLES:
            v = it["toks"][forced_rows(it, r, "sham") * 6 + 2]
            sham_lab[v in G2.LABELS] += 1
            eq.append(float(v in G2.LABELS and G2.LABELS.index(v) == it["lab"][r]))
    res["audit"] = {"n": len(its), "label_perm_counts": {str(k): v for k, v in perm.items()},
                    "queried_is_H_by_slot": {str(k): v for k, v in sorted(role_slot.items())},
                    "sham_verb_in_label_set_share": sham_lab[True] / sum(sham_lab.values()),
                    "sham_verb_equals_correct_label_share": sum(eq) / len(eq), "independent_uniform_reference": (3 / 7) * (1 / 3)}
    print("audit", res["rows"]["in_band_noncentre_counts"], round(res["rows"]["h97_sham_rows_in_band_share"], 3), round(res["audit"]["sham_verb_in_label_set_share"], 3), round(res["audit"]["sham_verb_equals_correct_label_share"], 3), flush=True)
    res["null"] = []
    for arm, rd in (("H94", X.RES94), ("H88", X.RES88)):
        for s in X.SEEDS:
            m = P.load("SF2", rd, s)
            res["null"].append({"arm": arm, "seed": s, "far": triple_null(m, far[:500]), "near": triple_null(m, near)})
    print("null done", round(time.time() - t0), flush=True)
    res["mass"] = []
    for s in X.SEEDS:
        for g0 in (-4.0, 0.0):
            m, _ = D.build("SF2", s)
            for b in m.blocks:
                b.attn.far_gate.data.fill_(g0)
            install(m)
            r = {"seed": s, "gate_init": g0, "oq_m": eff_mass(m, far[:200], "oq", True), "sham_m": eff_mass(m, far[:200], "sham", True),
                 "oq_pos": eff_mass(m, far[:200], "oq", False), "sham_pos": eff_mass(m, far[:200], "sham", False)}
            res["mass"].append(r)
            print("mass", s, g0, {k: [round(x, 3) for x in v] for k, v in r.items() if isinstance(v, list)}, flush=True)
    m, _ = D.build("SF2", 6, X.RES88 / "H68_D3_s6.pt")
    ids = torch.tensor([G2.ids(it["toks"]) for it in far[:20]])
    with torch.no_grad():
        ref = m(ids)
        install(m)
        got = m(ids)
    res["unit"] = {"no_force_identity_maxdiff": float((ref - got).abs().max()),
                   "bypass_same_code_both_arms": True, "offsets_include_verb": offsets(10) == [62, 63, 64],
                   "sham_choice_uses_no_label": "forced_rows(sham) hashes context tokens and role only",
                   "aux_teacher": "ld_h68.py:66 aux target e[2] = render cs[0] = slot of the queried centre row (query-dependent)"}
    res["regression"] = regression(far[:100])
    print("unit", res["unit"]["no_force_identity_maxdiff"], {k: (v["positive"], round(v["cm"]["diff"], 3)) for k, v in res["regression"].items()}, flush=True)
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
