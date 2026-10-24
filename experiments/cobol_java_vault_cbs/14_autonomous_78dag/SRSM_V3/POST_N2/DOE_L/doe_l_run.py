#!/usr/bin/env python3
"""DOE-L runner: the frozen N1/N2 training semantics (n29 training_step, NICHE-D2 optimiser with lr 1e-4 base, wd 0,
betas (0.9, 0.95); 10% hash validation with the frozen 3-way validation accuracy; best-checkpoint weights; fixed data
order; CPU fp32) with exactly the four DOE-L factors of TRAINING_PROTOCOLS.json:

  n_train     8192 | 32768        corpus DEV_TRAIN_8K | DEV_TRAIN_32K (nested, balanced)
  curriculum  0 | 1               1: stage 1 = chunks 1-2 near items only (B=0); stage 2 = chunks 3-4 near + dense-far
                                  (B=0, or B=1 with A=0); stage 3 = the full target mixture for every later chunk
  lr_mult     0.5 | 2.0           learning rate = 1e-4 x lr_mult
  budget      1 | 2               cap = 12 x budget chunks; patience = 3 x budget chunks without improvement

A chunk = 8,192 training steps (one N2 epoch); validation after every chunk. Early stopping and best-checkpoint
selection count only validation points of the final (target-task) stage; curriculum stages are fixed in advance and
never altered by observed performance. Vocabulary is always built from DEV_TRAIN_32K (identical for every protocol).

  train ARM SEED PID                 -> RESULTS/L_<ARM>_s<SEED>_<PID>.pt/.log/_train_meta.json (skips if meta exists)
  eval  ARM SEED PID SHARD NSHARDS   -> RESULTS/shards/... (DEV_VAL only; skips if shard meta exists)
  merge ARM SEED PID NSHARDS         -> RESULTS/L_<tag>_devval_scores.jsonl + _eval_meta.json
Smoke only: --limit N (train items), --chunk N (steps per chunk), --out DIR.
"""
import copy
import hashlib
import json
import math
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]
sys.path.insert(0, str(V3 / "ARH" / "V2"))
sys.path.insert(0, str(V3 / "DOE_N2"))
import arh_run_v2 as V  # noqa: E402
import doe_n2_run as R  # noqa: E402  (make / score / sha; its seed list is not used here)
sys.path.insert(0, str(HERE))
from doe_l_curriculum import eligible, stage_of  # noqa: E402

N, torch = V.N, V.torch
ARMS = ("SF2", "T_GLOBAL", "T_GLOBAL_PM", "T_LOCAL")
CHUNK = 8192


