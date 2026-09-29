#!/usr/bin/env python3
"""D055 - white-box audit of SRSM's renewal-event mechanism, per the
user's explicit mechanistic roadmap: trace input -> regularity signal
(Q, causal FFT tail-energy) -> is_laminar (renewal event detection) ->
renewal mask (event selection) -> attention/state propagation ->
decide_hidden, to determine WHY context gates perturbation sensitivity
by up to 6.5 million-fold (D054).

Audits the CURRENT causal implementation specifically (RegularityMonitor
defaults to fft_mode="causal_reference", the already-fixed, provably
causal implementation - not the deprecated "legacy_global" whole-
sequence FFT leak documented in this repo's own causality audit).

Monkey-patches RegularityMonitor.forward and RenewalEventKernel.forward
(restored after use) to capture is_laminar and the renewal attention
mask per layer during real forward passes - no project file is
modified, this is a read-only instrumentation technique.

Tests the specific mechanistic questions raised:
  1. Does is_laminar (event pattern) itself differ between a positive
     and its matched negative, per layer?
  2. Does the perturbation position ever become/cease-to-be a laminar
     event?
  3. Does decide_position's renewal-mask ROW (which positions it
     attends to) differ between positive/negative?
  4. Is there a qualitative difference between a near-zero-sensitivity
     case and a high-sensitivity case in terms of (1)-(3)?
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
OUT = FACT_GRAPH / "N29_D055_whitebox_renewal_audit.json"

_CAPTURE_REG = []
_CAPTURE_RENEWAL = []


def install_hooks():
    orig_reg_forward = regularity_monitor.RegularityMonitor.forward
    orig_renewal_forward = renewal_kernel.RenewalEventKernel.forward

    def patched_reg_forward(self, hidden_states):
        q, is_laminar, stats = orig_reg_forward(self, hidden_states)
        _CAPTURE_REG.append({"layer_id": id(self), "q": q.detach().clone(),
                              "is_laminar": is_laminar.detach().clone(), "eps_star": self.eps_star})
        return q, is_laminar, stats

    def patched_renewal_forward(self, is_laminar):
        mask, info = orig_renewal_forward(self, is_laminar)
        _CAPTURE_RENEWAL.append({"layer_id": id(self), "mask": mask.detach().clone(),
                                  "num_events": info["num_events"]})
        return mask, info

    regularity_monitor.RegularityMonitor.forward = patched_reg_forward
    renewal_kernel.RenewalEventKernel.forward = patched_renewal_forward
    return orig_reg_forward, orig_renewal_forward


def restore_hooks(orig_reg_forward, orig_renewal_forward):
    regularity_monitor.RegularityMonitor.forward = orig_reg_forward
    renewal_kernel.RenewalEventKernel.forward = orig_renewal_forward


def run_traced(model, tokenizer, text, max_len):
    _CAPTURE_REG.clear()
    _CAPTURE_RENEWAL.clear()
    ids = tokenizer.encode(text)
    input_ids = torch.tensor([ids], dtype=torch.long)
    decide_position = len(ids) - 1
    with torch.no_grad():
        outputs, _ = model(input_ids, decide_position)
    reg_trace = [dict(r) for r in _CAPTURE_REG]
    renewal_trace = [dict(r) for r in _CAPTURE_RENEWAL]
    return outputs, reg_trace, renewal_trace, decide_position, len(ids)


def compare_case(model, tokenizer, pos_text, neg_text, max_len, label):
    out_pos, reg_pos, ren_pos, decide_pos, len_pos = run_traced(model, tokenizer, pos_text, max_len)
    out_neg, reg_neg, ren_neg, decide_neg, len_neg = run_traced(model, tokenizer, neg_text, max_len)

    hidden_dist = (out_pos["decide_hidden"] - out_neg["decide_hidden"]).norm().item()

    per_layer = []
    for layer_idx in range(len(reg_pos)):
        is_lam_pos = reg_pos[layer_idx]["is_laminar"][0]  # [T]
        is_lam_neg = reg_neg[layer_idx]["is_laminar"][0]
        # is_laminar may have different lengths if pos/neg render to
        # different token counts (they usually don't here, by design,
        # but check defensively)
        min_len = min(is_lam_pos.shape[0], is_lam_neg.shape[0])
        laminar_diff_positions = (is_lam_pos[:min_len] != is_lam_neg[:min_len]).nonzero(as_tuple=True)[0].tolist()

        mask_pos = ren_pos[layer_idx]["mask"][0, 0]  # [T, T]
        mask_neg = ren_neg[layer_idx]["mask"][0, 0]
        decide_row_pos = mask_pos[min(decide_pos, mask_pos.shape[0] - 1)]
        decide_row_neg = mask_neg[min(decide_neg, mask_neg.shape[0] - 1)]
        min_row_len = min(decide_row_pos.shape[0], decide_row_neg.shape[0])
        decide_row_differs = bool((decide_row_pos[:min_row_len] != decide_row_neg[:min_row_len]).any().item())
        n_attended_pos = int(decide_row_pos.sum().item())
        n_attended_neg = int(decide_row_neg.sum().item())

        per_layer.append({
            "layer": layer_idx,
            "n_laminar_diff_positions": len(laminar_diff_positions),
            "laminar_diff_positions_sample": laminar_diff_positions[:10],
            "num_events_pos": reg_pos[layer_idx].get("q") is not None and ren_pos[layer_idx]["num_events"],
            "num_events_neg": ren_neg[layer_idx]["num_events"],
            "decide_position_attention_row_differs": decide_row_differs,
            "n_attended_by_decide_pos": n_attended_pos,
            "n_attended_by_decide_neg": n_attended_neg,
        })

    return {
        "label": label, "hidden_dist": hidden_dist,
        "len_pos": len_pos, "len_neg": len_neg,
        "decide_position_pos": decide_pos, "decide_position_neg": decide_neg,
        "per_layer": per_layer,
    }


def main():
    orig_reg, orig_ren = install_hooks()
    try:
        all_examples = load_corpus()
        wc_examples = [e for e in all_examples if e.get("error_type") == "WRONG_CONDITION"]
        by_id = {e["example_id"]: e for e in all_examples}

        tokenizer = rebuild_tokenizer()
        config = SRSMConfigPresets.tiny()
        model = SafetyGatedSRSM(config, tokenizer.vocab_size)
        for block in model.structured.model.blocks:
            block.attention.normalization = "softmax"
        ckpt = torch.load(CKPT_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state"])
        model.eval()

        # Case A: RECONSTRUCT the exact D048 zero-collapse rendering
        # (pre-D049-reorder: condition_operator BEFORE condition_left/
        # right) - the CURRENT live corpus already has D049's fix
        # applied (operator LAST), so this must be rebuilt explicitly by
        # reversing that specific reordering on real corpus text.
        import re as _re

        def to_pre_d049_rendering(text_):
            m = _re.search(r"condition_left=(\S+) condition_right=(\S+) condition_operator=(\S+)", text_)
            if not m:
                return None
            left, right, op = m.group(1), m.group(2), m.group(3)
            old_frag = f"condition_operator={op} condition_left={left} condition_right={right}"
            return text_[:m.start()] + old_frag + text_[m.end():]

        zero_case = None
        for e in wc_examples:
            pos_id = e.get("corrupted_from_example_id")
            pos = by_id.get(pos_id)
            if pos is None:
                continue
            pos_old = to_pre_d049_rendering(pos["rendered_input"])
            neg_old = to_pre_d049_rendering(e["rendered_input"])
            if pos_old and neg_old and len(pos_old) <= MAX_LEN and len(neg_old) <= MAX_LEN:
                zero_case = (pos_old, neg_old, e["example_id"])
                break

        # Case B: the D052/D054 synthetic magnitude-sweep case with the
        # LARGEST observed hidden_dist (EX-002507's context, L=16).
        base_example = next(e for e in wc_examples if e["example_id"] == "EX-002507")
        text = base_example["rendered_input"]
        anchor = text.rfind("<CANDIDATE>")
        prefix_context = text[:anchor] + "<CANDIDATE> operation=CONDITION_TEST "
        L = 16
        filler = "x" * 30
        high_pos = prefix_context + ("A" * L) + f" {filler}\n<DECIDE>"
        high_neg = prefix_context + ("B" * L) + f" {filler}\n<DECIDE>"

        # Case C: real WRONG_OPCODE pair (D050's EX-002296), which showed
        # substantial hidden_dist (7.53) despite the corrupted field being
        # OUTSIDE the final-layer attended window - tests whether
        # multi-hop/earlier-layer propagation explains this, per Section
        # 27's earliest-divergence principle (trace ALL layers, not just
        # the last).
        wo_examples = [e for e in all_examples if e.get("error_type") == "WRONG_OPCODE"]
        wo_neg = next(e for e in wo_examples if len(e["rendered_input"]) <= MAX_LEN
                       and e.get("corrupted_from_example_id") in by_id)
        wo_pos = by_id[wo_neg["corrupted_from_example_id"]]

        results = []
        if zero_case:
            results.append(compare_case(model, tokenizer, zero_case[0], zero_case[1], MAX_LEN,
                                          f"RECONSTRUCTED_PRE_D049_ZERO_COLLAPSE_CASE ({zero_case[2]})"))
        else:
            print("WARNING: no valid pre-D049 zero-collapse reconstruction found", flush=True)
        results.append(compare_case(model, tokenizer, high_pos, high_neg, MAX_LEN,
                                      "HIGH_SENSITIVITY_CASE (synthetic, EX-002507 context, L=16)"))
        results.append(compare_case(model, tokenizer, wo_pos["rendered_input"], wo_neg["rendered_input"], MAX_LEN,
                                      f"CROSS_FAMILY_WRONG_OPCODE_CASE ({wo_neg['example_id']}, D050 hidden_dist=7.53)"))

        for r in results:
            print(f"=== {r['label']} ===", flush=True)
            print(f"hidden_dist={r['hidden_dist']:.6f}", flush=True)
            for layer_info in r["per_layer"]:
                print(f"  layer={layer_info['layer']} n_laminar_diff={layer_info['n_laminar_diff_positions']} "
                      f"decide_row_differs={layer_info['decide_position_attention_row_differs']} "
                      f"n_attended(pos/neg)={layer_info['n_attended_by_decide_pos']}/{layer_info['n_attended_by_decide_neg']} "
                      f"num_events(pos/neg)={layer_info['num_events_pos']}/{layer_info['num_events_neg']}", flush=True)

        json.dump({"node": "N29-D055", "task": "WHITEBOX_RENEWAL_MECHANISM_AUDIT", "results": results},
                   open(OUT, "w", encoding="utf-8"), indent=2)
        print("wrote:", OUT)
    finally:
        restore_hooks(orig_reg, orig_ren)


if __name__ == "__main__":
    main()
