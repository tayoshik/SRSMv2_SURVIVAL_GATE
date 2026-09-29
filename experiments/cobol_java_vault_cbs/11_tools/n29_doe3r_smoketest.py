#!/usr/bin/env python3
"""Quick pre-flight smoke test for all 6 DOE-3R cells before committing
to the full 5-epoch run: builds each engine/budget combination, runs a
handful of real training steps, and times it - NOT a DOE-3R result,
purely an engineering sanity check."""
import random
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from n28_train_structured import load_corpus, build_vocab  # noqa: E402
from optimizer import configure_optimizers  # noqa: E402
from n29_safe01_train import training_step, MAX_LEN, N_SMOKE  # noqa: E402
from n29_doe3r_screening import build_model, ENGINES, BUDGETS, SPLIT_SEED  # noqa: E402

N_STEPS = 8

all_examples = load_corpus()
train_examples = [e for e in all_examples if e.get("split") == "train"]
rng = random.Random(SPLIT_SEED)
rng.shuffle(train_examples)
within_len = [e for e in train_examples if len(e["rendered_input"]) <= MAX_LEN]
smoke_set = within_len[:N_SMOKE]
tokenizer = build_vocab([ex["rendered_input"] for ex in smoke_set])
print(f"smoke_set={len(smoke_set)} vocab_size={tokenizer.vocab_size}", flush=True)

for engine in ENGINES:
    for k in BUDGETS:
        torch.manual_seed(0)
        model, config = build_model(engine, k, tokenizer.vocab_size)
        optimizer = configure_optimizers(model, learning_rate=1e-3, weight_decay=0.0, betas=(0.9, 0.95))
        t0 = time.time()
        losses = []
        ok = True
        try:
            for ex in smoke_set[:N_STEPS]:
                loss = training_step(model, optimizer, tokenizer, ex, max_len=MAX_LEN)
                if loss is not None:
                    losses.append(loss)
        except Exception as exc:
            ok = False
            print(f"{engine}_k{k}: FAILED - {type(exc).__name__}: {exc}", flush=True)
        elapsed = time.time() - t0
        if ok:
            per_step = elapsed / max(1, len(losses))
            print(f"{engine}_k{k}: OK, {len(losses)} steps, {elapsed:.2f}s total, "
                  f"{per_step:.3f}s/step, losses={[round(l,3) for l in losses]}", flush=True)
