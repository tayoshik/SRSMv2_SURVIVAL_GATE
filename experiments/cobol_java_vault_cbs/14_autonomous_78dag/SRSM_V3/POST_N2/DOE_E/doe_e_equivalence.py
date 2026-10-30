#!/usr/bin/env python3
"""DOE-E equivalence gate (PREREGISTRATION.md §2): SF2_EFFICIENT vs the dense reference SF2. Run once.
Reference: frozen N2 checkpoint DOE_N2/RESULTS/N2_SF2_s20262003.pt (N2 vocabulary) + a random-weight layer.
Diagnostic set: the first 400 items of DOE_N2/DATA/N2_train.jsonl in file order (training data; no TEST / FAM5).
Writes EQUIVALENCE_GATE.json (refuses to overwrite). Usage: python doe_e_equivalence.py [--threads N]
"""
import copy
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "DOE_N2"))
sys.path.insert(0, str(HERE))
import doe_n2_run as R  # noqa: E402  (frozen N2 harness: vocab, model construction, score())
from sf2_efficient import SF2Attention, SF2EfficientAttention  # noqa: E402
from n29_safe01_train import training_step  # noqa: E402  (frozen N2 training loss; importable via the harness path)

torch = R.torch
CKPT = ROOT / "DOE_N2" / "RESULTS" / "N2_SF2_s20262003.pt"
SEED = 20262003
N_DIAG, N_SEL, N_GRAD = 400, 20, 4
G1_T = (5, 16, 17, 33, 64, 65, 100, 300, 1000, 1500)


def blocks(m):
    return m.structured.model.blocks


def efficient_copy(model):
    m = copy.deepcopy(model)
    for b in blocks(m):
        b.attention = SF2EfficientAttention.from_dense(b.attention)
    m.eval()
    return m


def attn_inputs(model, ids):
    """Hidden states entering every attention layer (forward pre-hooks)."""
    hs, hooks = [], [b.attention.register_forward_pre_hook(lambda mod, a: hs.append(a[0].detach())) for b in blocks(model)]
    with torch.no_grad():
        model(torch.tensor([ids]), len(ids) - 1)
    for h in hooks:
        h.remove()
    return hs


def rel(d, ref):
    return d / max(1.0, ref)


def g1(dense_model, tok, diag):
    out, worst = [], 0.0
    torch.manual_seed(20263202)
    d = SF2Attention(256, 4, window=16, topk=16, dropout=0.1)
    with torch.no_grad():   # non-trivial far / signed / state paths
        d.far_gate.fill_(0.5); d.mix.fill_(-0.5); d.m_proj.weight.normal_(0, 0.02); d.salience.weight.normal_(0, 0.5)
    d.eval()
    e = SF2EfficientAttention.from_dense(d).eval()
    for T in G1_T:
        h = torch.randn(1, T, 256)
        with torch.no_grad():
            a, b = d(h)[0], e(h)[0]
        r = rel(float((a - b).abs().max()), float(a.abs().max()))
        worst = max(worst, r); out.append({"layer": "random", "T": T, "rel_max_abs_diff": r})
    ids = tok.encode(diag[0]["rendered_input"])
    for T in G1_T:
        if T > len(ids):
            continue
        for li, h in enumerate(attn_inputs(dense_model, ids[:T])):
            da = blocks(dense_model)[li].attention
            ea = SF2EfficientAttention.from_dense(da).eval()
            with torch.no_grad():
                a, b = da(h)[0], ea(h)[0]
            r = rel(float((a - b).abs().max()), float(a.abs().max()))
            worst = max(worst, r); out.append({"layer": li, "T": T, "rel_max_abs_diff": r})
    return {"pass": worst <= 1e-4, "worst_rel_max_abs_diff": worst, "rows": out}


