#!/usr/bin/env python3
"""
Bootstrap Step B0: Prefix Invariance (causality) audit for SRSM.

Hypothesis under test: for an autoregressive model, logits[:, t, :] must
depend only on input_ids[:, :t+1] and must NOT change when tokens at
positions > t change (the "future").

Method: build two sequences A = prefix + future_A and B = prefix + future_B
sharing the same prefix. Run both through the model (eval mode, dropout
off). Compare intermediate values and final logits at position
t = len(prefix) - 1. Any nonzero difference at a component is a causality
violation at that component. Layer-by-layer capture (embedding, each
block's regularity Q, each block's hidden-state output, final hidden,
logits) is used to find the FIRST_DIVERGENCE_LAYER.

This script does not assume the outcome and does not modify any model file
itself - it is a test harness invoked once against fft_mode="legacy_global"
(expected to fail) and once against fft_mode="causal_reference" (expected
to pass) by monkeypatching model.model.blocks[i].attention.regularity.fft_mode
on an already-constructed model instance.

Usage:
    python test_srsm_causality.py --model srsm --fft_mode legacy_global
    python test_srsm_causality.py --model srsm --fft_mode causal_reference
    python test_srsm_causality.py --model transformer
"""
import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

# Multi-threaded CPU reductions (including FFT) are not bit-deterministic
# across separate forward passes with the same logical input, which
# produces ~1e-4 noise unrelated to any real causality violation. Force
# single-threaded execution so this test measures true information
# dependence, not floating-point scheduling noise (verified empirically:
# identical-input FFT diff is exactly 0.0 with num_threads=1).
torch.set_num_threads(1)

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
sys.path.insert(0, str(SRSM_ROOT))

from config_presets import SRSMConfigPresets   # noqa: E402
from model import SRSMForLM                     # noqa: E402
from tokenizer_utils import create_char_tokenizer  # noqa: E402
from quick_train import VanillaTransformerLM     # noqa: E402

TOL = 1e-5


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build_srsm_model(seed, fft_mode, normalization="softmax"):
    set_seed(seed)
    config = SRSMConfigPresets.tiny()
    model = SRSMForLM(config, vocab_size=64)
    if fft_mode is not None:
        for block in model.model.blocks:
            block.attention.regularity.fft_mode = fft_mode
    for block in model.model.blocks:
        block.attention.normalization = normalization
    model.eval()
    return model, config


def build_transformer_model(seed):
    set_seed(seed)
    model = VanillaTransformerLM(vocab_size=64, d_model=256, n_layers=4, n_heads=4, max_seq_len=2048)
    model.eval()
    return model


def capture_forward(model, model_kind, input_ids):
    """Returns dict: component_name -> tensor [B,T,...] captured at this forward pass."""
    captured = {}
    if model_kind == "srsm":
        B, T = input_ids.shape
        with torch.no_grad():
            tok_emb = model.model.token_embedding(input_ids)
            positions = torch.arange(0, T, dtype=torch.long, device=input_ids.device)
            pos_emb = model.model.pos_embedding(positions)
            captured["embedding"] = (tok_emb + pos_emb).clone()

            logits_dict = model(input_ids)
            captured["logits"] = logits_dict["logits"].clone()

            for i, block in enumerate(model.model.blocks):
                q_scores = block.attention.last_regularity_scores  # [B,T]
                captured[f"block{i}_Q"] = q_scores.clone()
    else:
        with torch.no_grad():
            out = model(input_ids)
            captured["logits"] = out["logits"].clone()
    return captured


def random_ids(length, vocab_size, rng):
    return torch.tensor([[rng.randrange(vocab_size) for _ in range(length)]], dtype=torch.long)


def encode_real_text(tokenizer, text, rng, vocab_size):
    ids = tokenizer.encode(text)
    return torch.tensor([ids], dtype=torch.long)


