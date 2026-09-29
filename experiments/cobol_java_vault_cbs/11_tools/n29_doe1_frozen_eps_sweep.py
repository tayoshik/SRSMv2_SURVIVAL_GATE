#!/usr/bin/env python3
"""DOE-1 - frozen eps_star sweep at DOE-0-derived empirical levels,
across the SAME stratified 47-example sample (not a single example,
per Section 43's "no pseudo-generalization from one pair"). Reuses ONE
forward pass per example (Q(i) does not depend on eps_star - only the
derived is_laminar boolean does), thresholding at multiple levels
post-hoc for efficiency.

Directly tests whether D061's single-example positional-step-function
finding (100% laminar early, 0% laminar late, at eps_star=0.003)
generalizes across a proper stratified sample, using levels derived
from DOE-0's empirical Q quantiles per Section 11 (not arbitrary
decimals).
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
Q_CHAR_PATH = DOE_ROOT / "01_Q_CHARACTERIZATION" / "DOE0_q_characterization.json"
OUT = DOE_ROOT / "02_FROZEN_SWEEP" / "DOE1_frozen_eps_sweep.json"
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


def main():
    doe0 = json.load(open(Q_CHAR_PATH))
    q = doe0["pooled_quantiles"]
    # Levels per Section 11: current control, Q95, Q75, Q50, Q25(~Q10 used
    # since Q25 alone doesn't separate cleanly from Q50 here), Q05.
    eps_levels = {"control_0.05": 0.05, "Q95": q["Q95"], "Q75": q["Q75"],
                  "Q50": q["Q50"], "Q10": q["Q10"], "Q05": q["Q05"], "Q01": q["Q01"]}
    print("eps_star levels (derived from DOE-0):", eps_levels, flush=True)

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
            sample.extend(rng.sample(exs, min(SAMPLE_PER_FAMILY, len(exs))))
        print(f"DOE-1 sample: {len(sample)} examples (same stratified sample as DOE-0)", flush=True)

        tokenizer = rebuild_tokenizer()
        config = SRSMConfigPresets.tiny()
        model = SafetyGatedSRSM(config, tokenizer.vocab_size)
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state"])
        model.eval()

        t0 = time.time()
        # level_name -> list of 10 decile buckets -> list of laminar bools (pooled across examples)
        pooled_decile = {name: [[] for _ in range(10)] for name in eps_levels}
        level_frac_laminar_overall = {name: [] for name in eps_levels}

        for i, ex in enumerate(sample):
            text = ex["rendered_input"]
            ids = tokenizer.encode(text)
            _CAPTURE.clear()
            with torch.no_grad():
                model(torch.tensor([ids]), len(ids) - 1)
            q_final = _CAPTURE[-1][0].tolist()
            T = len(q_final)

            for name, eps in eps_levels.items():
                is_lam = [v <= eps for v in q_final]
                level_frac_laminar_overall[name].append(sum(is_lam) / T)
                for pos, lam in enumerate(is_lam):
                    decile = min(9, int(pos * 10 / T))
                    pooled_decile[name][decile].append(lam)
            if (i + 1) % 10 == 0:
                print(f"  processed {i+1}/{len(sample)}", flush=True)

        elapsed = time.time() - t0
        print(f"DOE-1 elapsed: {elapsed:.1f}s", flush=True)

        results = {}
        for name in eps_levels:
            deciles = pooled_decile[name]
            decile_fracs = [(sum(d) / len(d)) if d else None for d in deciles]
            mean_frac_laminar = sum(level_frac_laminar_overall[name]) / len(level_frac_laminar_overall[name])
            # "step-ness": is it monotone non-increasing across deciles, and
            # does it show a clean high->low transition (not noisy)?
            valid = [f for f in decile_fracs if f is not None]
            is_monotone_nonincreasing = all(valid[j] >= valid[j + 1] - 1e-6 for j in range(len(valid) - 1))
            results[name] = {
                "eps_star": eps_levels[name], "mean_frac_laminar_across_examples": mean_frac_laminar,
                "decile_frac_laminar": decile_fracs, "is_monotone_nonincreasing_by_decile": is_monotone_nonincreasing,
            }
            print(f"{name} (eps={eps_levels[name]:.6f}): mean_frac_laminar={mean_frac_laminar:.4f} "
                  f"deciles={[round(f,3) if f is not None else None for f in decile_fracs]} "
                  f"monotone={is_monotone_nonincreasing}", flush=True)

        out = {"node": "DOE-1", "task": "FROZEN_EPS_STAR_SWEEP_STRATIFIED",
               "n_examples": len(sample), "eps_levels_derived_from": "DOE-0 pooled quantiles",
               "results": results, "elapsed_seconds": elapsed}
        DOE_ROOT.joinpath("02_FROZEN_SWEEP").mkdir(parents=True, exist_ok=True)
        json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
        print("wrote:", OUT)
    finally:
        restore_hook(orig)


if __name__ == "__main__":
    main()
