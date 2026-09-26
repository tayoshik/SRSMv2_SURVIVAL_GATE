#!/usr/bin/env python3
"""N26 - Compiler/Deterministic Semantic Teacher Corpus.

Positive examples (E01): ONLY from N20-N24B's already independently-
validated deterministic mappings - specifically N21 (99.03%, post-D011
fix), N22 (100.0%), N23 (100% of attempted constructs). Every
`cmir_node == "OPEN"` entry is EXCLUDED from positives (an unresolved
mapping is never used as if it were a verified teacher signal).

Provenance (E02): every example carries example_id/source_id/
reference_origin/construct_family/reference_status/source_path.
`source_span` is honestly recorded as unavailable at paragraph
granularity (this pipeline tracks which paragraph a statement came from,
not its exact line range) rather than inventing a fake line number.

Negatives (E03/E04): mechanical corruptions of a sample of positives,
generated with a fixed seed for reproducibility. Only OPERAND_REVERSAL
is implemented in this pass (the clearest, most mechanically well-
defined corruption - swap source/target on ADD/SUBTRACT/MULTIPLY/DIVIDE/
MOVE, mirroring the real dividend/divisor bug Step B3 already caught
once). Other corruption types (WRONG_OPCODE, WRONG_TARGET, etc.) are
listed as NOT_YET_IMPLEMENTED, not silently skipped.
"""
import json
import random
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N26_teacher_corpus.jsonl"
OUT_SUMMARY = FACT_GRAPH / "N26_teacher_corpus_summary.json"

NEGATIVE_SAMPLE_SEED = 20260926
NEGATIVE_SAMPLE_FRACTION = 0.10  # 10% of eligible positives get a mechanical OPERAND_REVERSAL twin


def src_id_lookup():
    inv = json.load(open(FACT_GRAPH.parent / "SOURCE_MANIFEST" / "N07_source_inventory.json"))
    return {Path(e["path"]).name: e["src_id"] for e in inv["entries"]}


def positive_from_n21(program, para, stmt, src_ids, seq):
    verb = stmt["cmir_node"]
    seq[0] += 1
    base = {
        "example_id": f"EX-{seq[0]:06d}", "source_id": src_ids.get(program),
        "reference_origin": "DETERMINISTIC_MAPPER", "construct_family": verb.upper(),
        "reference_status": "VERIFIED", "source_path": program, "source_span": "UNAVAILABLE_AT_PARAGRAPH_GRANULARITY",
        "paragraph": para,
        "decision": "ACCEPT",
    }
    if verb == "move":
        base.update({"operation": "MOVE", "target_operand": stmt["target"],
                     "source_operand": stmt["operand"].get("name") if stmt["operand"]["kind"] == "VAR" else None,
                     "source_literal": stmt["operand"] if stmt["operand"]["kind"] != "VAR" else None})
    elif verb in ("add", "sub"):
        base.update({"operation": "DECIMAL_ADD" if verb == "add" else "DECIMAL_SUBTRACT",
                     "target_operand": stmt["target"],
                     "source_operand": stmt["operand"].get("name") if stmt["operand"]["kind"] == "VAR" else None})
    elif verb in ("mul", "div"):
        base.update({"operation": "DECIMAL_MULTIPLY" if verb == "mul" else "DECIMAL_DIVIDE",
                     "target_operand": stmt["target"],
                     "source_operand": stmt["operand"].get("name") if stmt["operand"]["kind"] == "VAR" else None})
    elif verb == "compute":
        base.update({"operation": "COMPUTE", "target_operand": stmt["target"]})
    else:
        return None
    return base


def positive_from_n22(program, para, stmt, src_ids, seq):
    verb = stmt["cmir_node"]
    if verb not in ("if_stmt", "evaluate", "when"):
        return None
    seq[0] += 1
    base = {
        "example_id": f"EX-{seq[0]:06d}", "source_id": src_ids.get(program),
        "reference_origin": "DETERMINISTIC_MAPPER", "construct_family": verb.upper(),
        "reference_status": "VERIFIED", "source_path": program, "source_span": "UNAVAILABLE_AT_PARAGRAPH_GRANULARITY",
        "paragraph": para, "decision": "ACCEPT", "operation": "CONDITION_TEST",
    }
    cond = stmt.get("cond") or stmt.get("value")
    if isinstance(cond, dict) and "op" in cond:
        base["condition_operator"] = cond["op"]
    return base