def run_prefix_invariance_case(model, model_kind, prefix_ids, future_a_ids, future_b_ids):
    seq_a = torch.cat([prefix_ids, future_a_ids], dim=1)
    seq_b = torch.cat([prefix_ids, future_b_ids], dim=1)
    t = prefix_ids.shape[1] - 1

    cap_a = capture_forward(model, model_kind, seq_a)
    cap_b = capture_forward(model, model_kind, seq_b)

    diffs = {}
    for key in cap_a:
        va = cap_a[key][:, t]
        vb = cap_b[key][:, t]
        diffs[key] = float((va - vb).abs().max().item())
    return diffs, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["srsm", "transformer"], required=True)
    ap.add_argument("--fft_mode", choices=["legacy_global", "causal_reference"], default="causal_reference")
    ap.add_argument("--normalization", choices=["softmax", "shifted_l1"], default="softmax")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    rng = random.Random(12345)
    lengths = [16, 32, 64, 128, 256]
    cases_per_length = 10
    vocab_size = 64

    if args.model == "srsm":
        model, config = build_srsm_model(args.seed, args.fft_mode, args.normalization)
        mode_label = f"{args.fft_mode}+{args.normalization}"
    else:
        model = build_transformer_model(args.seed)
        mode_label = "n/a (causal by construction, explicit triangular mask)"

    all_results = []
    component_first_divergence_count = {}

    # --- synthetic random cases across 5 lengths x 10 cases ---
    for T in lengths:
        prefix_len = T // 2
        for case_idx in range(cases_per_length):
            prefix_ids = random_ids(prefix_len, vocab_size, rng)
            future_len = T - prefix_len
            future_a = random_ids(future_len, vocab_size, rng)
            future_b = random_ids(future_len, vocab_size, rng)
            diffs, t = run_prefix_invariance_case(model, args.model, prefix_ids, future_a, future_b)
            passed = all(v <= TOL for v in diffs.values())
            all_results.append({"kind": "synthetic", "T": T, "prefix_len": prefix_len, "case": case_idx,
                                 "diffs": diffs, "pass": passed})

    # --- real-data cases: hello.cob + tags prefix, random futures ---
    hello_cob = (SRSM_ROOT / "experiments/cobol_java_vault_cbs/04_srsm_input/bootstrap_step_a/hello.cob").read_text().replace("\r\n", "\n")
    real_prefix_text = "<COBOL>\n" + hello_cob + "\n</COBOL>\n<JAVA>\n"
    real_tokenizer = create_char_tokenizer([real_prefix_text + "abcdefghijklmnopqrstuvwxyz{}();"])
    real_vocab_size = real_tokenizer.vocab_size
    real_prefix_ids = torch.tensor([real_tokenizer.encode(real_prefix_text)], dtype=torch.long)

    if args.model == "srsm":
        set_seed(args.seed)
        real_model = SRSMForLM(SRSMConfigPresets.tiny(), real_vocab_size)
        for block in real_model.model.blocks:
            block.attention.regularity.fft_mode = args.fft_mode
            block.attention.normalization = args.normalization
        real_model.eval()
    else:
        set_seed(args.seed)
        real_model = VanillaTransformerLM(vocab_size=real_vocab_size, d_model=256, n_layers=4, n_heads=4, max_seq_len=2048)
        real_model.eval()

    for case_idx in range(50):
        future_len = rng.randrange(5, 40)
        future_a = random_ids(future_len, real_vocab_size, rng)
        future_b = random_ids(future_len, real_vocab_size, rng)
        diffs, t = run_prefix_invariance_case(real_model, args.model, real_prefix_ids, future_a, future_b)
        passed = all(v <= TOL for v in diffs.values())
        all_results.append({"kind": "real_hello_cob_prefix", "T": real_prefix_ids.shape[1] + future_len,
                             "prefix_len": real_prefix_ids.shape[1], "case": case_idx, "diffs": diffs, "pass": passed})

    total = len(all_results)
    passed_count = sum(1 for r in all_results if r["pass"])
    failed_count = total - passed_count
    max_diff_overall = max((max(r["diffs"].values()) for r in all_results), default=0.0)

    # find first divergence component (order matters: embedding -> block Qs/hidden interleaved -> logits)
    component_order = ["embedding"] + [f"block{i}_Q" for i in range(4)] + ["logits"]
    first_divergence_component = None
    for comp in component_order:
        comp_max = max((r["diffs"].get(comp, 0.0) for r in all_results), default=0.0)
        if comp_max > TOL:
            first_divergence_component = comp
            break

    result = {
        "model": args.model,
        "fft_mode": mode_label,
        "seed": args.seed,
        "tolerance": TOL,
        "total_cases": total,
        "passed": passed_count,
        "failed": failed_count,
        "max_logit_difference": max((r["diffs"].get("logits", 0.0) for r in all_results), default=0.0),
        "max_difference_any_component": max_diff_overall,
        "first_divergence_component": first_divergence_component,
        "causal_prefix_invariance": "PASS" if failed_count == 0 else "FAIL",
        "per_case_summary": [{"kind": r["kind"], "T": r["T"], "case": r["case"], "pass": r["pass"],
                               "max_diff": max(r["diffs"].values())} for r in all_results],
    }

    out_name = f"causality_test_{args.model}_{mode_label if args.model=='srsm' else 'na'}.json".replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
    out_path = EXP_ROOT / "09_logs" / "bootstrap_step_b0" / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2)

    print(f"model={args.model} fft_mode={mode_label} seed={args.seed}")
    print(f"total_cases={total} passed={passed_count} failed={failed_count}")
    print(f"max_logit_difference={result['max_logit_difference']}")
    print(f"max_difference_any_component={max_diff_overall}")
    print(f"first_divergence_component={first_divergence_component}")
    print(f"CAUSAL_PREFIX_INVARIANCE = {result['causal_prefix_invariance']}")
    print(f"written: {out_path}")


if __name__ == "__main__":
    main()
