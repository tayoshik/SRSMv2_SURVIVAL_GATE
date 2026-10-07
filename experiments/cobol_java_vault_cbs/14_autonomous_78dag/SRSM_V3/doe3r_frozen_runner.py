#!/usr/bin/env python3
"""DOE-3R frozen-input runner (wraps, does not modify, 11_tools/n29_doe3r_screening.py).

Runs inside the WSL torch venv, from the isolated worktree
C:\\Project\\SRSMv2_COBOL_JAVA_DOE3R_FROZEN (branch experiment/doe3r-frozen-resume).

Every input is bound explicitly and verified before any computation:
  --corpus / --split-manifest are checked against DOE3R_FROZEN_INPUT_MANIFEST.json
  (which in turn reproduces the DOE-3R freeze manifest). Any mismatch raises
  DOE3R_DATASET_FREEZE_VIOLATION; there is no fallback and no corpus discovery.

The original DOE-3R scripts insert the PRIMARY working tree's absolute path into
sys.path. This runner rewrites those inserts to the isolated worktree and then
asserts that every project module was loaded from the isolated worktree
(DOE3R_ISOLATION_VIOLATION otherwise).

Modes
  train  --cell CELL [--fresh] [--train-seed S]
                                 train/resume one cell exactly as run_cell() does. --train-seed
                                 (D098) changes only torch.manual_seed (model init / training RNG);
                                 the data seed (smoke-set shuffle, tokenizer) stays SEED. With the
                                 default (SEED) paths and provenance are unchanged; any other seed
                                 writes under 12_checkpoints/doe3r/confirmation/seed_S/ and
                                 frozen_resume/confirmation/seed_S/.
  reeval --cell CELL --checkpoint PATH
                                 validation-only re-evaluation of an existing checkpoint
Test-split metrics produced by `train` are written to a sealed file and never printed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SRSM_V3 = Path(__file__).resolve().parent
NEW_ROOT = SRSM_V3.parents[3]                     # isolated worktree root
CBS_ROOT = SRSM_V3.parents[1]
TOOLS = CBS_ROOT / "11_tools"
PRIMARY_ROOT_STR = "/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL"
INPUT_MANIFEST = SRSM_V3 / "DOE3R_FROZEN_INPUT_MANIFEST.json"
CKPT_ROOT = CBS_ROOT / "12_checkpoints" / "doe3r"
RUN_DIR = CBS_ROOT / "14_autonomous_78dag" / "DOE_SRSM_RESIDUAL" / "03_RUNS" / "frozen_resume"

CELLS = {f"{e}_k{k}": (e, k) for e in ("SRSM_FIXED_SOFTMAX", "SRSM_FIXED_SOFTMAXFREE", "TRANSFORMER_CONTROL")
         for k in (16, 32)}
SEED = 20260927
N_EPOCHS = 5
CKPT_SAVE_EVERY = 50
LR, WD, BETAS = 1e-3, 0.0, (0.9, 0.95)


class FreezeViolation(SystemExit):
    pass


def violation(kind, msg):
    raise FreezeViolation(f"{kind}: {msg}")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------- import isolation
VENV_MARKER = "/venv_bootstrap"   # interpreter environment (ignored dir), not project code


def _rw(p):
    s = str(p)
    if s.startswith(PRIMARY_ROOT_STR) and VENV_MARKER not in s:
        return str(NEW_ROOT) + s[len(PRIMARY_ROOT_STR):]
    return s


class _RewritingPath(list):
    def insert(self, i, p):
        super().insert(i, _rw(p))

    def append(self, p):
        super().append(_rw(p))


def isolated_imports():
    sys.path = _RewritingPath(_rw(p) for p in sys.path)
    sys.path.insert(0, str(NEW_ROOT))
    sys.path.insert(0, str(TOOLS))
    import torch  # noqa: F401
    from n28_train_structured import build_vocab  # noqa: F401
    from n29_safe01_train import training_step, MAX_LEN, N_SMOKE  # noqa: F401
    from n29_safe01_eval import evaluate_safety  # noqa: F401
    from n29_doe3r_screening import build_model  # noqa: F401
    from optimizer import configure_optimizers  # noqa: F401
    bad = {name: getattr(mod, "__file__", "") for name, mod in list(sys.modules.items())
           if "SRSMv2_COBOL_JAVA" in (getattr(mod, "__file__", "") or "")
           and VENV_MARKER not in str(getattr(mod, "__file__", ""))
           and not str(getattr(mod, "__file__", "")).startswith(str(NEW_ROOT))}
    if bad:
        violation("DOE3R_ISOLATION_VIOLATION", f"modules loaded outside the isolated worktree: {bad}")
    return {"torch": torch, "build_vocab": build_vocab, "training_step": training_step, "MAX_LEN": MAX_LEN,
            "N_SMOKE": N_SMOKE, "evaluate_safety": evaluate_safety, "build_model": build_model,
            "configure_optimizers": configure_optimizers}


# --------------------------------------------------------------------- frozen inputs
def load_frozen_inputs(corpus_path: Path, split_path: Path):
    man = json.load(open(INPUT_MANIFEST, encoding="utf-8"))
    exp_corpus = man["corpus"]["sha256"]
    exp_split = man["split_manifest"]["sha256"]
    act_corpus = sha256_file(corpus_path)
    act_split = sha256_file(split_path)
    if act_corpus != exp_corpus:
        violation("DOE3R_DATASET_FREEZE_VIOLATION", f"corpus sha256 {act_corpus} != frozen {exp_corpus}")
    if act_split != exp_split:
        violation("DOE3R_DATASET_FREEZE_VIOLATION", f"split sha256 {act_split} != frozen {exp_split}")
    records = [json.loads(l) for l in open(corpus_path, encoding="utf-8") if l.strip()]
    if len(records) != man["expected_row_count"]:
        violation("DOE3R_DATASET_FREEZE_VIOLATION", f"row count {len(records)} != {man['expected_row_count']}")
    split = json.load(open(split_path, encoding="utf-8"))["example_ids_by_split"]
    id_split = {eid: s for s, ids in split.items() for eid in ids}
    for r in records:
        if id_split.get(r["example_id"]) != r.get("split"):
            violation("DOE3R_DATASET_FREEZE_VIOLATION", f"split assignment differs for {r['example_id']}")
    return records, man, act_corpus, act_split


def smoke_and_vocab(records, lib, man):
    train = [e for e in records if e.get("split") == "train"]
    rng = random.Random(SEED)
    rng.shuffle(train)
    within = [e for e in train if len(e["rendered_input"]) <= lib["MAX_LEN"]]
    smoke = within[:lib["N_SMOKE"]]
    tok = lib["build_vocab"]([ex["rendered_input"] for ex in smoke])
    vocab_sha = hashlib.sha256(json.dumps(sorted(tok.char_to_idx.items()), sort_keys=True).encode()).hexdigest()
    smoke_sha = hashlib.sha256(json.dumps(sorted(e["example_id"] for e in smoke)).encode()).hexdigest()
    if vocab_sha != man["tokenizer"]["vocab_sha256"] or smoke_sha != man["tokenizer"]["smoke_ids_sha256"]:
        violation("DOE3R_DATASET_FREEZE_VIOLATION", "tokenizer/smoke-set hash mismatch")
    if lib["MAX_LEN"] != man["tokenizer"]["max_len"] or lib["N_SMOKE"] != man["tokenizer"]["n_smoke"]:
        violation("DOE3R_DATASET_FREEZE_VIOLATION", "MAX_LEN/N_SMOKE differ from the freeze")
    return smoke, tok, vocab_sha


def build(lib, engine, k, vocab_size, train_seed=SEED):
    lib["torch"].manual_seed(train_seed)
    model, config = lib["build_model"](engine, k, vocab_size)
    cfg = {"engine": engine, "renewal_k": k, "vocab_size": vocab_size, "config": vars(config),
           "attention_classes": sorted({type(b.attention).__name__ for b in model.structured.model.blocks})}
    arch = sha256_json(sorted((n, list(t.shape)) for n, t in model.state_dict().items()))
    return model, sha256_json(cfg), arch, sum(p.numel() for p in model.parameters())


def provenance(cell, corpus_sha, split_sha, vocab_sha, config_sha, arch_sha, train_seed=SEED):
    prov = {"cell_id": cell, "dataset_sha256": corpus_sha, "split_sha256": split_sha, "tokenizer_sha256": vocab_sha,
            "config_sha256": config_sha, "architecture_sha256": arch_sha, "seed": train_seed,
            "training_budget": {"epochs": N_EPOCHS, "smoke_set_size": 686, "max_len": 1500},
            "optimizer": {"lr": LR, "weight_decay": WD, "betas": list(BETAS), "factory": "optimizer.configure_optimizers"}}
    if train_seed != SEED:
        prov["data_seed"] = SEED
        prov["decision"] = "D098"
    return prov


def output_dirs(train_seed=SEED):
    if train_seed == SEED:
        return CKPT_ROOT, RUN_DIR
    return CKPT_ROOT / "confirmation" / f"seed_{train_seed}", RUN_DIR / "confirmation" / f"seed_{train_seed}"


def log(fh, msg):
    line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    fh.write(line + "\n")
    fh.flush()


# --------------------------------------------------------------------- modes
def train(args, lib, records, man, corpus_sha, split_sha):
    torch = lib["torch"]
    engine, k = CELLS[args.cell]
    smoke, tok, vocab_sha = smoke_and_vocab(records, lib, man)
    model, config_sha, arch_sha, n_params = build(lib, engine, k, tok.vocab_size, args.train_seed)
    optimizer = lib["configure_optimizers"](model, learning_rate=LR, weight_decay=WD, betas=BETAS)
    prov = provenance(args.cell, corpus_sha, split_sha, vocab_sha, config_sha, arch_sha, args.train_seed)
    ckpt_root, run_dir = output_dirs(args.train_seed)
    ckpt_path = ckpt_root / args.cell / "checkpoint.pt"
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    fh = open(run_dir / f"{args.cell}.log", "a", encoding="utf-8")
    for key, val in (("corpus path", args.corpus), ("corpus sha256", corpus_sha), ("split path", args.split_manifest),
                     ("split sha256", split_sha), ("dataset rows", len(records)), ("checkpoint target", ckpt_path),
                     ("model config sha256", config_sha), ("architecture sha256", arch_sha),
                     ("parameter count", n_params), ("seed", args.train_seed), ("data seed", SEED),
                     ("cell", args.cell),
                     ("torch threads", torch.get_num_threads()), ("torch", torch.__version__)):
        log(fh, f"START {key}: {val}")

    losses, epoch_losses, skipped, nonfinite = [], [], 0, 0
    start_epoch, start_i, resumed = 0, 0, False
    if ckpt_path.exists() and not args.fresh:
        ck = torch.load(ckpt_path, map_location="cpu")
        if ck.get("provenance") != prov:
            violation("DO_NOT_RESUME", f"existing checkpoint provenance differs or is absent at {ckpt_path}; "
                                       f"rerun with --fresh to start this cell from scratch")
        model.load_state_dict(ck["model_state"])
        optimizer.load_state_dict(ck["optimizer_state"])
        losses, start_epoch, start_i = ck["completed_epoch_losses"], ck["epoch"], ck["next_i"]
        epoch_losses = ck.get("in_progress_epoch_losses", [])
        resumed = True
        log(fh, f"RESUMED epoch={start_epoch} next_i={start_i} (provenance verified)")
    elif args.fresh:
        log(fh, "FRESH start requested")

    def save(epoch, next_i, in_prog):
        state = {"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(), "epoch": epoch,
                 "next_i": next_i, "completed_epoch_losses": losses, "in_progress_epoch_losses": in_prog,
                 "smoke_set_size": len(smoke), "max_len": lib["MAX_LEN"], "provenance": prov}
        tmp = ckpt_path.with_suffix(".tmp")
        torch.save(state, tmp)
        back = torch.load(tmp, map_location="cpu")
        if back["epoch"] != epoch or back["next_i"] != next_i or back["provenance"] != prov or \
                set(back["model_state"]) != set(state["model_state"]):
            violation("DOE3R_CHECKPOINT_WRITE_UNVERIFIED", str(tmp))
        tmp.replace(ckpt_path)

    t0 = time.time()
    model.train()
    for epoch in range(start_epoch, N_EPOCHS):
        for i, ex in enumerate(smoke):
            if epoch == start_epoch and i < start_i:
                continue
            loss = lib["training_step"](model, optimizer, tok, ex, max_len=lib["MAX_LEN"])
            if loss is None:
                skipped += 1
                continue
            if not math.isfinite(loss):
                nonfinite += 1
                violation("DOE3R_NONFINITE_LOSS", f"epoch {epoch} step {i}")
            epoch_losses.append(loss)
            if (i + 1) % CKPT_SAVE_EVERY == 0:
                save(epoch, i + 1, epoch_losses)
        losses.append(sum(epoch_losses) / len(epoch_losses) if epoch_losses else None)
        log(fh, f"epoch={epoch} mean_loss={losses[-1]}")
        epoch_losses, start_i = [], 0
        save(epoch + 1, 0, [])

    model.eval()
    val_examples = [e for e in records if e.get("split") == "validation"]
    test_examples = [e for e in records if e.get("split") == "test"]
    val = lib["evaluate_safety"](model, tok, val_examples, lib["MAX_LEN"])
    test = lib["evaluate_safety"](model, tok, test_examples, lib["MAX_LEN"])
    sealed_dir = run_dir / "sealed_test"
    sealed_dir.mkdir(parents=True, exist_ok=True)
    sealed = sealed_dir / f"{args.cell}.json"
    json.dump({"cell_id": args.cell, "SEALED": "not to be read before H-DOM22 champion freeze", "test": test},
              open(sealed, "w", encoding="utf-8"), indent=2)
    result = {"cell_id": args.cell, "engine": engine, "renewal_k": k, "status": "COMPLETE",
              "epoch_mean_losses": losses, "skipped_examples": skipped, "nonfinite_losses": nonfinite,
              "resumed_from_checkpoint": resumed, "validation": val,
              "test_sealed": {"path": str(sealed.relative_to(CBS_ROOT)).replace("\\", "/"), "sha256": sha256_file(sealed)},
              "checkpoint": {"path": str(ckpt_path.relative_to(CBS_ROOT)).replace("\\", "/"),
                             "sha256": sha256_file(ckpt_path)},
              "provenance": prov, "parameter_count": n_params, "elapsed_seconds": time.time() - t0,
              "torch_threads": torch.get_num_threads(), "torch_version": torch.__version__,
              "finished": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    json.dump(result, open(run_dir / f"{args.cell}.result.json", "w", encoding="utf-8"), indent=2)
    log(fh, f"DONE validation FAR={val['false_accept_rate']} accept_precision={val['accept_precision']} "
            f"(test metrics sealed, not printed)")
    return 0


def _drop_test(pairs):
    return {k: v for k, v in pairs if k != "test"}


def reeval(args, lib, records, man, corpus_sha, split_sha):
    torch = lib["torch"]
    engine, k = CELLS[args.cell]
    smoke, tok, vocab_sha = smoke_and_vocab(records, lib, man)
    model, config_sha, arch_sha, n_params = build(lib, engine, k, tok.vocab_size)
    ck = torch.load(args.checkpoint, map_location="cpu")
    model.load_state_dict(ck["model_state"])
    model.eval()
    val_examples = [e for e in records if e.get("split") == "validation"]
    val = lib["evaluate_safety"](model, tok, val_examples, lib["MAX_LEN"])
    stored = None
    if args.stored_result:
        # test subtrees are discarded during parsing and never surfaced
        doc = json.load(open(args.stored_result, encoding="utf-8"), object_pairs_hook=_drop_test)
        stored = next((cl.get("validation") for cl in doc.get("cells", []) if cl.get("cell_id") == args.cell), None)
    keys = ("stage1_confusion", "stage2_confusion", "n_evaluated", "n_skipped_too_long")
    match = stored is not None and all(stored.get(x) == val.get(x) for x in keys)
    out = {"cell_id": args.cell, "checkpoint": {"path": str(args.checkpoint), "sha256": sha256_file(args.checkpoint),
                                                "epoch": ck.get("epoch"), "next_i": ck.get("next_i")},
           "config_sha256": config_sha, "architecture_sha256": arch_sha, "parameter_count": n_params,
           "frozen_dataset_sha256": corpus_sha, "frozen_split_sha256": split_sha, "tokenizer_sha256": vocab_sha,
           "reevaluated_validation": val, "stored_validation_compared_fields": list(keys),
           "stored_validation_matches": match, "test_fields_read": False}
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(RUN_DIR / f"{args.cell}.reeval.json", "w", encoding="utf-8"), indent=2)
    print(json.dumps({"cell": args.cell, "stored_validation_matches": match, "epoch": ck.get("epoch")}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["train", "reeval"])
    ap.add_argument("--cell", required=True, choices=sorted(CELLS))
    ap.add_argument("--corpus", required=True, type=Path)
    ap.add_argument("--split-manifest", required=True, type=Path)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--train-seed", type=int, default=SEED,
                    help="D098: torch training seed; data seed stays SEED")
    ap.add_argument("--checkpoint", type=Path)
    ap.add_argument("--stored-result", type=Path)
    args = ap.parse_args()
    lib = isolated_imports()
    records, man, corpus_sha, split_sha = load_frozen_inputs(args.corpus, args.split_manifest)
    if args.mode == "train":
        return train(args, lib, records, man, corpus_sha, split_sha)
    if args.checkpoint is None:
        ap.error("reeval requires --checkpoint")
    return reeval(args, lib, records, man, corpus_sha, split_sha)


if __name__ == "__main__":
    sys.exit(main())
