#!/usr/bin/env python3
"""SF2 C1 closing audit (GEN4/SF2_C1_CLOSE_AUDIT_CARD.md). Forward / backward passes on saved models only: no training, no optimiser
step. Descriptive: nothing here changes RL-062 (NOT_CONFIRMED). Items, in the card's order:
 A1 re-evaluation of the confirmation far primary (s50-53) vs SF2C1_CONFIRM_EVAL.json; environment and frozen-code sha256
 A3 generator placement of H / P1 / P2 on the confirmation and dev far items; E0 battery (frozen TH) on dev s40 / s41
 A4 per-model breakdown of far correctness by queried role, permutation index and queried slot (own primary far set)
 A5 selection at 182 (sf2_diag.selection) at step 0 and 48k, far / near; total far mass at 182 in far and near contexts
 A6 main vs LAMBDA * aux gradient norms and cosines per group at step 0 and 48k
 A7 sealed main / aux loss windows
Usage (WSL venv): python sf2c1_close_audit.py -> RESULTS_SF2C1_CONF/SF2C1_CLOSE_AUDIT.json (refuses overwrite)"""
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
import sf2c1_train as CT  # noqa: E402  (first: sets the GEN3 / SF2 import paths)
import sf2c1_eval as EV  # noqa: E402
import mt_subj_v3d2l as G2  # noqa: E402
import h95_diag as X  # noqa: E402
import h98_metrics as M  # noqa: E402
import l1_harness as LH  # noqa: E402
import l1_confirm_eval_a as CA  # noqa: E402
import e0_battery as E  # noqa: E402
import sf2_diag as SD  # noqa: E402
import sf2_grad_audit as GA  # noqa: E402
import s1_train as T1  # noqa: E402

DEV, CONF = HERE / "RESULTS_SF2C1", HERE / "RESULTS_SF2C1_CONF"
RUNS = {40: DEV, 41: DEV, 50: CONF, 51: CONF, 52: CONF, 53: CONF}
FROZEN = ["../../SF2/srsm_sf2_c1.py", "sf2c1_train.py", "sf2c1_eval.py", "sf2c1_confirm_eval.py", "e0_battery.py"]
GA.GROUPS = {"salience": ("attn.salience.",), "shift": ("attn.shift.",), "qkv": ("attn.q_proj.", "attn.k_proj.", "attn.v_proj.")}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(s):
    st = torch.load(RUNS[s] / f"SF2C1_s{s}.pt", map_location="cpu", weights_only=False)
    assert st["cond"] == CT.COND and st["seed"] == s and st["steps"] == 48000
    m, head = CT.build(s)
    m.load_state_dict(st["state"]); head.load_state_dict(st["aux_head"])
    return m.eval(), head.eval()


def placement(raw):
    """Centre slots per far item: all inside the D3 band? order of H / P1 / P2 within the band (rank of each role)."""
    inside, rank = 0, {r: [0, 0, 0] for r in E.ROLES}
    for c in SD.ctx_dicts(raw, True):
        sl = sorted(c["slot"].values())
        inside += all(s in G2.BANDS["D3"] for s in sl)
        for r in E.ROLES:
            rank[r][sl.index(c["slot"][r])] += 1
    return {"n": len(raw), "all_in_band": inside, "role_rank_counts": rank}


def breakdown(model, its):
    """Share of (context, query, permutation) cases answered with the queried row's verb, split three ways."""
    rows, out, flat, meta = M.per_context(LH.model_fn(model), its)
    by_q, by_j, by_slot, by_rank = {}, {}, {}, {}

    def add(d, k, ok):
        a = d.setdefault(str(k), [0, 0]); a[0] += ok; a[1] += 1
    for i, it in enumerate(its):
        rs = meta[i * 6]
        order = sorted(rs.values())
        for q in E.ROLES:
            for j in range(6):
                k = i * 6 + j
                v = flat[k]
                ok = int(int(out[q][k].argmax()) == G2.LABELS.index(v["toks"][rs[q] * 6 + 2]))
                add(by_q, q, ok); add(by_j, j, ok); add(by_slot, rs[q], ok); add(by_rank, order.index(rs[q]), ok)
    fr = lambda d: {k: round(a[0] / a[1], 4) for k, a in sorted(d.items())}  # noqa: E731
    ctx_all = sum(1 for i in range(len(its)) if all(r["cnt"][r["q"]] == 6 for r in rows[i * 3:i * 3 + 3]))
    return {"by_query": fr(by_q), "by_perm": fr(by_j), "by_slot": fr(by_slot), "by_slot_rank": fr(by_rank),
            "contexts_all_correct": ctx_all / len(its)}


