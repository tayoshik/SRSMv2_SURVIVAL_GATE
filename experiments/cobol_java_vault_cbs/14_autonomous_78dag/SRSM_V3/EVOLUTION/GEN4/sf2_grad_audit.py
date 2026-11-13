#!/usr/bin/env python3
"""SF2 structural audit, item 4 (GEN4/SF2_STRUCT_AUDIT.md): main-loss vs aux-loss gradient breakdown. Descriptive only; it does
not enter any branch rule (the branch was fixed from the code reading before this ran). No training, no optimiser step.
Per run (the 6 SF2P development checkpoints, and the step-0 builds of B / a / b for seeds 40 and 41): 8 fixed batches of 16 from
that seed's training set (RNG 'SF2-grad-audit-<seed>'), eval mode (no dropout), unclipped gradients of main_loss and
LAMBDA * aux_loss taken separately; per parameter group the L2 norm of each, their ratio and their cosine.
Usage (WSL venv): python sf2_grad_audit.py -> RESULTS_SF2P/SF2_GRAD_AUDIT.json (refuses overwrite)"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2p_train as ST  # noqa: E402  (first: sets the GEN3 / SF2 import paths)
import mt_subj_v3d2l as G2  # noqa: E402
import s1_train as T1  # noqa: E402
from ld_h6064 import LAMBDA  # noqa: E402

OUT = HERE / "RESULTS_SF2P"
SEEDS, CONDS = [40, 41], ["B", "a", "b"]
N_BATCH, BS = 8, 16
GROUPS = {"salience": ("attn.salience.",), "far_gate": ("attn.far_gate",), "sel_u": ("attn.sel_u.",), "sel_v": ("attn.sel_v.",),
          "shift": ("attn.shift.",), "qkv": ("attn.q_proj.", "attn.k_proj.", "attn.v_proj."), "mix": ("attn.mix",)}


def flat(model, layer, keys):
    g = [p.grad.reshape(-1) for n, p in model.named_parameters()
         if n.startswith(f"blocks.{layer}.") and any(k in n for k in keys) and p.grad is not None]
    return torch.cat(g) if g else None


def grads(model, head, batches):
    """Summed over batches: per (layer, group) gradient vectors of main and LAMBDA * aux."""
    cap = {}
    hk = model.nf.register_forward_hook(lambda m, i, o: cap.__setitem__("z", o[:, -1]))
    acc = {}
    for which in ("main", "aux"):
        model.zero_grad(); head.zero_grad()
        for exs in batches:
            x = torch.tensor([G2.ids(e[0][0]) for e in exs])
            logits = model(x)
            if which == "main":
                loss = F.cross_entropy(logits, torch.tensor([e[0][1] for e in exs]))
            else:
                loss = LAMBDA * F.cross_entropy(head(cap["z"]), torch.tensor([e[0][2] for e in exs]))
            loss.backward()
        for l in range(len(model.blocks)):
            for gname, keys in GROUPS.items():
                v = flat(model, l, keys)
                if v is not None:
                    acc[(l, gname, which)] = v.clone()
    hk.remove()
    res = {}
    for (l, gname, which), v in acc.items():
        if which != "main":
            continue
        a = acc.get((l, gname, "aux"))
        nm, na = float(v.norm()), (float(a.norm()) if a is not None else 0.0)
        cos = float(F.cosine_similarity(v, a, dim=0)) if a is not None and nm > 0 and na > 0 else None
        res.setdefault(f"l{l}", {})[gname] = {"main": nm, "aux": na, "aux_over_main": (na / nm if nm > 0 else None), "cos": cos}
    return res


def main():
    torch.set_num_threads(2)
    p = OUT / "SF2_GRAD_AUDIT.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    res = {"audit": "GEN4/SF2_STRUCT_AUDIT.md item 4", "lambda": LAMBDA, "n_batch": N_BATCH, "bs": BS, "runs": {}}
    for s in SEEDS:
        train = T1.make_train(s)
        rng = random.Random(f"SF2-grad-audit-{s}")
        batches = [rng.sample(train, BS) for _ in range(N_BATCH)]
        for c in CONDS:
            model, head = ST.build(c, s)
            res["runs"][f"{c}_s{s}_init"] = grads(model.eval(), head, batches)
            st = torch.load(OUT / f"SF2P_{ST.NAME[c]}_s{s}.pt", map_location="cpu", weights_only=False)
            assert st["cond"] == c and st["seed"] == s
            model.load_state_dict(st["state"]); head.load_state_dict(st["aux_head"])
            res["runs"][f"{c}_s{s}_48k"] = grads(model.eval(), head, batches)
            print("RUN", c, s, flush=True)
    p.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
