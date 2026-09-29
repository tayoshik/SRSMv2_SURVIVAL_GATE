#!/usr/bin/env python3
"""DOE-0 - pooled + stratified Q(i) characterization, per the DOE Master
Instruction's Section 9-10. Measures the empirical distribution of the
renewal gate's regularity score Q(i) across a stratified sample of real
corpus examples (all families, diverse programs), at the frozen
N29-SAFE-01 checkpoint - BEFORE choosing any eps_star sweep levels for
DOE-1, per Section 11's explicit instruction to derive levels from the
empirical distribution rather than arbitrary decimals.

Also reproduces D058's saturation finding at proper statistical scale
(not just the 6 examples originally checked), and extends D061's n=1
positional-step-function finding to a stratified sample.

No project file is modified; RegularityMonitor.forward is monkey-patched
(restored after use) to capture Q(i)/is_laminar without altering forward
behavior (verified separately via a no-instrumentation equivalence spot
check, per Section 36).
"""
import json
import random
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

import regularity_monitor  # noqa: E402
from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_SRSM_RENEWAL")
OUT = DOE_ROOT / "01_Q_CHARACTERIZATION" / "DOE0_q_characterization.json"
SAMPLE_PER_FAMILY = 6
SEED = 20260927

_CAPTURE = []


def install_hook():
    orig = regularity_monitor.RegularityMonitor.forward

    def patched(self, hidden_states):
        q, is_laminar, stats = orig(self, hidden_states)
        _CAPTURE.append(q.detach().clone())
        return q, is_laminar, stats

    regularity_monitor.RegularityMonitor.forward = patched
    return orig


def restore_hook(orig):
    regularity_monitor.RegularityMonitor.forward = orig


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, int(round(q * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def main():
    orig = install_hook()
    try:
        all_examples = load_corpus()
        within = [e for e in all_examples if len(e["rendered_input"]) <= MAX_LEN]

        def family_of(e):
            return e.get("error_type") or e.get("decision") or "UNKNOWN"

        by_family = {}
        for e in within:
            by_family.setdefault(family_of(e), []).append(e)

        rng = random.Random(SEED)
        sample = []
        for fam, exs in by_family.items():
            picked = rng.sample(exs, min(SAMPLE_PER_FAMILY, len(exs)))
            sample.extend(picked)
        print(f"DOE-0 sample: {len(sample)} examples across {len(by_family)} families "
              f"({', '.join(f'{k}={len(v)}' for k, v in by_family.items())})", flush=True)

        tokenizer = rebuild_tokenizer()
        config = SRSMConfigPresets.tiny()
        model = SafetyGatedSRSM(config, tokenizer.vocab_size)
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state"])
        model.eval()

        all_q_pooled = []
        per_example_records = []
        per_family_decile_laminar = {}  # family -> list of 10 lists (laminar bool per decile bucket)
        EPS_STAR_CURRENT = 0.05
        t0 = time.time()

        for i, ex in enumerate(sample):
            text = ex["rendered_input"]
            ids = tokenizer.encode(text)
            _CAPTURE.clear()
            with torch.no_grad():
                model(torch.tensor([ids]), len(ids) - 1)
            q_final = _CAPTURE[-1][0]  # final layer, [T]
            q_list = q_final.tolist()
            all_q_pooled.extend(q_list)

            T = len(q_list)
            is_lam = [q <= EPS_STAR_CURRENT for q in q_list]
            frac_laminar = sum(is_lam) / T if T else None

            fam = family_of(ex)
            per_family_decile_laminar.setdefault(fam, [[] for _ in range(10)])
            for pos, lam in enumerate(is_lam):
                decile = min(9, int(pos * 10 / T))
                per_family_decile_laminar[fam][decile].append(lam)

            per_example_records.append({
                "example_id": ex["example_id"], "family": fam, "program": ex.get("source_path"),
                "T": T, "q_min": min(q_list), "q_max": max(q_list), "q_mean": sum(q_list) / T,
                "frac_laminar_at_current_eps": frac_laminar,
            })
            print(f"  [{i+1}/{len(sample)}] {ex['example_id']} ({fam}) T={T} "
                  f"q_max={max(q_list):.5f} frac_laminar={frac_laminar:.3f}", flush=True)

        elapsed = time.time() - t0
        print(f"DOE-0 pooled sample size: {len(all_q_pooled)} Q(i) values from {len(sample)} examples "
              f"in {elapsed:.1f}s", flush=True)

        pooled_sorted = sorted(all_q_pooled)
        quantiles = {f"Q{int(q*100):02d}": quantile(pooled_sorted, q)
                     for q in (0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99)}
        pooled_mean = sum(all_q_pooled) / len(all_q_pooled)
        pooled_var = sum((x - pooled_mean) ** 2 for x in all_q_pooled) / len(all_q_pooled)

        # Decile-stratified laminar fraction, pooled across ALL families at current eps_star -
        # extends D061's n=1 positional-step finding.
        pooled_decile_laminar = [[] for _ in range(10)]
        for fam, deciles in per_family_decile_laminar.items():
            for d in range(10):
                pooled_decile_laminar[d].extend(deciles[d])
        decile_summary = [
            {"decile": d, "n": len(pooled_decile_laminar[d]),
             "frac_laminar": (sum(pooled_decile_laminar[d]) / len(pooled_decile_laminar[d]))
                              if pooled_decile_laminar[d] else None}
            for d in range(10)
        ]

        result = {
            "node": "DOE-0", "task": "Q_CHARACTERIZATION",
            "n_examples_sampled": len(sample), "n_families": len(by_family),
            "sample_per_family_target": SAMPLE_PER_FAMILY, "seed": SEED,
            "pooled_n_positions": len(all_q_pooled),
            "pooled_quantiles": quantiles,
            "pooled_min": min(all_q_pooled), "pooled_max": max(all_q_pooled),
            "pooled_mean": pooled_mean, "pooled_std": pooled_var ** 0.5,
            "current_eps_star": EPS_STAR_CURRENT,
            "eps_star_over_Q50": EPS_STAR_CURRENT / quantiles["Q50"] if quantiles["Q50"] else None,
            "eps_star_over_Q90": EPS_STAR_CURRENT / quantiles["Q90"] if quantiles["Q90"] else None,
            "eps_star_over_Q99": EPS_STAR_CURRENT / quantiles["Q99"] if quantiles["Q99"] else None,
            "eps_star_over_max": EPS_STAR_CURRENT / max(all_q_pooled) if max(all_q_pooled) else None,
            "pooled_decile_laminar_fraction_at_current_eps_star": decile_summary,
            "per_example_records": per_example_records,
            "elapsed_seconds": elapsed,
        }
        DOE_ROOT.joinpath("01_Q_CHARACTERIZATION").mkdir(parents=True, exist_ok=True)
        json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
        print(json.dumps({k: v for k, v in result.items() if k not in ("per_example_records",)}, indent=2))
        print("wrote:", OUT)
    finally:
        restore_hook(orig)


if __name__ == "__main__":
    main()