def sealed(s):
    rec = [json.loads(l) for l in (RUNS[s] / "sealed" / f"SF2C1_s{s}.jsonl").read_text().splitlines()]
    w = lambda k, a, b: round(sum(r[k] for r in rec if a <= r["step"] <= b) / max(1, sum(1 for r in rec if a <= r["step"] <= b)), 4)  # noqa: E731
    return {k: {f"{a // 1000}-{b // 1000}k": w(k, a, b) for a, b in ((1000, 5000), (9000, 12000), (21000, 24000), (37000, 40000), (45000, 48000))}
            for k in ("main", "aux")}


def main():
    torch.set_num_threads(2)
    p = CONF / "SF2C1_CLOSE_AUDIT.json"
    if p.exists():
        raise SystemExit("STOP: exists")
    t0 = time.time()
    res = {"card": "GEN4/SF2_C1_CLOSE_AUDIT_CARD.md", "torch": torch.__version__, "threads": torch.get_num_threads(),
           "frozen_sha256": {f: sha(HERE / f) for f in FROZEN},
           "model_sha256": {s: sha(RUNS[s] / f"SF2C1_s{s}.pt") for s in RUNS}}
    rec = json.loads((DEV / "CONFIRM_SET.json").read_text())
    cf_raw, _ = EV.items(rec["confirm_items_rng"])
    dv_raw, _ = EV.items(rec["dev_items_rng"])
    hs = lambda r: hashlib.sha256(json.dumps([e[0] for e in r]).encode()).hexdigest()  # noqa: E731
    assert hs(cf_raw) == rec["sha256_far"] and hs(dv_raw) == rec["sha256_dev_far"]
    cf, dv = X.items(cf_raw), X.items(dv_raw)
    # A1
    old = json.loads((CONF / "SF2C1_CONFIRM_EVAL.json").read_text())["runs"]
    models = {s: load(s) for s in RUNS}
    a1 = {}
    for s in (50, 51, 52, 53):
        f = CA.one(LH.model_fn(models[s][0]), cf, f"sf2c1c-far-{s}")
        a1[f"s{s}"] = {"identical": json.dumps(f, sort_keys=True) == json.dumps(old[f"s{s}"]["far"], sort_keys=True),
                       "min_q_point": f["min_q_C_m"]["point"]}
        print("A1", s, a1[f"s{s}"], round(time.time() - t0), flush=True)
    res["A1_reeval"] = a1
    # A3
    res["A3_placement"] = {"confirm_far": placement(cf_raw), "dev_far": placement(dv_raw)}
    ef, en = E.contexts()
    sets = {"far": (E.variants(ef), E.N_FAR), "near": (E.variants(en), E.N_NEAR)}
    e0 = {}
    for s in (40, 41):
        e0[f"s{s}"] = {}
        for band, (recs, n) in sets.items():
            L = X.logits_for(models[s][0], [{"toks": x["toks"], "oracle": []} for x in recs], "orig")
            e0[f"s{s}"][band] = E.metrics(recs, L.argmax(-1).tolist(), n, f"sf2c1-close-e0-{s}-{band}")
        print("A3 E0", s, e0[f"s{s}"]["far"]["checks"], round(time.time() - t0), flush=True)
    res["A3_e0_dev"] = e0
    res["e0_thresholds"] = E.TH
    # A4
    res["A4_breakdown"] = {f"s{s}": breakdown(models[s][0], dv if s in (40, 41) else cf) for s in RUNS}
    print("A4 done", round(time.time() - t0), flush=True)
    # A5
    df, dn = EV.items("MTv3d2l-SF2P-diag")
    xf, xn = SD.ctx_dicts(df, True), SD.ctx_dicts(dn, False)
    a5 = {}
    for s in RUNS:
        m0, _ = CT.build(s)
        m0.eval()
        a5[f"s{s}"] = {"init_selection_far": SD.selection(m0, xf), "selection_far": SD.selection(models[s][0], xf),
                       "selection_near": SD.selection(models[s][0], xn),
                       "far_mass_182_far_ctx": EV.far_mass(models[s][0], xf), "far_mass_182_near_ctx": EV.far_mass(models[s][0], xn)}
        print("A5", s, round(time.time() - t0), flush=True)
    res["A5_selection"] = a5
    # A6
    a6 = {}
    for s in RUNS:
        train = T1.make_train(s)
        rng = random.Random(f"SF2C1-close-grad-{s}")
        batches = [rng.sample(train, GA.BS) for _ in range(GA.N_BATCH)]
        m0, h0 = CT.build(s)
        a6[f"s{s}"] = {"init": GA.grads(m0.eval(), h0.eval(), batches), "48k": GA.grads(*models[s], batches)}
        print("A6", s, round(time.time() - t0), flush=True)
    res["A6_grad"] = a6
    # A7
    res["A7_sealed"] = {f"s{s}": sealed(s) for s in RUNS}
    res["seconds"] = round(time.time() - t0)
    p.write_text(json.dumps(res, indent=1) + "\n")
    print("DONE", res["seconds"], flush=True)


if __name__ == "__main__":
    main()
