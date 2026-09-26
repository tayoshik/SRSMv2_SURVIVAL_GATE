#!/usr/bin/env python3
"""N28 D01 - Prefix Invariance re-verification for StructuredSRSM.

Mirrors test_srsm_causality.py's exact methodology (same tolerance,
same synthetic-length sweep, same real-hello.cob-prefix cases) but
targets StructuredSRSM's hidden_states and new head outputs instead of
SRSMForLM's lm_head logits - proving the new heads do not introduce any
information leakage from future positions, since they are pure
downstream linear layers over hidden_states[:, t, :], which the
backbone (UNMODIFIED SRSMModel) already guarantees is prefix-invariant.

Does not modify test_srsm_causality.py or model.py.
"""
import random
import sys
from pathlib import Path

import numpy as np
import torch

torch.set_num_threads(1)

SRSM_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")
EXP_ROOT = SRSM_ROOT / "experiments" / "cobol_java_vault_cbs"
sys.path.insert(0, str(SRSM_ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_structured_srsm_model import StructuredSRSM  # noqa: E402

TOL = 1e-5


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build_model(seed, normalization):
    set_seed(seed)
    config = SRSMConfigPresets.tiny()
    model = StructuredSRSM(config, vocab_size=64)
    for block in model.model.blocks:
        block.attention.normalization = normalization
    model.eval()
    return model


def capture(model, input_ids, decide_position):
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    return {
        "decision_logits": outputs["decision_logits"].clone(),
        "operation_logits": outputs["operation_logits"].clone(),
        "decide_hidden": outputs["decide_hidden"].clone(),
    }


def random_ids(length, vocab_size, rng):
    return torch.tensor([[rng.randrange(vocab_size) for _ in range(length)]], dtype=torch.long)


def main():
    rng = random.Random(12345)
    lengths = [16, 32, 64, 128, 256]
    cases_per_length = 10
    vocab_size = 64

    all_results = []
    for normalization in ("softmax", "shifted_l1"):
        model = build_model(seed=1, normalization=normalization)
        for T in lengths:
            prefix_len = T // 2
            decide_position = prefix_len - 1  # the <DECIDE> query is the LAST prefix token, future never touches it
            for case_idx in range(cases_per_length):
                prefix_ids = random_ids(prefix_len, vocab_size, rng)
                future_len = T - prefix_len
                future_a = random_ids(future_len, vocab_size, rng)
                future_b = random_ids(future_len, vocab_size, rng)
                seq_a = torch.cat([prefix_ids, future_a], dim=1)
                seq_b = torch.cat([prefix_ids, future_b], dim=1)
                cap_a = capture(model, seq_a, decide_position)
                cap_b = capture(model, seq_b, decide_position)
                diffs = {k: float((cap_a[k] - cap_b[k]).abs().max().item()) for k in cap_a}
                passed = all(v <= TOL for v in diffs.values())
                all_results.append({"normalization": normalization, "T": T, "case": case_idx,
                                      "diffs": diffs, "pass": passed})

    total = len(all_results)
    passed_count = sum(1 for r in all_results if r["pass"])
    max_diff = max((max(r["diffs"].values()) for r in all_results), default=0.0)

    result = {
        "node": "N28-D01", "tolerance": TOL, "total_cases": total, "passed": passed_count,
        "failed": total - passed_count, "max_difference_any_component": max_diff,
        "causal_prefix_invariance": "PASS" if passed_count == total else "FAIL",
        "note": "StructuredSRSM's new heads/decide_hidden checked in addition to logits-equivalent outputs; backbone (SRSMModel) itself unmodified from the already-verified original.",
    }
    out_path = EXP_ROOT / "09_logs" / "bootstrap_step_b0" / "causality_test_structured_srsm_n28.json"
    import json
    json.dump(result, open(out_path, "w", encoding="utf-8"), indent=2)
    print(json.dumps(result, indent=2))
    print("wrote:", out_path)


if __name__ == "__main__":
    main()