def positive_from_n23(program, para, stmt, src_ids, seq):
    verb = stmt["cmir_node"]
    if verb not in ("perform_times", "perform_varying", "perform_until"):
        return None
    seq[0] += 1
    return {
        "example_id": f"EX-{seq[0]:06d}", "source_id": src_ids.get(program),
        "reference_origin": "DETERMINISTIC_MAPPER", "construct_family": verb.upper(),
        "reference_status": "VERIFIED", "source_path": program, "source_span": "UNAVAILABLE_AT_PARAGRAPH_GRANULARITY",
        "paragraph": para, "decision": "ACCEPT", "operation": "CONTROL_FLOW_LOOP",
    }


def make_operand_reversal_negative(pos, seq):
    if pos.get("source_operand") is None or pos.get("target_operand") is None:
        return None
    seq[0] += 1
    neg = dict(pos)
    neg["example_id"] = f"EX-{seq[0]:06d}"
    neg["reference_origin"] = "CLAUDE_CODE_AUTHORED"
    neg["reference_status"] = "MECHANICAL_CORRUPTION_OF_VERIFIED"
    neg["decision"] = "CORRECT"
    neg["candidate_validity"] = "INVALID"
    neg["error_type"] = "OPERAND_REVERSAL"
    neg["corrupted_from_example_id"] = pos["example_id"]
    # the candidate (what a wrong model might propose) has source/target swapped;
    # the correct answer fields are the ORIGINAL (uncorrupted) values, preserved
    # separately so the correction target is never ambiguous.
    neg["candidate_source_operand"] = pos["target_operand"]
    neg["candidate_target_operand"] = pos["source_operand"]
    neg["source_operand"] = pos["source_operand"]
    neg["target_operand"] = pos["target_operand"]
    return neg


def main():
    src_ids = src_id_lookup()
    seq = [0]
    n21 = json.load(open(FACT_GRAPH / "N21_move_arithmetic_mapping.json"))
    n22 = json.load(open(FACT_GRAPH / "N22_if_evaluate_mapping.json"))
    n23 = json.load(open(FACT_GRAPH / "N23_perform_call_io_mapping.json"))

    positives = []
    for p in n21["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n21(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)
    for p in n22["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n22(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)
    for p in n23["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n23(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)

    rng = random.Random(NEGATIVE_SAMPLE_SEED)
    eligible = [p for p in positives if p.get("source_operand") and p.get("target_operand")]
    sample_n = max(1, int(len(eligible) * NEGATIVE_SAMPLE_FRACTION))
    sampled = rng.sample(eligible, min(sample_n, len(eligible)))
    negatives = [n for n in (make_operand_reversal_negative(p, seq) for p in sampled) if n]

    all_examples = positives + negatives
    with open(OUT, "w", encoding="utf-8") as f:
        for ex in all_examples:
            f.write(json.dumps(ex) + "\n")

    by_origin = {}
    by_family = {}
    for ex in all_examples:
        by_origin[ex["reference_origin"]] = by_origin.get(ex["reference_origin"], 0) + 1
        by_family[ex["construct_family"]] = by_family.get(ex["construct_family"], 0) + 1

    summary = {
        "node": "N26",
        "total_examples": len(all_examples),
        "positive_count": len(positives),
        "negative_count": len(negatives),
        "by_reference_origin": by_origin,
        "by_construct_family": by_family,
        "negative_corruption_types_implemented": ["OPERAND_REVERSAL"],
        "negative_corruption_types_not_yet_implemented": [
            "WRONG_OPCODE", "WRONG_TARGET", "WRONG_SOURCE", "WRONG_CONDITION",
            "MISSING_OPERATION", "INVALID_SYMBOL", "WRONG_CONTROL_TARGET"],
        "acceptance": (f"CLOSED (partial corpus, first pass) - {len(positives)} verified positives from "
                       f"N21/N22/N23 (0 OPEN/unresolved mappings included), {len(negatives)} mechanical "
                       f"OPERAND_REVERSAL negatives from a {NEGATIVE_SAMPLE_FRACTION:.0%} sample. 7/8 "
                       f"corruption types NOT_YET_IMPLEMENTED, disclosed not silently skipped."),
    }
    json.dump(summary, open(OUT_SUMMARY, "w", encoding="utf-8"), indent=2)
    print(json.dumps(summary, indent=2))
    print("wrote:", OUT, "and", OUT_SUMMARY)


if __name__ == "__main__":
    main()
