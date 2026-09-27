#!/usr/bin/env python3
"""D033-A - Static upper-bound analysis: how much of WRONG_TARGET/
WRONG_SOURCE could a pure PIC/type-compatibility check (V6) catch?

Per the user's relayed review after D032: before implementing V6,
statically estimate its theoretical ceiling using ONLY COBOL PIC
semantics already in N09 - no model, no training, no threshold search,
no inspection of which specific examples survive D030's test split.
Run over the ENTIRE WRONG_TARGET/WRONG_SOURCE population (train+val+
test combined) since this is a structural/type-comparison statistic,
not a tuned decision - it characterizes the corruption population
itself, matching Section 16's "build validators from COBOL semantics
only" rule.

For each WRONG_TARGET/WRONG_SOURCE example, compares the PIC category
of the TRUE symbol vs the CANDIDATE (substituted) symbol:
  - "wrong_type": different PIC kind (DECIMAL vs STRING) or group-vs-
    elementary mismatch - a pure type/PIC validator COULD plausibly
    catch this.
  - "same_type_different_symbol": same PIC kind and structural category
    (both DECIMAL with comparable signedness, or both STRING) but a
    DIFFERENT symbol - a pure type validator CANNOT distinguish this
    from a valid substitution; this is the "hard negative" tier
    requiring actual semantic/relational reasoning (SRSM's real target).
  - "unresolvable": missing field data (COPYBOOK-external or lookup
    failure) - disclosed as OPEN, not guessed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n28_render_corpus_inputs import build_paragraph_cache  # noqa: E402

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N29_D033A_wrong_target_subtype_analysis.json"


def pic_category(field):
    """Coarse structural category from N09's own PIC representation -
    no invented categories, only what N09 already distinguishes."""
    if field is None:
        return None
    if field.get("pic") is None:
        return "GROUP"
    kind = field["pic"]["kind"]
    if kind == "DECIMAL":
        signed = "SIGNED" if field["pic"].get("signed") else "UNSIGNED"
        return f"DECIMAL_{signed}"
    return "STRING"


def classify_pair(true_field, candidate_field):
    if true_field is None or candidate_field is None:
        return "unresolvable"
    true_cat = pic_category(true_field)
    cand_cat = pic_category(candidate_field)
    if true_cat != cand_cat:
        return "wrong_type"
    return "same_type_different_symbol"


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    _, field_by_name = build_paragraph_cache(n09)

    examples = [json.loads(l) for l in open(FACT_GRAPH / "N26_teacher_corpus.jsonl")]
    relevant = [e for e in examples if e.get("error_type") in ("WRONG_TARGET", "WRONG_SOURCE")]
    print(f"total WRONG_TARGET/WRONG_SOURCE examples: {len(relevant)}", flush=True)

    results_by_type = {}
    for ex in relevant:
        error_type = ex["error_type"]
        program = ex.get("source_path")
        fields = field_by_name.get(program, {})
        if error_type == "WRONG_TARGET":
            true_name, cand_name = ex.get("target_operand"), ex.get("candidate_target_operand")
        else:
            true_name, cand_name = ex.get("source_operand"), ex.get("candidate_source_operand")
        true_field = fields.get(true_name)
        cand_field = fields.get(cand_name)
        subtype = classify_pair(true_field, cand_field)
        results_by_type.setdefault(error_type, {"wrong_type": 0, "same_type_different_symbol": 0, "unresolvable": 0})
        results_by_type[error_type][subtype] += 1

    summary = {"node": "N29-D033A", "task": "STATIC_PIC_TYPE_UPPER_BOUND_ANALYSIS",
               "method": "COBOL PIC semantics from N09 only - no model, no training, no test-derived tuning",
               "n_total_relevant": len(relevant), "results_by_error_type": results_by_type}

    for et, counts in results_by_type.items():
        total = sum(counts.values())
        theoretical_catchable = counts["wrong_type"]
        summary.setdefault("upper_bound_fraction", {})[et] = {
            "wrong_type_fraction": theoretical_catchable / total if total else None,
            "same_type_fraction (V6 CANNOT help here)": counts["same_type_different_symbol"] / total if total else None,
            "unresolvable_fraction": counts["unresolvable"] / total if total else None,
            "n": total,
        }

    json.dump(summary, open(OUT, "w", encoding="utf-8"), indent=2)
    print(json.dumps(summary, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
