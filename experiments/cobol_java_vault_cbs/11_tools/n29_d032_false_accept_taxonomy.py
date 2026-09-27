#!/usr/bin/env python3
"""D032 - False-Accept taxonomy: decompose the unsafe example set U into
M (caught by the margin gate), V (caught by V1), and the residual
U \\ (M union V) that survives BOTH safety mechanisms - then classify
that residual by error_type/construct_family to separate
"deterministic-rule candidate" (a future V2-V7 rule could plausibly
catch it) from "genuine AI-semantic residual" (needs actual semantic
reasoning, not a simple existence/type check).

Per the user's relayed review after D031/D031b. Uses the FROZEN
N29-SAFE-01 checkpoint and D029's already-frozen FAR<=0.10 threshold -
no retraining, no new threshold search.

M = unsafe examples the margin gate REJECTS (margin < tau, i.e.
    correctly predicted NOT_SAFE_TO_ACCEPT)
V = unsafe examples V1 REJECTS (a rendered candidate symbol does not
    exist in the program's real symbol table)
U = all truly-unsafe (NOT_SAFE_TO_ACCEPT) evaluable examples
"""
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

from config_presets import SRSMConfigPresets  # noqa: E402
from n28_train_structured import load_corpus  # noqa: E402
from n26_teacher_corpus_builder import fields_by_program_lookup  # noqa: E402
from n29_safe01_model import SafetyGatedSRSM, decision_to_safety_labels  # noqa: E402
from n29_safe01_train import CKPT_PATH, MAX_LEN  # noqa: E402
from n29_safe01_eval import rebuild_tokenizer  # noqa: E402
from n29_d029_risk_coverage import compute_margins  # noqa: E402
from n29_d031_validator_gate import v1_symbol_exists  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
D029_RESULT = FACT_GRAPH / "N29_D029_risk_coverage.json"
OUT = FACT_GRAPH / "N29_D032_false_accept_taxonomy.json"


def decompose(records, examples_by_id, fields_by_program, tau):
    regions = {"M_and_V": [], "M_only": [], "V_only": [], "neither": []}
    for r in records:
        ex = examples_by_id[r["example_id"]]
        true_safety, _ = decision_to_safety_labels(ex.get("decision"))
        if true_safety != "NOT_SAFE_TO_ACCEPT":
            continue
        in_M = r["margin"] < tau  # margin gate correctly rejects (predicts NOT_SAFE)
        in_V = v1_symbol_exists(ex, fields_by_program) == 0  # V1 correctly rejects
        record = {"example_id": ex["example_id"], "error_type": ex.get("error_type"),
                  "construct_family": ex.get("construct_family"), "source_path": ex.get("source_path"),
                  "margin": r["margin"], "in_M": in_M, "in_V": in_V}
        if in_M and in_V:
            regions["M_and_V"].append(record)
        elif in_M:
            regions["M_only"].append(record)
        elif in_V:
            regions["V_only"].append(record)
        else:
            regions["neither"].append(record)
    return regions


def classify_residual(residual):
    """First-pass taxonomy using fields actually available in this
    corpus (error_type, construct_family). Deeper categories ChatGPT
    proposed (qualification, COPYBOOK_context, CALL_context, dataflow/
    controlflow/runtime_inconsistency) are NOT distinguishable with
    current infrastructure - disclosed explicitly, not silently
    approximated."""
    by_error_type = {}
    by_construct_family = {}
    by_program = {}
    for r in residual:
        by_error_type[r["error_type"]] = by_error_type.get(r["error_type"], 0) + 1
        by_construct_family[r["construct_family"]] = by_construct_family.get(r["construct_family"], 0) + 1
        by_program[r["source_path"]] = by_program.get(r["source_path"], 0) + 1
    return {"by_error_type": by_error_type, "by_construct_family": by_construct_family,
            "by_program": by_program, "n": len(residual)}


def main():
    d029 = json.load(open(D029_RESULT))
    tau = d029["operating_points_by_far_ceiling"]["FAR<=0.1"]["tau"]
    print(f"Using frozen tau (FAR<=0.10, from D029): {tau}", flush=True)

    ckpt = torch.load(CKPT_PATH, map_location="cpu")
    tokenizer = rebuild_tokenizer()
    config = SRSMConfigPresets.tiny()
    model = SafetyGatedSRSM(config, tokenizer.vocab_size)
    for block in model.structured.model.blocks:
        block.attention.normalization = "softmax"
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    fields_by_program = fields_by_program_lookup()
    all_examples = load_corpus()
    examples_by_id = {e["example_id"]: e for e in all_examples}

    output = {}
    for split_name in ("validation", "test"):
        split_examples = [e for e in all_examples if e.get("split") == split_name]
        records = compute_margins(model, tokenizer, split_examples, MAX_LEN)
        regions = decompose(records, examples_by_id, fields_by_program, tau)
        n_total_unsafe = sum(len(v) for v in regions.values())
        residual_taxonomy = classify_residual(regions["neither"])
        output[split_name] = {
            "n_unsafe_total": n_total_unsafe,
            "region_counts": {k: len(v) for k, v in regions.items()},
            "region_fractions": {k: (len(v) / n_total_unsafe if n_total_unsafe else None) for k, v in regions.items()},
            "residual_taxonomy": residual_taxonomy,
            "residual_examples": regions["neither"],
        }
        print(f"=== {split_name} ===", flush=True)
        print(json.dumps({k: v for k, v in output[split_name].items() if k != "residual_examples"}, indent=2), flush=True)

    out = {"node": "N29-D032", "task": "FALSE_ACCEPT_TAXONOMY",
           "frozen_tau_source": "D029 FAR<=0.10 operating point",
           "disclosed_scope_limitation": (
               "Only error_type/construct_family/source_path are distinguishable with "
               "current corpus fields. Deeper semantic categories (qualification ambiguity, "
               "COPYBOOK context, CALL context, dataflow/controlflow/runtime inconsistency) "
               "are NOT yet tracked as separate fields - would require new instrumentation, "
               "not approximated here."
           ),
           "results": output}
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
