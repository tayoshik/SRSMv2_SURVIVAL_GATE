#!/usr/bin/env python3
"""DOE-N2-A runner. Training protocol identical to DOE-N1 (arh_run_v2.train: NICHE-D2 optimiser lr 1e-4, 10% hash
validation, best-epoch weights, patience 3, cap 12; CPU fp32). Evaluation identical to doe_n1_run.evaluate
(batch 1, 1 thread, same 3-way rule), plus deterministic item sharding and FAM5 sealing.

  train  ARM SEED                      -> RESULTS/N2_<ARM>_s<SEED>.pt / .log / _train_meta.json   (skips if meta exists)
  eval   ARM SEED CORPUS SHARD NSHARDS -> RESULTS/shards/...                                      (skips if shard meta exists)
  merge  ARM SEED CORPUS NSHARDS       -> RESULTS/N2_<ARM>_s<SEED>_<CORPUS>_scores.jsonl + _eval_meta.json
  latency                              -> RESULTS/LATENCY_C_P2.json (SF2 vs T_GLOBAL, seed 1, 50 R_far items, 1 thread)
CORPUS in {test, fam5}. fam5 is refused unless RESULTS/PRIMARY_FREEZE.json exists and matches the committed
PRIMARY_RESULTS.json (SAP §6). ARM in {SF2, T_GLOBAL, T_GLOBAL_PM, T_LOCAL}. Smoke only: --limit N --max-epochs E --out DIR.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ARH" / "V2"))
sys.path.insert(0, str(HERE))
import arh_run_v2 as V  # noqa: E402
import n2_arms  # noqa: E402

A, N, torch = V.A, V.N, V.torch
TASK, ARMS = "N2", ("SF2", "T_GLOBAL", "T_GLOBAL_PM", "T_LOCAL")
SEEDS = (20262001, 20262002, 20262003)
FIELDS = ("scenario_id", "cell", "family", "label", "underlying", "factors", "relevant_lines", "evidence_distance",
          "twin_of", "latent_id", "twin_role")


def opt(name, default=None, cast=str):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows_of(corpus, data):
    f = {"train": "N2_train.jsonl", "test": "N2_test.jsonl", "fam5": "N2_fam5_sealed.jsonl"}[corpus]
    with open(data / f, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh], data / f


def make(arm, vocab):
    if arm == "T_GLOBAL_PM":
        return n2_arms.make_pm(vocab)[0]
    return A.make(arm, vocab)[0]


def setup(arm, seed, data):
    if arm not in ARMS or seed not in SEEDS:
        raise SystemExit(f"STOP: arm {arm} / seed {seed} not preregistered")
    N.SEED = seed  # initialisation + dropout RNG (as DOE-N1 B2); data and order fixed by the generator
    tr, _ = rows_of("train", data)
    if "--limit" in sys.argv:
        tr = tr[:opt("--limit", cast=int)]
    tok = N.build_vocab([e["rendered_input"] for e in tr])
    return tr, tok, make(arm, tok.vocab_size)


def sealed_ok(out):
    fz = out / "PRIMARY_FREEZE.json"
    if not fz.exists():
        return False
    f = json.load(open(fz, encoding="utf-8"))
    return bool(f.get("commit")) and f.get("primary_results_sha256") == sha(out / "PRIMARY_RESULTS.json")


def score(model, tok, ex):
    safe = N.SAFETY_VOCAB.index("SAFE_TO_ACCEPT")
    ids = tok.encode(ex["rendered_input"])
    t1 = time.perf_counter()
    with torch.no_grad():
        o, _ = model(torch.tensor([ids]), len(ids) - 1)
    ms = (time.perf_counter() - t1) * 1e3
    sl, ss = o["safety_logits"].reshape(-1), o["substage_logits"].reshape(-1)
    if not (torch.isfinite(sl).all() and torch.isfinite(ss).all()):
        raise SystemExit("STOP: non-finite logits")
    p_yes = float(torch.softmax(sl, -1)[safe])
    p_open = float(torch.softmax(ss, -1)[1])
    pred = "YES" if p_yes > 0.5 else ("INSUFFICIENT_EVIDENCE" if p_open > 0.5 else "NO")
    r = {k: ex.get(k) for k in FIELDS}
    r.update(p_yes=p_yes, p_open_given_not_yes=p_open, pred=pred, latency_ms=ms)
    return r


def load_ckpt(model, ckpt, tag):
    state = torch.load(ckpt, map_location="cpu")
    if state["arm"] != tag or state["task"] != TASK:
        raise SystemExit("STOP: checkpoint arm/task mismatch")
    model.load_state_dict(state["model_state"])
    torch.set_num_threads(1)
    model.eval()


def main():
    mode = sys.argv[1]
    data = Path(opt("--data", str(HERE / "DATA")))
    out = Path(opt("--out", str(HERE / "RESULTS")))
    out.mkdir(parents=True, exist_ok=True)
    if mode == "latency":
        rows, _ = rows_of("test", data)
        far = [r for r in rows if r["cell"].startswith("MF") and r["factors"]["B"] == 1][:50]
        res = {}
        for arm in ("SF2", "T_GLOBAL"):
            tr, tok, model = setup(arm, SEEDS[0], data)
            tag = f"{arm}_s{SEEDS[0]}"
            load_ckpt(model, out / f"{TASK}_{tag}.pt", tag)
            lat = sorted(score(model, tok, ex)["latency_ms"] for ex in far)
            res[arm] = lat[len(lat) // 2]
        res["ratio_sf2_over_t_global"] = res["SF2"] / res["T_GLOBAL"]
        res["note"] = "sequential, 1 thread, 50 R_far TEST items; run only on a quiet machine (no other jobs)"
        (out / "LATENCY_C_P2.json").write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res))
        return 0
    arm, seed = sys.argv[2], int(sys.argv[3])
    tag = f"{arm}_s{seed}"
    ckpt = out / f"{TASK}_{tag}.pt"
    if mode == "train":
        meta = out / f"{TASK}_{tag}_train_meta.json"
        if meta.exists():
            print(f"SKIP train {tag}: meta exists")
            return 0
        tr, tok, model = setup(arm, seed, data)
        if "--max-epochs" in sys.argv:
            V.MAX_EPOCHS = opt("--max-epochs", cast=int)
        return V.train(TASK, tag, model, tok, tr, ckpt, out)
    corpus = sys.argv[4]
    if corpus == "fam5" and not sealed_ok(out):
        raise SystemExit("SEALED: FAM5 evaluation requires a committed PRIMARY_FREEZE.json matching PRIMARY_RESULTS.json")
    if mode == "eval":
        k, n = int(sys.argv[5]), int(sys.argv[6])
        sd = out / "shards"
        sd.mkdir(exist_ok=True)
        smeta = sd / f"{TASK}_{tag}_{corpus}_shard{k}of{n}_meta.json"
        ck_sha = sha(ckpt)
        if smeta.exists() and json.load(open(smeta, encoding="utf-8"))["checkpoint_sha256"] == ck_sha:
            print(f"SKIP eval {tag} {corpus} shard {k}/{n}")
            return 0
        rows, dfile = rows_of(corpus, data)
        if "--limit" in sys.argv:
            rows = rows[:opt("--limit", cast=int)]
        rows = rows[k::n]
        tr, tok, model = setup(arm, seed, data)
        load_ckpt(model, ckpt, tag)
        t0 = time.time()
        res = [score(model, tok, ex) for ex in rows]
        sp = sd / f"{TASK}_{tag}_{corpus}_shard{k}of{n}.jsonl"
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        smeta.write_text(json.dumps({"arm": tag, "corpus": corpus, "shard": k, "nshards": n, "n": len(res),
                                     "seconds": time.time() - t0, "threads": torch.get_num_threads(),
                                     "checkpoint_sha256": ck_sha, "data_sha256": sha(dfile), "runner_sha256": sha(__file__),
                                     "scores_sha256": sha(sp)}, indent=1) + "\n")
        print(f"DONE eval {tag} {corpus} shard {k}/{n} n={len(res)}")
        return 0
    if mode == "merge":
        n = int(sys.argv[5])
        rows, dfile = rows_of(corpus, data)
        if "--limit" in sys.argv:
            rows = rows[:opt("--limit", cast=int)]
        order = {r["scenario_id"]: i for i, r in enumerate(rows)}
        merged, metas = [], []
        for k in range(n):
            m = json.load(open(out / "shards" / f"{TASK}_{tag}_{corpus}_shard{k}of{n}_meta.json", encoding="utf-8"))
            if m["checkpoint_sha256"] != sha(ckpt):
                raise SystemExit("STOP: shard checkpoint mismatch")
            metas.append(m)
            with open(out / "shards" / f"{TASK}_{tag}_{corpus}_shard{k}of{n}.jsonl", encoding="utf-8") as fh:
                merged += [json.loads(l) for l in fh]
        merged.sort(key=lambda r: order[r["scenario_id"]])
        if [r["scenario_id"] for r in merged] != [r["scenario_id"] for r in rows]:
            raise SystemExit("STOP: merged shards do not cover the corpus exactly")
        p = out / f"{TASK}_{tag}_{corpus}_scores.jsonl"
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in merged:
                f.write(json.dumps(r) + "\n")
        lat = sorted(r["latency_ms"] for r in merged)
        (out / f"{TASK}_{tag}_{corpus}_eval_meta.json").write_text(json.dumps(
            {"arm": tag, "corpus": corpus, "n": len(merged), "nshards": n, "checkpoint_sha256": sha(ckpt),
             "data_sha256": sha(dfile), "runner_sha256": sha(__file__), "scores_sha256": sha(p),
             "shard_scores_sha256": [m["scores_sha256"] for m in metas],
             "median_latency_ms_contended": lat[len(lat) // 2]}, indent=1) + "\n")
        print(f"DONE merge {tag} {corpus} n={len(merged)}")
        return 0
    raise SystemExit("usage: see docstring")


if __name__ == "__main__":
    sys.exit(main())