def g2(eff_model, tok, diag):
    worst, rows = 0.0, []
    for ex in diag[:3]:
        ids = tok.encode(ex["rendered_input"])
        T = len(ids)
        with torch.no_grad():
            base = eff_model(torch.tensor([ids]), T - 1)[0]["hidden_states"]
        for p in (T // 4, T // 2, 3 * T // 4):
            alt = ids[:p] + [(i + 7) % tok.vocab_size for i in ids[p:]]
            with torch.no_grad():
                hs = eff_model(torch.tensor([alt]), T - 1)[0]["hidden_states"]
            d = float((hs[:, :p] - base[:, :p]).abs().max())
            worst = max(worst, d); rows.append({"T": T, "p": p, "max_abs_diff_before_p": d})
    return {"pass": worst <= 1e-6, "worst_max_abs_diff": worst, "rows": rows}


def g3(dense_model, tok, diag):
    same = total = 0
    for ex in diag[:N_SEL]:
        ids = tok.encode(ex["rendered_input"])
        for li, h in enumerate(attn_inputs(dense_model, ids)):
            da = blocks(dense_model)[li].attention
            ea = SF2EfficientAttention.from_dense(da).eval()
            with torch.no_grad():
                lam = da.laminar(h)[0] if da.flags["stream_regularity"] else None
                sel = da.allowed_mask(h, lam)[2][0, 0]                      # dense [T, T] selected far
                idx, ok = ea.selected_far(h)
            T = h.shape[1]
            eff = torch.zeros(T, T, dtype=torch.bool)
            r, c = ok[0].nonzero(as_tuple=True)
            eff[r, idx[0][r, c]] = True
            same += int((eff == sel).all(-1).sum()); total += T
    share = same / total
    return {"pass": share >= 0.999, "identical_row_share": share, "rows": total}


class _NoStep:
    def __init__(self, m):
        self.m = m

    def zero_grad(self):
        self.m.zero_grad(set_to_none=True)

    def step(self):
        pass


def grads(m, tok, ex, dtype):
    torch.set_default_dtype(dtype)
    try:
        training_step(m, _NoStep(m), tok, ex)
    finally:
        torch.set_default_dtype(torch.float32)
    return {k: p.grad.detach().clone().double() for k, p in m.named_parameters() if p.grad is not None}


def g4(dense_model, eff_model, tok, diag):
    """Amendment E-A1 (PREREGISTRATION §2): reference = dense SF2 in float64.
    G4a semantics: efficient float64 vs dense float64, rel L2 <= 1e-6 per tensor.
    G4b numerics: efficient float32 error vs the float64 reference <= max(1e-3, dense float32 error) per tensor."""
    d64, e64 = copy.deepcopy(dense_model).double(), copy.deepcopy(eff_model).double()
    finite, w_sem, w_num, n, rows = True, 0.0, 0.0, 0, []
    for ex in diag[:N_GRAD]:
        g = {"d32": grads(dense_model, tok, ex, torch.float32), "e32": grads(eff_model, tok, ex, torch.float32),
             "d64": grads(d64, tok, ex, torch.float64), "e64": grads(e64, tok, ex, torch.float64)}
        for k, ref in g["d64"].items():
            vals = [g[s].get(k) for s in ("d32", "e32", "e64")]
            finite &= all(v is not None and bool(torch.isfinite(v).all()) for v in vals)
            if any(v is None for v in vals) or float(ref.norm()) <= 1e-8:
                continue
            err = [float((v - ref).norm() / ref.norm()) for v in vals]       # d32, e32, e64
            w_sem = max(w_sem, err[2]); n += 1
            w_num = max(w_num, err[1] / max(1e-3, err[0]))
            rows.append({"tensor": k, "dense32_err": err[0], "eff32_err": err[1], "eff64_vs_dense64": err[2]})
    rows = sorted(rows, key=lambda r: -r["eff32_err"])[:10]
    return {"pass": finite and w_sem <= 1e-6 and w_num <= 1.0, "all_finite": finite,
            "worst_eff64_vs_dense64": w_sem, "worst_eff32_err_over_max(1e-3,dense32_err)": w_num,
            "tensors_compared": n, "rows": rows}


def g5(dense_model, eff_model, tok, diag):
    agree, worst = 0, 0.0
    for ex in diag:
        a, b = R.score(dense_model, tok, ex), R.score(eff_model, tok, ex)
        agree += a["pred"] == b["pred"]
        worst = max(worst, abs(a["p_yes"] - b["p_yes"]))
    share = agree / len(diag)
    return {"pass": share >= 0.999 and worst <= 1e-4, "n": len(diag), "agree": agree, "agree_share": share,
            "max_abs_diff_p_yes": worst}


def main():
    global N_DIAG, N_SEL, N_GRAD
    smoke = "--smoke" in sys.argv                                   # code check only: tiny sizes, writes nothing
    if smoke:
        N_DIAG, N_SEL, N_GRAD = 3, 1, 1
    out = HERE / "EQUIVALENCE_GATE.json"
    if out.exists() and not smoke:
        raise SystemExit("STOP: EQUIVALENCE_GATE.json exists (runs once)")
    data = ROOT / "DOE_N2" / "DATA"
    R.N.SEED = SEED
    tr, _ = R.rows_of("train", data)
    tok = R.N.build_vocab([e["rendered_input"] for e in tr])
    dense = R.make("SF2", tok.vocab_size)
    R.load_ckpt(dense, CKPT, f"SF2_s{SEED}")                                # eval(), 1 thread
    threads = int(sys.argv[sys.argv.index("--threads") + 1]) if "--threads" in sys.argv else 2
    torch.set_num_threads(threads)
    eff = efficient_copy(dense)
    diag = tr[:N_DIAG]
    t0 = time.time()
    res = {}
    for name, fn in (("G1_short_context_output", lambda: g1(dense, tok, diag)),
                     ("G2_causality", lambda: g2(eff, tok, diag)),
                     ("G3_selected_event", lambda: g3(dense, tok, diag)),
                     ("G4_gradient_sanity", lambda: g4(dense, eff, tok, diag)),
                     ("G5_decision_equivalence", lambda: g5(dense, eff, tok, diag))):
        res[name] = fn()
        print(name, json.dumps({k: v for k, v in res[name].items() if k != "rows"}), flush=True)
    J = {"artifact": "DOE_E_EQUIVALENCE_GATE", "checkpoint": str(CKPT.relative_to(ROOT)),
         "checkpoint_sha256": R.sha(CKPT), "diagnostic_set": f"DOE_N2/DATA/N2_train.jsonl first {N_DIAG} items",
         "threads": threads, "seconds": round(time.time() - t0, 1), **res,
         "verdict": "PASS" if all(r["pass"] for r in res.values()) else "ARCHITECTURE_CHANGE"}
    if not smoke:
        out.write_text(json.dumps(J, indent=1) + "\n")
    print("VERDICT", J["verdict"])


if __name__ == "__main__":
    main()
