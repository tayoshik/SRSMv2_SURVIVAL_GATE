#!/usr/bin/env python3
"""H95 post-H94 diagnostics (GEN4/H95_POST_H94_DIAG_CARD.md). Existing checkpoints only; no training.
C1 letter-type pair rates (H94, H88, TG); C2 gate / salience effective update (init and 24k, H94 and H88);
C3 near-removal modes A/B/C and inference oracle / sham / oracle-vperm; D last-arm selection rule.
The SF2 attention forward is re-implemented on module instances with the frozen equations (srsm_sf2_attention.py untouched).
Usage (WSL venv): python h95_diag.py check|C1|C2|C3|merge -> GEN4/RESULTS_H95/ (each part refuses overwrite)"""
from __future__ import annotations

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
import mt_subj as M1  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import h90_near_pair as P  # noqa: E402
import h91_forward_diag as D  # noqa: E402
import h94_analysis as A  # noqa: E402

RES, RES94, RES88, RES86 = HERE / "RESULTS_H95", HERE / "RESULTS_H94", HERE / "RESULTS_H88", HERE / "RESULTS_H86"
CELL, SEEDS, LAST, BS = "D3", [6, 7, 8, 9], G2.T - 1, 100
ROLES = ("H", "P1", "P2")
DELTA, REC_SHARE = 0.05, 0.5

# ------------------------------------------------------------------ items
def items(raw):
    out = []
    for i, ((toks, y, cs0, isfar), meta) in enumerate(raw):
        h = meta["hub"]
        cs = meta["centre_slots"]
        cen = [toks[s * 6 + 3] + toks[s * 6 + 4] for s in cs]
        tri = {"H": h, "P1": next(c for c in cen if c != h and c[0] == h[0]), "P2": next(c for c in cen if c != h and c[1] == h[1])}
        rng = random.Random(f"H95-sham-{i}")
        pool = [s for s in range(27) if s not in cs and toks[s * 6 + 2] in G2.VERBS]
        sham = sorted(rng.sample(pool, 3))
        out.append({"toks": toks, "y": y, "cs0": cs0, "tri": tri, "lab": {r: P.label_of(toks, q) for r, q in tri.items()},
                    "oracle": sorted(s * 6 + o for s in cs for o in (2, 3, 4)), "sham": [s * 6 + o for s in sham for o in (2, 3, 4)],
                    "ev": [cs0 * 6 + o for o in (2, 3, 4)]})
    return out


# ------------------------------------------------------------------ attention override (frozen equations)
CFG = {"mode": "actual", "gate": None, "force": None, "pidx": None}


def fwd(self, h):
    B, T, Dm = h.shape
    lam = self.laminar(h)[0] if self.flags["stream_regularity"] else None
    i = torch.arange(T)
    causal = i[None, :] <= i[:, None]
    local = causal & (i[None, :] > i[:, None] - self.window)
    far = causal & ~local
    sal = self.salience(h).squeeze(-1)
    if lam is not None:
        sal = sal * lam
    cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
    if CFG["force"] is not None:
        cand = cand + (CFG["force"][:, None, :] & far[None]).float() * 1e9
    top = cand.topk(min(self.topk, T), dim=-1).indices
    sel = torch.zeros(B, T, T, dtype=torch.bool).scatter_(-1, top, True) & far[None]
    mask, bias, farm = (local[None] | sel)[:, None], sal[:, None, None, :] * sel[:, None].float(), sel[:, None]
    qh = self.q_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    kh = self.k_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    vh = self.v_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
    scores = qh @ kh.transpose(-2, -1) * self.d_head ** -0.5 + bias
    saved = None
    if CFG["gate"] is not None:
        saved = self.far_gate.data.clone()
        self.far_gate.data.fill_(CFG["gate"])
    w = self.cap(self.normalize(scores, mask, farm), mask)
    if saved is not None:
        self.far_gate.data.copy_(saved)
    mode = CFG["mode"]
    if mode == "actual":
        out = w @ vh
    else:
        wf = w * farm.float()
        wl = w - wf
        if mode == "B":
            out = wl @ vh
        elif mode == "C":
            out = wl @ vh + wf @ vh.roll(1, 0)
        elif mode == "vperm":
            vh2, pidx = vh.clone(), CFG["pidx"]
            for b in range(B):
                src = (b - 1) % B
                vh2[b, :, pidx[b]] = vh[src, :, pidx[src]]
            out = wl @ vh + wf @ vh2
        else:
            raise ValueError(mode)
    out = self.o_proj(out.transpose(1, 2).contiguous().view(B, T, Dm))
    if self.flags["state_channel"]:
        out = out + self.state(h, lam)
    return out, None


