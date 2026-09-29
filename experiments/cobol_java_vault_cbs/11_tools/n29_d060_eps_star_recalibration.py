#!/usr/bin/env python3
"""D060 - post-hoc eps_star recalibration sweep on the frozen N29-SAFE-01
checkpoint, per D059's identified next action. D058 found the renewal
gate (is_laminar = Q(i) <= eps_star) is completely saturated (100%
laminar) at the default eps_star=0.05, since this checkpoint's actual
Q(i) values never exceed ~0.008. This sweep asks: at what eps_star does
genuine (non-degenerate) laminar/turbulent variation emerge, and if it
does, does the resulting pattern correlate with anything about the
underlying text content (bearing on Success B), and does it change
decide_hidden's effective reachable window (bearing on Success A)?

No project file is modified and no retraining occurs - eps_star is a
plain float attribute on each RegularityMonitor instance, set directly
post-hoc on the frozen model for this diagnostic only.
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

import regularity_monitor  # noqa: E402
import renewal_kernel  # noqa: E402
from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D060_eps_star_recalibration.json"

# Sweep from far-above (current default) down to far-below the observed
# Q(i) range (D058: Q_max across 6 examples was 0.00498-0.00772).
EPS_STAR_SWEEP = [0.05, 0.01, 0.005, 0.003, 0.002, 0.001, 0.0005, 0.0001]

_CAPTURE_REG = []
_CAPTURE_RENEWAL = []


def install_hooks():
    orig_reg = regularity_monitor.RegularityMonitor.forward
    orig_ren = renewal_kernel.RenewalEventKernel.forward

    def patched_reg(self, hidden_states):
        q, is_laminar, stats = orig_reg(self, hidden_states)
        _CAPTURE_REG.append({"q": q.detach().clone(), "is_laminar": is_laminar.detach().clone()})
        return q, is_laminar, stats

    def patched_ren(self, is_laminar):
        mask, info = orig_ren(self, is_laminar)
        _CAPTURE_RENEWAL.append({"mask": mask.detach().clone(), "num_events": info["num_events"]})
        return mask, info

    regularity_monitor.RegularityMonitor.forward = patched_reg
    renewal_kernel.RenewalEventKernel.forward = patched_ren
    return orig_reg, orig_ren


def restore_hooks(orig_reg, orig_ren):
    regularity_monitor.RegularityMonitor.forward = orig_reg
    renewal_kernel.RenewalEventKernel.forward = orig_ren


def main():
    orig_reg, orig_ren = install_hooks()
    try:
        all_examples = load_corpus()
        wc_examples = [e for e in all_examples if e.get("error_type") == "WRONG_CONDITION"]
        base_example = next(e for e in wc_examples if e["example_id"] == "EX-002507")
        text = base_example["rendered_input"]

        tokenizer = rebuild_tokenizer()
        config = SRSMConfigPresets.tiny()
        model = SafetyGatedSRSM(config, tokenizer.vocab_size)
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state"])
        model.eval()

        ids = tokenizer.encode(text)
        input_ids = torch.tensor([ids], dtype=torch.long)
        decide_position = len(ids) - 1

        results = []
        for eps in EPS_STAR_SWEEP:
            for block in model.structured.model.blocks:
                block.attention.regularity.eps_star = eps

            _CAPTURE_REG.clear()
            _CAPTURE_RENEWAL.clear()
            with torch.no_grad():
                outputs, _ = model(input_ids, decide_position)

            final_is_laminar = _CAPTURE_REG[-1]["is_laminar"][0]
            frac_laminar = final_is_laminar.float().mean().item()
            final_mask = _CAPTURE_RENEWAL[-1]["mask"][0, 0]
            attended = final_mask[decide_position].nonzero(as_tuple=True)[0].tolist()
            min_attended = min(attended) if attended else None
            max_char_distance = decide_position - min_attended if min_attended is not None else None

            results.append({
                "eps_star": eps, "frac_laminar_final_layer": frac_laminar,
                "n_attended_by_decide": len(attended),
                "attended_range": [min_attended, max(attended)] if attended else None,
                "max_char_distance_reached": max_char_distance,
                "attended_is_contiguous": (max(attended) - min(attended) + 1 == len(attended)) if attended else None,
            })
            print(f"eps_star={eps}: frac_laminar={frac_laminar:.4f} n_attended={len(attended)} "
                  f"max_char_distance_reached={max_char_distance} contiguous={results[-1]['attended_is_contiguous']}", flush=True)

        # Restore default for cleanliness (not strictly needed - model discarded after this).
        for block in model.structured.model.blocks:
            block.attention.regularity.eps_star = 0.05

        result = {
            "node": "N29-D060", "task": "EPS_STAR_RECALIBRATION_SWEEP",
            "base_example_id": base_example["example_id"], "eps_star_sweep": EPS_STAR_SWEEP,
            "results": results,
            "interpretation": (
                "If frac_laminar drops below 1.0 and attended_is_contiguous becomes False at lower "
                "eps_star, this shows the renewal mechanism CAN produce genuine sparse (non-contiguous) "
                "event selection reaching further back than a fixed k-window, once properly calibrated - "
                "opening the door to re-testing Success A/B at a principled eps_star rather than the "
                "saturated default. If frac_laminar never drops meaningfully even at very low eps_star, "
                "or the attended set stays contiguous/local regardless, this would suggest the saturation "
                "is not simply an eps_star calibration artifact."
            ),
        }
        json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
        print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))
        print("wrote:", OUT)
    finally:
        restore_hooks(orig_reg, orig_ren)


if __name__ == "__main__":
    main()
