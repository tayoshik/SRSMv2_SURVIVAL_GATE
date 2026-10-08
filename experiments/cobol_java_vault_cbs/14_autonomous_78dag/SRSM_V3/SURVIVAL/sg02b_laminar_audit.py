#!/usr/bin/env python3
"""SG02b — Is the RegularityMonitor output behaviourally live in frozen S*? (diagnostic)

For every VALIDATION example within MAX_LEN (no labels read), per layer: fraction of
laminar tokens, max Q, eps_star margin. Then: decision logits of the unmodified S*
vs S* with is_laminar forced all-True (bitwise comparison), and latency of both.
Writes SG02B_LAMINAR_AUDIT.json.
"""
from __future__ import annotations

import json
import sys
import time

from sg02_sg03_profile import HERE, load, torch  # noqa: E402  (process-local GIT_DIR + import binding)

ROLE = "S_star"


def main():
    ent, model, cfg, tok, _ = load(ROLE)
    import h_dom22_common as c
    from n29_safe01_train import MAX_LEN
    recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
    val = [r for r in recs if r.get("split") == "validation" and len(r["rendered_input"]) <= MAX_LEN]
    blocks = model.structured.model.blocks
    regs = [b.attention.regularity for b in blocks]
    weights = [{"w_geom": float(r.w_geom), "w_freq": float(r.w_freq), "eps_star": float(r.eps_star)} for r in regs]
    buf0 = [{k: v.clone() for k, v in r.state_dict().items()} for r in regs]

    captured = {}

    def hook(i):
        def f(mod, inp, out):
            q, lam, _ = out
            captured[i] = (float(q.max()), float(lam.float().mean()), int((~lam).sum()))
        return f
    hs = [r.register_forward_hook(hook(i)) for i, r in enumerate(regs)]

    per_layer = [{"min_frac_laminar": 1.0, "max_q": float("-inf"), "non_laminar_tokens": 0} for _ in regs]
    t_orig = t_forced = 0.0
    identical = 0
    max_abs = 0.0
    n_tokens = 0
    for r in val:
        ids = tok.encode(r["rendered_input"])
        n_tokens += len(ids)
        x = torch.tensor([ids])
        with torch.no_grad():
            t0 = time.perf_counter()
            a, _ = model(x, len(ids) - 1)
            t_orig += time.perf_counter() - t0
        for i, (mq, fl, nl) in captured.items():
            L = per_layer[i]
            L["min_frac_laminar"] = min(L["min_frac_laminar"], fl)
            L["max_q"] = max(L["max_q"], mq)
            L["non_laminar_tokens"] += nl
        # forced all-laminar variant (bypasses the FFT regularity computation entirely)
        saved = [rg.forward for rg in regs]
        for rg in regs:
            def forced(h, _rg=rg):
                B, T, _ = h.shape
                return h.new_zeros(B, T), torch.ones(B, T, dtype=torch.bool), None
            rg.forward = forced
        for h_ in hs:
            pass
        with torch.no_grad():
            t0 = time.perf_counter()
            b, _ = model(x, len(ids) - 1)
            t_forced += time.perf_counter() - t0
        for rg, s in zip(regs, saved):
            rg.forward = s
        d = float((a["safety_logits"] - b["safety_logits"]).abs().max())
        max_abs = max(max_abs, d)
        identical += int(torch.equal(a["safety_logits"], b["safety_logits"]))
    for h_ in hs:
        h_.remove()
    buf_changed = [any(not torch.equal(buf0[i][k], v) for k, v in r.state_dict().items()) for i, r in enumerate(regs)]
    for i, L in enumerate(per_layer):
        L.update(weights[i])
        L["eps_margin"] = L["eps_star"] - L["max_q"]
    out = {"artifact": "SG02B_LAMINAR_AUDIT", "role": ROLE, "cell": ent["cell_id"], "n_examples": len(val),
           "n_tokens": n_tokens, "split": "validation (within MAX_LEN), no labels read", "per_layer": per_layer,
           "forced_all_laminar": {"decision_logits_bitwise_identical": f"{identical}/{len(val)}",
                                  "max_abs_logit_diff": max_abs},
           "latency_total_s": {"original": t_orig, "forced_all_laminar": t_forced, "speedup": t_orig / t_forced},
           "inference_mutates_regularity_buffers": buf_changed}
    (HERE / "SG02B_LAMINAR_AUDIT.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("per_layer", "forced_all_laminar", "latency_total_s",
                                          "inference_mutates_regularity_buffers")}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