def install(model):
    for b in model.blocks:
        b.attn.forward = types.MethodType(fwd, b.attn)
    return model


def logits_for(model, its, role, mode="actual", gate=None, force=None):
    """Logits [N, 3] for query role (or 'orig' = the item's own query)."""
    out = []
    with torch.no_grad():
        for k in range(0, len(its), BS):
            chunk = its[k:k + BS]
            ids = torch.tensor([G2.ids(it["toks"] if role == "orig" else it["toks"][:-2] + list(it["tri"][role])) for it in chunk])
            fm = None
            if force is not None:
                fm = torch.zeros(len(chunk), G2.T, dtype=torch.bool)
                for b, it in enumerate(chunk):
                    fm[b, it[force]] = True
            CFG.update(mode=mode, gate=gate, force=fm, pidx=[torch.tensor(it["oracle"]) for it in chunk])
            out.append(model(ids))
    CFG.update(mode="actual", gate=None, force=None, pidx=None)
    return torch.cat(out)


def score(model, its, **kw):
    """Per-context ok per role, L1 / L2 / pooled pair, role-balanced acc, mean correct-label margin."""
    ok, mg = {}, []
    for r in ROLES:
        L = logits_for(model, its, r, **kw)
        lab = torch.tensor([it["lab"][r] for it in its])
        ok[r] = (L.argmax(-1) == lab).int().tolist()
        corr = L.gather(1, lab[:, None]).squeeze(1)
        other = L.masked_fill(F.one_hot(lab, 3).bool(), float("-inf")).max(-1).values
        mg.append((corr - other).tolist())
    n = len(its)
    l1 = [ok["H"][i] * ok["P2"][i] for i in range(n)]
    l2 = [ok["H"][i] * ok["P1"][i] for i in range(n)]
    return {"L1": l1, "L2": l2, "pair": [(a + b) / 2 for a, b in zip(l1, l2)],
            "rb": [(ok["H"][i] + ok["P1"][i] + ok["P2"][i]) / 3 for i in range(n)], "margin": [sum(m[i] for m in mg) / 3 for i in range(n)]}


def mean(xs):
    return sum(xs) / len(xs)


def summ(s):
    return {k: mean(v) for k, v in s.items()} | {"min_L1_L2": min(mean(s["L1"]), mean(s["L2"]))}


def load_sf2(res, s):
    return install(P.load("SF2", res, s))


# ------------------------------------------------------------------ C1
def c1(far, near):
    out = []
    for arm, res, seeds in (("SF2-H94", RES94, SEEDS), ("SF2-H88", RES88, SEEDS), ("TG-H86", RES86, [6, 7, 8, 9, 10])):
        for s in seeds:
            m = P.load("TG" if arm.startswith("TG") else "SF2", res, s)
            sf, sn = score(m, far), score(m, near)
            out.append({"arm": arm, "seed": s, "far": summ(sf), "near": summ(sn), "_far": sf})
            print("C1", arm, s, {k: round(v, 3) for k, v in out[-1]["far"].items() if k in ("L1", "L2", "min_L1_L2", "pair")}, flush=True)
    for s in SEEDS:
        a = next(r for r in out if r["arm"] == "SF2-H94" and r["seed"] == s)["_far"]
        b = next(r for r in out if r["arm"] == "SF2-H88" and r["seed"] == s)["_far"]
        out.append({"arm": "H94-H88", "seed": s, "L1": A.paired(a["L1"], b["L1"], f"h95c1L1{s}"), "L2": A.paired(a["L2"], b["L2"], f"h95c1L2{s}")})
    for r in out:
        r.pop("_far", None)
    return {"bound": "a model invariant to query letter 1 scores exactly 0 on L2 pairs (and vice versa): centre labels are distinct (render)",
            "runs": out}


