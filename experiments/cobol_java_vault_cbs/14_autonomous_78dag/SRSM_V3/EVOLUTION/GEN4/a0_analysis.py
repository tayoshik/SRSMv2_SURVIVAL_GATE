#!/usr/bin/env python3
"""A0 forward-only analysis of PC-SHIFT1 checkpoints (GEN4/A0_CARD.md, frozen at e180b1e). No training.
M1 z-probe (method of h87_analysis.py), M2 row-key probe at the target-ID D position 6s+4 (method of stage0_fwd.row_probes),
M3 inference-time shift removal with l1_harness.evaluate on the l1_eval far set. Probe functions are copied, not imported,
because importing h85_analysis / h87_analysis patches ld_h68 at import time.
Usage (WSL venv): python a0_analysis.py -> GEN4/RESULTS_A0/A0_RESULT.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import json
import random
import subprocess
import sys
import time
import types
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "GEN3"))
import l1_eval as LE  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_model as LM  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402

RES = HERE / "RESULTS_A0"
OUT = RES / "A0_RESULT.json"
CKPTS = [  # (group, arm, seed, results dir)
    ("pass", "shiftqkv", 20, "RESULTS_L1"), ("pass", "shiftqkv", 21, "RESULTS_L1"), ("pass", "shiftqkv", 30, "RESULTS_L1C"),
    ("pass", "shiftqkv", 31, "RESULTS_L1C"), ("pass", "shiftqkv", 33, "RESULTS_L1C"), ("pass", "shiftq", 21, "RESULTS_L1"),
    ("partial", "shiftqkv", 32, "RESULTS_L1C"), ("partial", "shiftq", 20, "RESULTS_L1"),
    ("tg", "tg", 20, "RESULTS_L1"), ("tg", "tg", 30, "RESULTS_L1C"), ("tg", "tg", 31, "RESULTS_L1C")]
LETTERS = sorted(set("".join(G2.IDS)))
N_DIAG, N_FIT, BS = 20000, 20000, 500
N_PROBE_FIT, N_PROBE_TEST = 4000, 1000
EXACT_REL = 1e-6
Z_ACC_Q1, Z_ACC_Q2, KEY_C = 0.60, 0.90, 0.50


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ M1 (h87_analysis method)
def diag_far():
    rng = random.Random("MTv3d-diag-D3")
    return [e for e in (G2.example_v3(rng, "D3", with_meta=True) for _ in range(N_DIAG)) if e[0][3]]


def with_query(toks, x):
    return toks[:-2] + [x[0], x[1]]


def ablations(items):
    rng = random.Random("H85-qablate")
    out = {"KEEP_1": [], "KEEP_2": [], "NONE": []}
    for (t, *_), meta in items:
        q = G2.query(t)
        used = set("".join(G2.row_ids(t, s)[2] for s in meta["centre_slots"]))
        free = [c for c in LETTERS if c not in used]
        r1, r2 = rng.choice(free), rng.choice(free)
        out["KEEP_1"].append(with_query(t, (q[0], r2)))
        out["KEEP_2"].append(with_query(t, (r1, q[1])))
        out["NONE"].append(with_query(t, (r1, r2)))
    return out


def roles_of(t, meta):
    ids = [G2.row_ids(t, s)[2] for s in meta["centre_slots"]]
    h = meta["hub"]
    return h, next(i for i in ids if i != h and i[0] == h[0]), next(i for i in ids if i != h and i[1] == h[1])


def zs(m, toks):
    cap = {}
    hk = m.nf.register_forward_hook(lambda mod, i, o: cap.__setitem__("z", o[:, -1]))
    out = []
    with torch.no_grad():
        for i in range(0, len(toks), BS):
            m(torch.tensor([G2.ids(t) for t in toks[i:i + BS]]))
            out.append(cap["z"].clone())
    hk.remove()
    return torch.cat(out)


def fit_probe(z, y, n_cls):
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
    probe.eval()
    return probe


def letter_targets(toks, k):
    return torch.tensor([LETTERS.index(G2.query(t)[k]) for t in toks])


def m1(m, items, abl, fit_toks):
    toks = [e[0][0] for e in items]
    z0, zf = zs(m, toks), zs(m, fit_toks)
    out = {}
    for k in (0, 1):
        p = fit_probe(zf, letter_targets(fit_toks, k), len(LETTERS))
        with torch.no_grad():
            out[f"acc_q{k + 1}"] = float((p(z0).argmax(1) == letter_targets(toks, k)).float().mean())
            out[f"fit_acc_q{k + 1}"] = float((p(zf).argmax(1) == letter_targets(fit_toks, k)).float().mean())
    w1 = float((z0 - zs(m, abl["KEEP_2"])).pow(2).sum(1).mean())
    w2 = float((z0 - zs(m, abl["KEEP_1"])).pow(2).sum(1).mean())
    out |= {"w1": w1, "w2": w2, "rho": w1 / w2 if w2 else None}
    tri = [roles_of(e[0][0], e[1]) for e in items]
    zr = [zs(m, [with_query(t, r[j]) for t, r in zip(toks, tri)]) for j in range(3)]
    mu = z0.mean(0)
    u = torch.stack([F.normalize(v - mu, dim=1) for v in zr], 1)
    gram = u @ u.transpose(1, 2)
    det = torch.linalg.det(gram.double()).numpy()
    diff = (zr[0] - zr[2]).norm(dim=1)
    out |= {"det_gram_median": float(np.median(det)), "cos_H_P2_median": float(np.median(gram[:, 0, 2].numpy())),
            "cos_H_P1_median": float(np.median(gram[:, 0, 1].numpy())),
            "n_exact_H_P2": int((diff <= EXACT_REL * zr[0].norm(dim=1)).sum()), "n_items": len(items)}
    out["Z_HAS_L1"] = out["acc_q1"] >= Z_ACC_Q1 and out["acc_q2"] >= Z_ACC_Q2
    return out


# ------------------------------------------------------------------ M2 (stage0_fwd.row_probes method)
def row_data(rng, n):
    toks, pos = [], []
    while len(toks) < n:
        t = G2.example_v3(rng, "D3")[0]
        s = rng.choice(G2.BANDS["D3"])
        if t[s * 6] == "-":
            continue
        toks.append(t)
        pos.append(s * 6 + 4)          # target ID letter 2 (D); C = 6s+3, verb = 6s+2; actor ID 6s, 6s+1 not used
    return toks, pos


ROW_TGT = {"C": lambda t, p: G2.LET.index(t[p - 1]), "D": lambda t, p: G2.LET.index(t[p]), "verb": lambda t, p: G2.VERBS.index(t[p - 2])}


def m2(m, fit, test):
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
        for tn, fn in ROW_TGT.items():
            yf = torch.tensor([fn(t, p) for t, p in zip(*fit)])
            yt = torch.tensor([fn(t, p) for t, p in zip(*test)])
            probe = fit_probe(reps["fit"][rep], yf, 16 if tn != "verb" else len(G2.VERBS))
            with torch.no_grad():
                r[f"{rep}_{tn}"] = float((probe(reps["test"][rep]).argmax(1) == yt).float().mean())
    r["KEY_HAS_C"] = r["block1_input_C"] >= KEY_C
    return r


# ------------------------------------------------------------------ M3 (shift removal at inference)
def fwd_split(self, x, keep):
    B, L, D = x.shape
    prev = torch.cat([torch.zeros_like(x[:, :1]), x[:, :-1]], 1)
    a = self.qkv(x + self.shift(prev)).view(B, L, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
    b = self.qkv(x).view(B, L, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
    q, k, v = (a[0], b[1], b[2]) if keep == "q" else (b[0], a[1], a[2])
    return LM._attend(self, q, k, v, B, L, D)


def condition(m, arm, cond):
    """Context manager-like: apply, return a restore function."""
    atts = [b.attn for b in m.blocks]
    saved = [a.shift.weight.detach().clone() for a in atts]
    if cond.startswith("off_"):
        layers = {"off_all": (0, 1), "off_L0": (0,), "off_L1": (1,)}[cond]
        with torch.no_grad():
            for i in layers:
                atts[i].shift.weight.zero_()
    elif cond in ("q_only", "kv_only"):
        keep = "q" if cond == "q_only" else "kv"
        for a in atts:
            a.forward = types.MethodType(lambda self, x, keep=keep: fwd_split(self, x, keep), a)

    def restore():
        with torch.no_grad():
            for a, w in zip(atts, saved):
                a.shift.weight.copy_(w)
        for a in atts:
            a.forward = types.MethodType(LM.FWD[arm[5:]], a)
    return restore


def abl_letter2_only(r):
    return (0.45 <= (r["disc_H_P2"] or 0) <= 0.55) and (r["disc_H_P1"] or 0) >= 0.80 and r["min_q_C_m"]["point"] <= 0.10


def m3(m, arm, seed, far):
    conds = ["base", "off_all", "off_L0", "off_L1"] + (["q_only", "kv_only"] if arm == "shiftqkv" else [])
    out = {}
    for c in conds:
        restore = condition(m, arm, c) if c != "base" else (lambda: None)
        r = LH.evaluate(LH.model_fn(m), far, f"A0-{arm}{seed}-{c}")
        restore()
        keep = {k: r[k] for k in ("min_q_C_m", "C_m_by_query", "disc_H_P1", "disc_H_P2", "triple_perm_all6", "same_answer_3q", "acc_by_role")}
        keep["ABL_LETTER2_ONLY"] = abl_letter2_only(r)
        out[c] = keep
        print("M3", arm, seed, c, round(r["min_q_C_m"]["point"], 3), round(r["disc_H_P1"] or 0, 3), round(r["disc_H_P2"] or 0, 3), flush=True)
    return out


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise SystemExit("STOP: exists (run once)")
    t0 = time.time()
    card_sha = sha(HERE / "A0_CARD.md")
    head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dev = json.loads((HERE / "RESULTS_L1" / "L1_DEV_EVAL.json").read_text())["runs"]
    far_l1, _ = LE.items()
    # integrity check first (card): base on the 4 development shift models must equal L1_DEV_EVAL.json exactly
    integ = {}
    for arm, s in (("shiftqkv", 20), ("shiftqkv", 21), ("shiftq", 21), ("shiftq", 20)):
        m = LE.load(HERE / "RESULTS_L1" / f"L1_{arm}_s{s}.pt", arm, s)
        r = LH.evaluate(LH.model_fn(m), far_l1, f"A0-integrity-{arm}{s}")
        ref = dev[f"{arm}_s{s}"]["far"]
        same = r["min_q_C_m"]["point"] == ref["min_q_C_m"]["point"] and r["disc_H_P1"] == ref["disc_H_P1"] and r["disc_H_P2"] == ref["disc_H_P2"]
        integ[f"{arm}_s{s}"] = {"same": same, "now": [r["min_q_C_m"]["point"], r["disc_H_P1"], r["disc_H_P2"]],
                                "stored": [ref["min_q_C_m"]["point"], ref["disc_H_P1"], ref["disc_H_P2"]]}
        print("INTEGRITY", arm, s, same, flush=True)
    if not all(v["same"] for v in integ.values()):
        RES.mkdir(exist_ok=True)
        (RES / "A0_INTEGRITY_FAIL.json").write_text(json.dumps(integ, indent=1) + "\n")
        raise SystemExit("STOP: integrity check failed")
    items = diag_far()
    abl = ablations(items)
    rng = random.Random("MTv3d2l-probefit-D3")
    fit_toks = [G2.example_v3(rng, "D3")[0] for _ in range(N_FIT)]
    rows_fit = row_data(random.Random("MTv3d2l-L1-rowprobe-fit"), N_PROBE_FIT)
    rows_test = row_data(random.Random("MTv3d2l-L1-rowprobe-test"), N_PROBE_TEST)
    res = {"card": "GEN4/A0_CARD.md", "card_sha256": card_sha, "git_head": head, "code_sha256": sha(Path(__file__)),
           "torch": torch.__version__, "threads": torch.get_num_threads(), "integrity": integ, "n_m1_far_items": len(items),
           "checkpoints": {}, "probes": {}, "removal": {}}
    for grp, arm, s, d in CKPTS:
        p = HERE / d / f"L1_{arm}_s{s}.pt"
        key = f"{arm}_s{s}"
        res["checkpoints"][key] = {"group": grp, "path": f"GEN4/{d}/{p.name}", "sha256": sha(p)}
        m = LE.load(p, arm, s)
        res["probes"][key] = {"M1_z": m1(m, items, abl, fit_toks), "M2_rowkey": m2(m, rows_fit, rows_test)}
        z, rk = res["probes"][key]["M1_z"], res["probes"][key]["M2_rowkey"]
        print("PROBE", key, round(z["acc_q1"], 3), round(z["acc_q2"], 3), round(z["cos_H_P2_median"], 5), round(rk["block1_input_C"], 3), round(time.time() - t0), flush=True)
        if arm != "tg":
            res["removal"][key] = m3(m, arm, s, far_l1)
    passing = [f"{a}_s{s}" for g, a, s, _ in CKPTS if g == "pass"]
    n_z = sum(res["probes"][k]["M1_z"]["Z_HAS_L1"] for k in passing)
    n_c = sum(res["probes"][k]["M2_rowkey"]["KEY_HAS_C"] for k in passing)
    n_both = sum(res["probes"][k]["M1_z"]["Z_HAS_L1"] and res["probes"][k]["M2_rowkey"]["KEY_HAS_C"] for k in passing)
    n_abl = sum(res["removal"][k]["off_all"]["ABL_LETTER2_ONLY"] for k in passing)
    n_keep = sum(res["removal"][k]["off_all"]["min_q_C_m"]["point"] >= 0.80 for k in passing)
    against = (len(passing) - n_z) >= 2 or n_keep >= 2
    consistent = n_both >= 5 and n_abl >= 5
    res["rule"] = {"passing": passing, "n_Z_HAS_L1": n_z, "n_KEY_HAS_C": n_c, "n_Z_and_KEY": n_both, "n_off_all_LETTER2_ONLY": n_abl,
                   "n_off_all_minq_ge_0.80": n_keep,
                   "label": "A0_AGAINST_M1" if against else ("A0_CONSISTENT_M1" if consistent else "A0_MIXED")}
    res["seconds"] = round(time.time() - t0)
    RES.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("LABEL", res["rule"], res["seconds"], flush=True)


if __name__ == "__main__":
    main()
