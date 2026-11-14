#!/usr/bin/env python3
"""SF2 C1 development evaluation (GEN4/SF2_C1_CARD.md sections 3-4) and descriptive diagnostics (GEN4/SF2_C1_DIAG_CARD.md).
Fail-closed: nothing is computed or written unless the marker C1_FROZEN exists, every expected run is complete (final file with
cond c1, its seed and 48,000 steps, and a 'done' line with 48,000 steps in run.log), and the output directory has no
case-insensitive file-name collision. The manifest (sha256 of every final file) is written into the result.
Primary: L1 addendum-A statistics on new items RNG 'MTv3d2l-SF2C1-dev-eval' (1,000 far, 500 near); FAR_PASS per seed; k / 2;
label PASS_TO_CONFIRM if k >= 1, else NONE_CLOSE. Descriptive (after the primary is fixed): selection at 182 (sf2_diag.selection),
total far mass at 182, oracle / sham forced selection on far items (h95_diag item positions), sealed-log summary.
Usage (WSL venv): python sf2c1_eval.py OUTDIR -> OUTDIR/SF2C1_DEV_EVAL.json (refuses overwrite)"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sf2c1_train as CT  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402
import sf2_diag as SD  # noqa: E402

SEEDS = [40, 41]
N_DIAG = 300


def items(name, n_far=1000, n_near=500):
    rng = random.Random(name)
    far, near = [], []
    while len(far) < n_far or len(near) < n_near:
        ex, meta = G2.example_v3(rng, "D3", with_meta=True)
        b, cap = (far, n_far) if ex[3] else (near, n_near)
        if len(b) < cap:
            b.append((ex, meta))
    return far, near


def gate(out):
    """Fail-closed opening rule. Returns the manifest or raises SystemExit without writing anything."""
    if not (out / "C1_FROZEN").exists():
        raise SystemExit("STOP: C1 cards not frozen (marker missing)")
    names = [f.name for f in out.iterdir()]
    low = [n.lower() for n in names]
    if len(set(low)) != len(low):
        raise SystemExit("STOP: case-insensitive file-name collision in " + str(out))
    tags = [f"SF2C1_s{s}" for s in SEEDS]
    if len({t.lower() for t in tags}) != len(tags):
        raise SystemExit("STOP: expected tags collide")
    done = [json.loads(l) for l in (out / "run.log").read_text().splitlines() if '"done"' in l]
    man = {}
    for s, t in zip(SEEDS, tags):
        f = out / f"{t}.pt"
        if not f.exists():
            raise SystemExit(f"STOP: missing {f.name}")
        st = torch.load(f, map_location="cpu", weights_only=False)
        if not (st["cond"] == CT.COND and st["seed"] == s and st["steps"] == 48000):
            raise SystemExit(f"STOP: manifest mismatch {f.name}")
        if not any(d["tag"] == t and d["steps"] == 48000 for d in done):
            raise SystemExit(f"STOP: no done line for {t}")
        man[t] = hashlib.sha256(f.read_bytes()).hexdigest()
    return man


def far_mass(model, ctxs, n=N_DIAG):
    """Total |w| at 182 on selected far keys (mean over heads), per layer."""
    res = {l: 0.0 for l in range(len(model.blocks))}
    cap = {}
    for l, b in enumerate(model.blocks):
        orig = b.attn.normalize

        def norm(scores, mask, far=None, orig=orig, l=l):
            w = orig(scores, mask, far)
            cap[l] = (w[:, :, -1].abs() * far[:, :, -1].float()).sum(-1).mean(1) if far is not None else torch.zeros(1)
            return w
        b.attn.normalize = norm
    with torch.no_grad():
        for c in ctxs[:n]:
            model(torch.tensor([G2.ids(c["toks"])]))
            for l in res:
                res[l] += float(cap[l][0])
    for b in model.blocks:
        del b.attn.normalize
    return {f"l{l}": v / min(n, len(ctxs)) for l, v in res.items()}


def forced_acc(model, its, key):
    """Accuracy on the item's own query with the positions it[key] (verb and target tokens: 'oracle' = the 3 centre rows,
    'sham' = 3 fixed non-centre event rows; None = no forcing) forced into the far selection at every block."""
    ok = 0
    with torch.no_grad():
        for k in range(0, len(its), 50):
            ch = its[k:k + 50]
            fm = None
            if key is not None:
                fm = torch.zeros(len(ch), G2.T, dtype=torch.bool)
                for b, it in enumerate(ch):
                    fm[b, it[key]] = True
            for blk in model.blocks:
                blk.attn.force = fm
            lg = model(torch.tensor([G2.ids(it["toks"]) for it in ch]))
            ok += int((lg.argmax(-1) == torch.tensor([it["y"] for it in ch])).sum())
    for blk in model.blocks:
        blk.attn.force = None
    return ok / len(its)


def sealed(out, tag):
    rec = [json.loads(l) for l in (out / "sealed" / f"{tag}.jsonl").read_text().splitlines()]
    main = {r["step"]: r["main"] for r in rec}
    m = lambda a, b: sum(v for s, v in main.items() if a <= s <= b) / max(1, sum(1 for s in main if a <= s <= b))  # noqa: E731
    return {"main_mean_21k_24k": m(21000, 24000), "main_mean_45k_48k": m(45000, 48000), "main_mean_37k_40k": m(37000, 40000)}


def main():
    torch.set_num_threads(2)
    out = HERE / sys.argv[1]
    man = gate(out)
    p = out / "SF2C1_DEV_EVAL.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    rf, rn = items("MTv3d2l-SF2C1-dev-eval")
    far, near = X.items(rf), X.items(rn)
    res, t0 = {"card": "GEN4/SF2_C1_CARD.md", "manifest_sha256": man, "runs": {}}, time.time()
    models = {}
    for s in SEEDS:
        m = CT.load(out / f"SF2C1_s{s}.pt", s)
        models[s] = m
        fn = LH.model_fn(m)
        r = {"far": CA.one(fn, far, f"sf2c1-far-{s}"), "near": CA.one(fn, near, f"sf2c1-near-{s}")}
        r["checks"] = CA.far_checks(r["far"])
        r["NEAR_COLLAPSE"] = r["near"]["min_q_C_m"]["lo"] < CA.NEAR_COLLAPSE
        res["runs"][f"s{s}"] = r
        print("RUN", s, r["checks"], round(r["far"]["min_q_C_m"]["point"], 3), round(time.time() - t0), flush=True)
    k = sum(res["runs"][f"s{s}"]["checks"]["FAR_PASS"] for s in SEEDS)
    res["k"] = k
    res["dev_label"] = "PASS_TO_CONFIRM" if k >= 1 else "NONE_CLOSE"
    print("DEV", res["dev_label"], k, flush=True)
    # descriptive diagnostics (SF2_C1_DIAG_CARD.md); they cannot change the label above
    df, dn = items("MTv3d2l-SF2P-diag")
    cf, cn = SD.ctx_dicts(df, True), SD.ctx_dicts(dn, False)
    fi = X.items(df)
    desc = {}
    for s, m in models.items():
        desc[f"s{s}"] = {"selection_far": SD.selection(m, cf), "selection_near": SD.selection(m, cn),
                         "far_mass_total_182": far_mass(m, cf), "near_far_mass_total_182": far_mass(m, cn),
                         "forced_far_acc": {kk: forced_acc(m, fi[:N_DIAG], kk if kk != "actual" else None)
                                            for kk in ("actual", "oracle", "sham")},
                         "sealed": sealed(out, f"SF2C1_s{s}")}
        print("DESC", s, json.dumps(desc[f"s{s}"]["far_mass_total_182"]), desc[f"s{s}"]["forced_far_acc"], flush=True)
    res["descriptive"] = desc
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