def opt(name, default=None, cast=str):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def load(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def protocol(pid):
    P = json.load(open(HERE / "TRAINING_PROTOCOLS.json", encoding="utf-8"))["protocols"]
    if pid not in P:
        raise SystemExit(f"STOP: protocol {pid} not preregistered")
    return P[pid]


def seed_ok(seed):
    S = json.load(open(HERE / "TRAINING_PROTOCOLS.json", encoding="utf-8"))["seeds"]
    if seed not in S["all"]:
        raise SystemExit(f"STOP: seed {seed} not preregistered")


def vocab(data):
    return N.build_vocab([e["rendered_input"] for e in load(data / "DEV_TRAIN_32K.jsonl")])


def train(arm, seed, pid, data, out):
    P = protocol(pid)
    tag = f"{arm}_s{seed}_{pid}"
    meta_p = out / f"L_{tag}_train_meta.json"
    if meta_p.exists():
        print(f"SKIP train {tag}")
        return 0
    rows = load(data / ("DEV_TRAIN_32K.jsonl" if P["n_train"] == 32768 else "DEV_TRAIN_8K.jsonl"))
    if "--limit" in sys.argv:
        rows = rows[:opt("--limit", cast=int)]
    chunk = opt("--chunk", CHUNK, int)
    N.SEED = seed
    tok = vocab(data) if "--limit" not in sys.argv else N.build_vocab([e["rendered_input"] for e in rows])
    model = R.make(arm, tok.vocab_size)
    fit = [e for e in rows if not V.is_val(e)]
    val = [e for e in rows if V.is_val(e)]
    lr = N.LR * P["lr_mult"]
    o = N.configure_optimizers(model, learning_rate=lr, weight_decay=N.WD, betas=N.BETAS)
    cap, patience = 12 * P["budget"], 3 * P["budget"]
    pools = {s: [e for e in fit if eligible(e, s)] for s in (1, 2, 3)}
    cursor = {1: 0, 2: 0, 3: 0}
    ckpt = out / f"L_{tag}.pt"
    log = open(out / f"L_{tag}.log", "w", encoding="utf-8")
    t0 = time.time()
    best, best_state, best_chunk, since, curve, first_final = -1.0, None, -1, 0, [], None
    model.train()
    for c in range(cap):
        st = stage_of(c, P["curriculum"])
        pool = pools[st]
        ls = []
        for _ in range(chunk):
            ex = pool[cursor[st] % len(pool)]
            cursor[st] += 1
            l = N.training_step(model, o, tok, ex, max_len=N.MAX_LEN)
            if l is None:
                continue
            if not math.isfinite(l):
                raise SystemExit(f"STOP: non-finite loss at chunk {c}")
            ls.append(l)
        acc = V.val_accuracy(model, tok, val)
        curve.append({"chunk": c, "stage": st, "mean_loss": sum(ls) / len(ls), "val_acc": acc, "elapsed_s": round(time.time() - t0)})
        log.write(json.dumps(curve[-1]) + "\n"); log.flush()
        if st != 3:
            continue
        if first_final is None:
            first_final = c
        if acc > best:
            best, best_state, best_chunk, since = acc, copy.deepcopy(model.state_dict()), c, 0
        else:
            since += 1
            if since >= patience:
                break
    model.load_state_dict(best_state)
    torch.save({"model_state": model.state_dict(), "arm": tag, "task": "DOE_L", "seed": seed}, ckpt)
    lab = [e["label"] for e in val]
    meta = {"task": "DOE_L", "arm": arm, "seed": seed, "protocol_id": pid, "protocol": P, "lr": lr, "chunk_steps": chunk,
            "cap_chunks": cap, "patience_chunks": patience, "n_fit": len(fit), "n_val": len(val),
            "val_majority": max(lab.count(x) for x in set(lab)) / len(lab), "chunks_run": len(curve),
            "first_final_stage_chunk": first_final, "best_chunk": best_chunk, "best_val_acc": best,
            "stopped": "early" if len(curve) < cap else "cap", "curve": curve, "train_seconds": time.time() - t0,
            "train_threads": torch.get_num_threads(), "train_peak_rss_MB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "parameters": sum(p.numel() for p in model.parameters()), "checkpoint_sha256": R.sha(ckpt), "runner_sha256": R.sha(__file__)}
    meta_p.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"DONE train {tag} chunks={len(curve)}")   # no metric printed (monitoring quarantine)
    return 0


def evaluate(arm, seed, pid, k, n, data, out):
    tag = f"{arm}_s{seed}_{pid}"
    sd = out / "shards"
    sd.mkdir(exist_ok=True)
    smeta = sd / f"L_{tag}_devval_shard{k}of{n}_meta.json"
    ckpt = out / f"L_{tag}.pt"
    ck = R.sha(ckpt)
    if smeta.exists() and json.load(open(smeta, encoding="utf-8"))["checkpoint_sha256"] == ck:
        print(f"SKIP eval {tag} {k}/{n}")
        return 0
    rows = load(data / "DEV_VAL.jsonl")
    if "--limit" in sys.argv:
        rows = rows[:opt("--limit", cast=int)]
    rows = rows[k::n]
    N.SEED = seed
    tok = vocab(data) if "--limit" not in sys.argv else N.build_vocab([e["rendered_input"] for e in load(data / "DEV_TRAIN_8K.jsonl")[:opt("--limit", cast=int)]])
    model = R.make(arm, tok.vocab_size)
    state = torch.load(ckpt, map_location="cpu")
    if state["arm"] != tag or state["task"] != "DOE_L":
        raise SystemExit("STOP: checkpoint mismatch")
    model.load_state_dict(state["model_state"])
    torch.set_num_threads(1)
    model.eval()
    res = []
    for ex in rows:
        r = R.score(model, tok, ex)
        r["population"] = ex.get("population")
        res.append(r)
    sp = sd / f"L_{tag}_devval_shard{k}of{n}.jsonl"
    with open(sp, "w", encoding="utf-8", newline="\n") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    smeta.write_text(json.dumps({"tag": tag, "shard": k, "nshards": n, "n": len(res), "checkpoint_sha256": ck,
                                 "runner_sha256": R.sha(__file__), "scores_sha256": R.sha(sp)}, indent=1) + "\n")
    print(f"DONE eval {tag} {k}/{n} n={len(res)}")
    return 0


def merge(arm, seed, pid, n, data, out):
    tag = f"{arm}_s{seed}_{pid}"
    rows = load(data / "DEV_VAL.jsonl")
    if "--limit" in sys.argv:
        rows = rows[:opt("--limit", cast=int)]
    order = {r["scenario_id"]: i for i, r in enumerate(rows)}
    merged = []
    ck = R.sha(out / f"L_{tag}.pt")
    for k in range(n):
        m = json.load(open(out / "shards" / f"L_{tag}_devval_shard{k}of{n}_meta.json", encoding="utf-8"))
        if m["checkpoint_sha256"] != ck:
            raise SystemExit("STOP: shard checkpoint mismatch")
        merged += load(out / "shards" / f"L_{tag}_devval_shard{k}of{n}.jsonl")
    merged.sort(key=lambda r: order[r["scenario_id"]])
    if [r["scenario_id"] for r in merged] != [r["scenario_id"] for r in rows]:
        raise SystemExit("STOP: shards do not cover DEV_VAL exactly")
    p = out / f"L_{tag}_devval_scores.jsonl"
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for r in merged:
            f.write(json.dumps(r) + "\n")
    (out / f"L_{tag}_devval_eval_meta.json").write_text(json.dumps({"tag": tag, "n": len(merged), "checkpoint_sha256": ck,
                                                                    "scores_sha256": R.sha(p), "runner_sha256": R.sha(__file__)}, indent=1) + "\n")
    print(f"DONE merge {tag} n={len(merged)}")
    return 0


def main():
    mode, arm, seed, pid = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    if arm not in ARMS:
        raise SystemExit(f"STOP: arm {arm}")
    seed_ok(seed)
    protocol(pid)
    data = Path(opt("--data", str(HERE / "DATA")))
    out = Path(opt("--out", str(HERE / "RESULTS")))
    out.mkdir(parents=True, exist_ok=True)
    if mode == "train":
        return train(arm, seed, pid, data, out)
    if mode == "eval":
        return evaluate(arm, seed, pid, int(sys.argv[5]), int(sys.argv[6]), data, out)
    if mode == "merge":
        return merge(arm, seed, pid, int(sys.argv[5]), data, out)
    raise SystemExit("usage: see docstring")


if __name__ == "__main__":
    sys.exit(main())
