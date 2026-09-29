#!/usr/bin/env python3
"""DOE-2 - Semantic Relevance Alignment, per the user's explicit
position-matched design. Tests whether renewal-event selection favors
decision-critical content over position-matched, semantically
irrelevant content, AFTER controlling for sequence position (which
DOE-1 showed dominates the pooled pattern).

2 (relevance: CRITICAL/CONTROL) x 2 (position: EARLY/LATE) x
3 (eps_star: Q75/Q50/Q10) = 12 conditions, blocked by example
(repeated-measures across the same base examples).

No retraining, no architecture change - frozen N29-SAFE-01 checkpoint,
DOE-1-calibrated eps_star levels.
"""
import json
import random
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

DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_SRSM_RENEWAL")
OUT = DOE_ROOT / "04_RUNS" / "DOE2_semantic_relevance_alignment.json"

EPS_LEVELS = {"Q75": 0.006733609829097986, "Q50": 0.004641503561288118, "Q10": 0.0012275385670363903}
FILLER = "x" * 30  # fixed trailing distance from span to <DECIDE> for the LATE placement

# CRITICAL: the real decision-bearing tag. CONTROL: length-matched,
# never-referenced tag - same key length (19 chars incl '='), same
# value alphabet, structurally identical, semantically inert.
CRITICAL_KEY = "condition_operator="  # 19 chars
CONTROL_KEY = "unused_debug_marker="  # 20 chars (closest natural-looking match)
assert len(CONTROL_KEY) - len(CRITICAL_KEY) <= 1, "keys must be length-matched within 1 char"

_CAPTURE_REG = []
_CAPTURE_RENEWAL = []


def install_hooks():
    orig_reg = regularity_monitor.RegularityMonitor.forward
    orig_ren = renewal_kernel.RenewalEventKernel.forward

    def patched_reg(self, hs):
        q, is_lam, st = orig_reg(self, hs)
        _CAPTURE_REG.append(q.detach().clone())
        return q, is_lam, st

    def patched_ren(self, is_lam):
        mask, info = orig_ren(self, is_lam)
        _CAPTURE_RENEWAL.append(mask.detach().clone())
        return mask, info

    regularity_monitor.RegularityMonitor.forward = patched_reg
    renewal_kernel.RenewalEventKernel.forward = patched_ren
    return orig_reg, orig_ren


def restore_hooks(orig_reg, orig_ren):
    regularity_monitor.RegularityMonitor.forward = orig_reg
    renewal_kernel.RenewalEventKernel.forward = orig_ren


def build_variant(prefix_before, suffix_after, key, value, position):
    """position in ('EARLY','LATE'). EARLY: span right after <COBOL>.
    LATE: span right before <DECIDE>, fixed distance via FILLER."""
    span = f"{key}{value}"
    if position == "EARLY":
        # prefix_before already ends right after "<COBOL>\n"
        return prefix_before + span + "\n" + suffix_after, len(prefix_before), len(prefix_before) + len(span)
    else:
        text = suffix_after.rstrip("\n") if suffix_after.endswith("\n") else suffix_after
        full = prefix_before + text + span + f" {FILLER}\n<DECIDE>"
        span_start = len(prefix_before) + len(text)
        return full, span_start, span_start + len(span)


def run_forward(model, tokenizer, text, max_len):
    if len(text) > max_len:
        return None
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    _CAPTURE_REG.clear()
    _CAPTURE_RENEWAL.clear()
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    final_mask = _CAPTURE_RENEWAL[-1][0, 0]
    attended = set(final_mask[decide_position].nonzero(as_tuple=True)[0].tolist())
    return outputs, attended, decide_position