# ------------------------------------------------------------------ C2
def c2_model(arm_res, s, trained, far, near):
    if trained:
        m, _ = D.build("SF2", s, arm_res / f"H68_{CELL}_s{s}.pt")
        head = torch.nn.Linear(64, G2.N_SLOT)
        head.load_state_dict(torch.load(arm_res / f"H68_{CELL}_s{s}.pt", map_location="cpu", weights_only=False)["aux_head"])
    else:
        m, _ = D.build("SF2", s)                       # same RNG stream as training: manual_seed, Net, then the aux head
        head = torch.nn.Linear(64, G2.N_SLOT)
        if arm_res == RES94:
            for b in m.blocks:
                b.attn.far_gate.data.fill_(0.0)
    named = [(n, p) for n, p in m.named_parameters()] + [(f"aux.{n}", p) for n, p in head.named_parameters()]
    params = [p for _, p in named]
    idx = {n: i for i, (n, _) in enumerate(named)}
    gate_i = [idx[f"blocks.{l}.attn.far_gate"] for l in range(2)]
    sal_i = [idx[f"blocks.{l}.attn.salience.weight"] for l in range(2)]
    qkv_i = {l: [i for n, i in idx.items() if n.startswith(f"blocks.{l}.attn.") and n.split(".")[3] in ("q_proj", "k_proj", "v_proj")] for l in range(2)}
    cap = {}
    m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    hs = []
    for b in m.blocks:
        b.attn.register_forward_pre_hook(lambda mod, a: hs.append(a[0]))

    def run(batch):
        hs.clear()
        ids = torch.tensor([G2.ids(it["toks"]) for it in batch])
        loss = F.cross_entropy(m(ids), torch.tensor([it["y"] for it in batch])) + F.cross_entropy(head(cap["z"]), torch.tensor([it["cs0"] for it in batch]))
        return loss, list(hs)

    def flat(gs, sub=None):
        sub = range(len(gs)) if sub is None else sub
        return torch.cat([gs[i].reshape(-1) for i in sub])

    def cos(a, b):
        return float((a @ b) / (a.norm() * b.norm()).clamp(min=1e-30))

    rec = {"gate_grad": [[], []], "margin": [[], []], "margin_z": [[], []], "inside": [[], []], "d_all": [[], []], "d_sal": [[], []],
           "cos_all": [], "cos_qkv": [[], []]}
    for j in range(10):
        fb, nb = far[j * 50:(j + 1) * 50], near[j * 50:(j + 1) * 50]
        lf, hf = run(fb)
        gL = torch.autograd.grad(lf, params, retain_graph=True, allow_unused=True)
        gL = [torch.zeros_like(p) if g is None else g for g, p in zip(gL, params)]
        for l in range(2):
            rec["gate_grad"][l].append(float(gL[gate_i[l]]))
            attn, h = m.blocks[l].attn, hf[l]
            sal = attn.salience(h).squeeze(-1)
            if attn.flags["stream_regularity"]:
                sal = sal * attn.laminar(h)[0]
            sfar = sal[:, :LAST - attn.window + 1]
            kth = sfar.topk(attn.topk, dim=-1).values[:, -1]
            ev = torch.stack([sal[b, it["ev"]].max() for b, it in enumerate(fb)])
            mg = kth - ev
            rec["margin"][l] += mg.tolist()
            rec["margin_z"][l] += (mg / sfar.std(-1).clamp(min=1e-12)).tolist()
            rec["inside"][l] += (mg <= 0).float().tolist()
            gm = torch.autograd.grad(mg.mean(), params, retain_graph=True, allow_unused=True)
            gm = [torch.zeros_like(p) if g is None else g for g, p in zip(gm, params)]
            rec["d_all"][l].append(float(-(flat(gm) @ flat(gL))))
            rec["d_sal"][l].append(float(-(flat(gm, sal_i) @ flat(gL, sal_i))))
        ln, _ = run(nb)
        gN = torch.autograd.grad(ln, params, allow_unused=True)
        gN = [torch.zeros_like(p) if g is None else g for g, p in zip(gN, params)]
        rec["cos_all"].append(cos(flat(gN), flat(gL)))
        for l in range(2):
            rec["cos_qkv"][l].append(cos(flat(gN, qkv_i[l]), flat(gL, qkv_i[l])))
    med = lambda xs: sorted(xs)[len(xs) // 2]  # noqa: E731
    return {"gate_logit": [float(b.attn.far_gate) for b in m.blocks],
            "layers": [{"layer": l, "gate_grad_mean": mean(rec["gate_grad"][l]), "share_batches_descent_closes": mean([float(g > 0) for g in rec["gate_grad"][l]]),
                        "margin_median": med(rec["margin"][l]), "margin_z_median": med(rec["margin_z"][l]), "share_evidence_in_topk": mean(rec["inside"][l]),
                        "share_batches_descent_narrows_all": mean([float(d < 0) for d in rec["d_all"][l]]),
                        "share_batches_descent_narrows_salience_only": mean([float(d < 0) for d in rec["d_sal"][l]]),
                        "d_all_mean": mean(rec["d_all"][l]), "d_sal_mean": mean(rec["d_sal"][l]),
                        "cos_near_far_qkv_mean": mean(rec["cos_qkv"][l]), "cos_near_far_qkv_min": min(rec["cos_qkv"][l])} for l in range(2)],
            "cos_near_far_all_mean": mean(rec["cos_all"]), "cos_near_far_all_min": min(rec["cos_all"]), "cos_near_far_all": rec["cos_all"]}


def gate_slope(s):
    cur = [c for c in json.loads((RES94 / f"H68_{CELL}_s{s}.json").read_text())["curve"] if c["step"] >= 12000]
    xs = [c["step"] for c in cur]
    out = []
    for l in range(2):
        ys = [c["far_gate"][l] for c in cur]
        mx, my = mean(xs), mean(ys)
        out.append(1000 * sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs))
    return out   # logit change per 1,000 updates, 12k-24k


