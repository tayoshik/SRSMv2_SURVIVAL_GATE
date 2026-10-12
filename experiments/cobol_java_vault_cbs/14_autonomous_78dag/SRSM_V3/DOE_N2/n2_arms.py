#!/usr/bin/env python3
"""DOE-N2 arm construction.
  TG*            mechanism arms: the T_GLOBAL model (NICHE construction, seed 20261008) with every block
                 attention replaced by MechAttention loaded from T_GLOBAL's weights (strict=False), so
                 each arm starts at exactly T_GLOBAL's function.
  T_GLOBAL_PM    T_GLOBAL with the FFN width d_ff increased so that the parameter count matches SF2
                 (the closest integer d_ff; the residual difference is reported).
  SF2, S_STAR, T_GLOBAL, T_LOCAL  exactly the ARH constructions.
Usage (report): python n2_arms.py [VOCAB_SIZE]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ARH"))
sys.path.insert(0, str(HERE))
import arh_run as A  # noqa: E402
from n2_mech_attention import FLAGS, MechAttention, design  # noqa: E402

N, torch = A.N, A.torch
MECH_ARMS = {a["arm"]: {f: a[f] for f in FLAGS} for a in design()}


def n_params(m):
    return sum(p.numel() for p in m.parameters())


def make_pm(vocab):
    import config_presets as CP  # the shared preset module used by build_model
    target = n_params(A.make("SF2", vocab)[0])
    base_model = A.make("T_GLOBAL", vocab)[0]
    base = n_params(base_model)
    blocks = len(base_model.structured.model.blocks)
    d_model = base_model.structured.model.blocks[0].attention.d_model
    orig_tiny = CP.SRSMConfigPresets.tiny
    d_ff0 = orig_tiny().d_ff
    d_ff = d_ff0 + round((target - base) / (blocks * (2 * d_model + 1)))

    def tiny():
        c = orig_tiny()
        c.d_ff = d_ff
        return c
    CP.SRSMConfigPresets.tiny = staticmethod(tiny)
    try:
        model = A.make("T_GLOBAL", vocab)[0]
    finally:
        CP.SRSMConfigPresets.tiny = orig_tiny
    return model, {"d_ff": d_ff, "d_ff_base": d_ff0, "params": n_params(model), "sf2_params": target, "t_global_params": base}


def make(arm, vocab):
    if arm == "T_GLOBAL_PM":
        return make_pm(vocab)[0]
    if arm in MECH_ARMS and arm != "TG":
        model = A.make("T_GLOBAL", vocab)[0]
        for b in model.structured.model.blocks:
            old = b.attention
            new = MechAttention(old.d_model, old.n_heads, old.window_size, dropout=old.attn_dropout.p, **MECH_ARMS[arm])
            new.load_state_dict(old.state_dict(), strict=False)
            b.attention = new
        return model
    return A.make("T_GLOBAL" if arm == "TG" else arm, vocab)[0]


if __name__ == "__main__":
    vocab = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    rep = {a: n_params(make(a, vocab)) for a in ("S_STAR", "SF2", "T_LOCAL", "T_GLOBAL", *MECH_ARMS)}
    _, pm = make_pm(vocab)
    rep["T_GLOBAL_PM"] = pm
    x = torch.randint(0, vocab, (1, 50))
    tg, arm = make("T_GLOBAL", vocab), make("TG+M1+M2+M3+M4", vocab)
    tg.eval(); arm.eval()
    with torch.no_grad():
        d = float((tg(x, 49)[0]["safety_logits"] - arm(x, 49)[0]["safety_logits"]).abs().max())
    rep["full_model_init_equivalence_TG_vs_TG+M1+M2+M3+M4"] = d
    print(json.dumps(rep, indent=1))