def main():
    orig_reg, orig_ren = install_hooks()
    try:
        all_examples = load_corpus()
        wc_examples = [e for e in all_examples if e.get("error_type") == "WRONG_CONDITION"]
        # Same 6-example set used throughout D052-D061 for continuity.
        base_examples = [e for e in wc_examples if len(e["rendered_input"]) <= 1000][:6]
        print(f"DOE-2 blocking examples: {[e['example_id'] for e in base_examples]}", flush=True)

        tokenizer = rebuild_tokenizer()
        config = SRSMConfigPresets.tiny()
        model = SafetyGatedSRSM(config, tokenizer.vocab_size)
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state"])
        model.eval()

        records = []
        for ex in base_examples:
            text = ex["rendered_input"]
            cobol_end = text.find("</COBOL>")
            after_cobol_tag = text.find("<COBOL>") + len("<COBOL>\n")
            prefix_before = text[:after_cobol_tag]
            rest_after_cobol_open = text[after_cobol_tag:]

            for relevance, key in (("CRITICAL", CRITICAL_KEY), ("CONTROL", CONTROL_KEY)):
                for position in ("EARLY", "LATE"):
                    pos_text, span_start, span_end = build_variant(prefix_before, rest_after_cobol_open, key, "A", position)
                    neg_text, _, _ = build_variant(prefix_before, rest_after_cobol_open, key, "B", position)

                    for eps_name, eps in EPS_LEVELS.items():
                        for block in model.structured.model.blocks:
                            block.attention.regularity.eps_star = eps

                        r_pos = run_forward(model, tokenizer, pos_text, MAX_LEN)
                        r_neg = run_forward(model, tokenizer, neg_text, MAX_LEN)
                        if r_pos is None or r_neg is None:
                            continue
                        out_pos, attended_pos, decide_pos = r_pos
                        out_neg, attended_neg, decide_neg = r_neg

                        span_positions = set(range(span_start, span_end))
                        selected_pos = bool(span_positions & attended_pos)
                        selected_neg = bool(span_positions & attended_neg)
                        selected = selected_pos or selected_neg  # span selected in EITHER variant's mask

                        hidden_dist = (out_pos["decide_hidden"] - out_neg["decide_hidden"]).norm().item()

                        records.append({
                            "example_id": ex["example_id"], "relevance": relevance, "position": position,
                            "eps_level": eps_name, "eps_star": eps, "selected": selected,
                            "hidden_dist": hidden_dist,
                        })
            print(f"  done: {ex['example_id']}", flush=True)

        for block in model.structured.model.blocks:
            block.attention.regularity.eps_star = 0.05  # restore default

        # Aggregate: SRA (selection) and hidden_dist DID.
        def mean(vals):
            return sum(vals) / len(vals) if vals else None

        summary_by_cell = {}
        for r in records:
            key = (r["relevance"], r["position"], r["eps_level"])
            summary_by_cell.setdefault(key, {"selected": [], "hidden_dist": []})
            summary_by_cell[key]["selected"].append(1.0 if r["selected"] else 0.0)
            summary_by_cell[key]["hidden_dist"].append(r["hidden_dist"])

        cell_means = {}
        for key, vals in summary_by_cell.items():
            cell_means[key] = {"mean_selected": mean(vals["selected"]), "mean_hidden_dist": mean(vals["hidden_dist"]),
                                "n": len(vals["selected"])}

        sra_by_eps_position = {}
        did_by_eps = {}
        for eps_name in EPS_LEVELS:
            for position in ("EARLY", "LATE"):
                crit = cell_means.get(("CRITICAL", position, eps_name), {})
                ctrl = cell_means.get(("CONTROL", position, eps_name), {})
                if crit.get("mean_selected") is not None and ctrl.get("mean_selected") is not None:
                    sra_by_eps_position[f"{eps_name}_{position}"] = {
                        "SRA_selection": crit["mean_selected"] - ctrl["mean_selected"],
                        "SRA_hidden_dist_diff": crit["mean_hidden_dist"] - ctrl["mean_hidden_dist"],
                    }
            crit_e = cell_means.get(("CRITICAL", "EARLY", eps_name), {}).get("mean_selected")
            crit_l = cell_means.get(("CRITICAL", "LATE", eps_name), {}).get("mean_selected")
            ctrl_e = cell_means.get(("CONTROL", "EARLY", eps_name), {}).get("mean_selected")
            ctrl_l = cell_means.get(("CONTROL", "LATE", eps_name), {}).get("mean_selected")
            if None not in (crit_e, crit_l, ctrl_e, ctrl_l):
                did_by_eps[eps_name] = {
                    "DID_selection": (crit_e - crit_l) - (ctrl_e - ctrl_l),
                    "critical_early": crit_e, "critical_late": crit_l,
                    "control_early": ctrl_e, "control_late": ctrl_l,
                }
            hd_crit_e = cell_means.get(("CRITICAL", "EARLY", eps_name), {}).get("mean_hidden_dist")
            hd_crit_l = cell_means.get(("CRITICAL", "LATE", eps_name), {}).get("mean_hidden_dist")
            hd_ctrl_e = cell_means.get(("CONTROL", "EARLY", eps_name), {}).get("mean_hidden_dist")
            hd_ctrl_l = cell_means.get(("CONTROL", "LATE", eps_name), {}).get("mean_hidden_dist")
            if None not in (hd_crit_e, hd_crit_l, hd_ctrl_e, hd_ctrl_l):
                did_by_eps[eps_name]["DID_hidden_dist"] = (hd_crit_e - hd_crit_l) - (hd_ctrl_e - hd_ctrl_l)

        result = {
            "node": "DOE-2", "task": "SEMANTIC_RELEVANCE_ALIGNMENT",
            "n_base_examples": len(base_examples), "eps_levels": EPS_LEVELS,
            "critical_key": CRITICAL_KEY, "control_key": CONTROL_KEY,
            "cell_means": {f"{k[0]}_{k[1]}_{k[2]}": v for k, v in cell_means.items()},
            "SRA_by_eps_position": sra_by_eps_position,
            "DID_by_eps": did_by_eps,
            "full_records": records,
        }
        DOE_ROOT.joinpath("04_RUNS").mkdir(parents=True, exist_ok=True)
        json.dump(result, open(OUT, "w", encoding="utf-8"), indent=2)
        print(json.dumps({k: v for k, v in result.items() if k != "full_records"}, indent=2))
        print("wrote:", OUT)
    finally:
        restore_hooks(orig_reg, orig_ren)


if __name__ == "__main__":
    main()