def c2(far, near):
    out = []
    for name, res in (("H94", RES94), ("H88", RES88)):
        for s in SEEDS:
            for trained in (False, True):
                r = {"arm": name, "seed": s, "point": "24k" if trained else "init", **c2_model(res, s, trained, far, near)}
                if name == "H94" and trained:
                    r["gate_slope_per_1k_12k_24k"] = gate_slope(s)
                out.append(r)
                print("C2", name, s, r["point"], [round(g, 3) for g in r["gate_logit"]],
                      [(round(x["gate_grad_mean"], 4), x["share_batches_descent_closes"], round(x["margin_median"], 3), x["share_evidence_in_topk"],
                        x["share_batches_descent_narrows_all"]) for x in r["layers"]], round(r["cos_near_far_all_mean"], 3), flush=True)
    return {"decay_term": 0.0, "decay_source": "ld_h68.py:59 AdamW weight_decay=0.0 for all params",
            "no_intermediate_checkpoints": True, "runs": out}


# ------------------------------------------------------------------ C3 and D
def c3(far, near):
    h94 = json.loads((RES94 / "H94_ANALYSIS.json").read_text())
    deficit = {r["seed"]: -r["near_role_bal"]["diff"] for r in h94["runs"]}
    inferior = [r["seed"] for r in h94["runs"] if not r["near_role_bal"]["non_inferior"]]
    out = []
    for name, res in (("H94", RES94), ("H88", RES88)):
        for s in SEEDS:
            m = load_sf2(res, s)
            nr = {"actual": score(m, near), "A": score(m, near, gate=-30.0), "B": score(m, near, mode="B"), "C": score(m, near, mode="C")}
            fr = {"actual": score(m, far), "oracle": score(m, far, force="oracle"), "sham": score(m, far, force="sham"),
                  "vperm": score(m, far, mode="vperm", force="oracle"),
                  "oracle_open": score(m, far, force="oracle", gate=0.0), "sham_open": score(m, far, force="sham", gate=0.0)}
            r = {"arm": name, "seed": s, "near": {k: summ(v) for k, v in nr.items()}, "far": {k: summ(v) for k, v in fr.items()},
                 "near_A_minus_actual": A.paired(nr["A"]["rb"], nr["actual"]["rb"], f"h95A{name}{s}"),
                 "near_B_minus_actual": A.paired(nr["B"]["rb"], nr["actual"]["rb"], f"h95B{name}{s}"),
                 "near_C_minus_actual": A.paired(nr["C"]["rb"], nr["actual"]["rb"], f"h95C{name}{s}"),
                 "far_oracle_minus_sham": A.paired(fr["oracle"]["pair"], fr["sham"]["pair"], f"h95os{name}{s}"),
                 "far_oracle_minus_sham_margin": mean(fr["oracle"]["margin"]) - mean(fr["sham"]["margin"]),
                 "far_oracle_minus_vperm": A.paired(fr["oracle"]["pair"], fr["vperm"]["pair"], f"h95ov{name}{s}"),
                 "far_oracle_open_minus_sham_open": A.paired(fr["oracle_open"]["pair"], fr["sham_open"]["pair"], f"h95oso{name}{s}")}
            if name == "H94":
                rec = r["near_A_minus_actual"]
                r["recovered"] = s in inferior and rec["lo"] > 0 and rec["diff"] >= REC_SHARE * deficit[s]
                r["oracle_ok"] = r["far_oracle_minus_sham"]["lo"] > DELTA and r["far_oracle_minus_sham_margin"] > 0
            out.append(r)
            print("C3", name, s, "nearA", {k: round(v, 3) for k, v in r["near_A_minus_actual"].items()}, "B", round(r["near_B_minus_actual"]["diff"], 3),
                  "C", round(r["near_C_minus_actual"]["diff"], 3), "o-s", {k: round(v, 3) for k, v in r["far_oracle_minus_sham"].items()},
                  "o-v", round(r["far_oracle_minus_vperm"]["diff"], 3), r.get("recovered"), r.get("oracle_ok"), flush=True)
    h = [r for r in out if r["arm"] == "H94"]
    n_rec = sum(r["recovered"] for r in h)
    row1 = n_rec >= 2
    oracle_est = sum(r["oracle_ok"] for r in h) >= 3
    rule = 1 if row1 else (2 if not oracle_est else 3)
    return {"near_inferior_seeds": inferior, "deficit": deficit, "n_recovered": n_rec, "row1": row1, "oracle_established": oracle_est,
            "k_oracle_ok": sum(r["oracle_ok"] for r in h),
            "selected_rule": rule, "proposal": {1: "separate-softmax arm (owner)", 2: "candidate-oracle training arm (owner)",
                                                 3: "no training arm; close series (owner)"}[rule], "runs": out}


def check(far, near):
    m = P.load("SF2", RES94, 6)
    ids = torch.tensor([G2.ids(it["toks"]) for it in far[:20]])
    with torch.no_grad():
        ref = m(ids)
    install(m)
    with torch.no_grad():
        got = m(ids)
    assert float((ref - got).abs().max()) < 1e-5, float((ref - got).abs().max())
    print("CHECK override max diff", float((ref - got).abs().max()), "oracle pos", far[0]["oracle"], "sham", far[0]["sham"], "ev", far[0]["ev"], flush=True)
    a = score(m, far[:100])
    print("CHECK actual pair", mean(a["pair"]), "oracle", mean(score(m, far[:100], force="oracle")["pair"]), "sham", mean(score(m, far[:100], force="sham")["pair"]),
          "near actual", mean(score(m, near[:100])["rb"]), "near B", mean(score(m, near[:100], mode="B")["rb"]), flush=True)
    r = c2_model(RES94, 6, True, far, near)
    print("CHECK C2", r["gate_logit"], [(round(x["gate_grad_mean"], 5), round(x["margin_median"], 3)) for x in r["layers"]], flush=True)
    print("CHECK OK", len(far), len(near), flush=True)


def main():
    torch.set_num_threads(2)
    far_raw, near_raw = A.contexts()
    far, near = items(far_raw), items(near_raw)
    part = sys.argv[1]
    if part == "check":
        return check(far, near)
    RES.mkdir(exist_ok=True)
    out = RES / f"H95_{part}.json"
    if out.exists():
        raise SystemExit("STOP: exists (run once)")
    t0 = time.time()
    if part == "merge":
        res = {"card": "GEN4/H95_POST_H94_DIAG_CARD.md", **{p: json.loads((RES / f"H95_{p}.json").read_text()) for p in ("C1", "C2", "C3")}}
        (RES / "H95_ANALYSIS.json").write_text(json.dumps(res, indent=1) + "\n")
        out.write_text("{}\n")
        return
    res = {"C1": c1, "C2": c2, "C3": c3}[part](far, near)
    res |= {"env": {"python": sys.version.split()[0], "torch": torch.__version__}, "seconds": round(time.time() - t0)}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", part, res["seconds"], res.get("selected_rule"), flush=True)


if __name__ == "__main__":
    main()
