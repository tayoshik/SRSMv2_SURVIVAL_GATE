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

OPEN examples (follow-up, added after N28's first training pass disclosed
that the corpus had zero decision=OPEN examples): built from N21/N23's
OWN real `cmir_node == "OPEN"` entries - these are genuine, verified
determinations by the deterministic mapper that a specific construct
falls into a known-unmodeled category, each with a real reason_code
(GROUP_LEVEL_COMPOSITE_NOT_MODELED, STATEMENT_PARSE_FAILED,
FILE_IO_NOT_MODELED - all three actually observed, none invented). This
differs from the exclusion above: excluding OPEN entries from ACCEPT/
CORRECT positives (the operation's specific operands were never
resolved, so they cannot teach a resolved-operand target) is separate
from using the OPEN determination ITSELF as a decision-class label,
which is a true, verified fact. N22 contributed no OPEN examples because
its own mapping is 100% (open_reason_counts == {}), consistent with the
already-recorded N22 result - not a bug in this builder.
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
        # D046/Section-16 input audit finding: N22's own cond dict already
        # carries the left/right operand identities (verified 100% by N22),
        # but this builder previously discarded them, leaving the rendered
        # <CANDIDATE> segment as a bare "condition_operator=EQ" with NO way
        # to tell which of potentially many same-paragraph conditions it
        # refers to - positive/negative pairs became near-textually-identical.
        # Render each operand to a simple, stable string form.
        base["condition_left"] = _render_operand_dict(cond.get("left"))
        base["condition_right"] = _render_operand_dict(cond.get("right"))
    return base


def _render_operand_dict(op):
    """Renders an N22 cond left/right operand dict to a short stable
    string - not a full CMIR expression renderer, just enough to
    disambiguate which condition a CONDITION_TEST example refers to."""
    if not isinstance(op, dict):
        return None
    kind = op.get("kind")
    if kind == "VAR":
        return op.get("name")
    if kind in ("INT", "STRING", "FIGURATIVE"):
        return str(op.get("value"))
    if kind == "ARRAY_REF":
        return op.get("name")
    return None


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


OPERATION_FROM_VERB = {"MOVE": "MOVE", "COMPUTE": "COMPUTE", "ADD": "ADD",
                       "SUBTRACT": "SUB", "MULTIPLY": "MUL", "DIVIDE": "DIV"}

SPLIT_SEED = 20260927
SPLIT_TARGET_FRACTION = {"train": 0.70, "validation": 0.15, "test": 0.15}


def assign_program_splits(programs_with_counts):
    """Program-LEVEL split (never statement-level) so no two statements
    from the same COBOL program can land in different splits - avoids
    leaking near-duplicate paragraph context between train and eval,
    the same discipline B0-B3.2 used (splitting by whole synthetic
    pair/program, never by individual token). Deterministic greedy
    bin-packing by descending size, fixed seed only for tie-breaking
    among equal-size programs (24 programs have few/no exact ties in
    practice, but seeded for reproducibility regardless)."""
    rng = random.Random(SPLIT_SEED)
    items = list(programs_with_counts.items())
    rng.shuffle(items)  # tie-break order for equal counts
    items.sort(key=lambda kv: -kv[1])
    totals = sum(c for _, c in items)
    targets = {k: v * totals for k, v in SPLIT_TARGET_FRACTION.items()}
    current = {"train": 0.0, "validation": 0.0, "test": 0.0}
    assignment = {}
    for prog, count in items:
        # assign to whichever split is furthest below its target share
        deficit = {k: targets[k] - current[k] for k in current}
        best = max(deficit, key=deficit.get)
        assignment[prog] = best
        current[best] += count
    return assignment, current


def open_from_n21(program, para, stmt, src_ids, seq):
    seq[0] += 1
    base = {
        "example_id": f"EX-{seq[0]:06d}", "source_id": src_ids.get(program),
        "reference_origin": "DETERMINISTIC_MAPPER", "construct_family": stmt.get("verb", "UNKNOWN"),
        "reference_status": "VERIFIED", "source_path": program, "source_span": "UNAVAILABLE_AT_PARAGRAPH_GRANULARITY",
        "paragraph": para, "decision": "OPEN", "open_reason": stmt["reason_code"],
    }
    op = OPERATION_FROM_VERB.get(stmt.get("verb"))
    if op:
        base["operation"] = op
    if stmt.get("target"):
        base["target_operand"] = stmt["target"]
    return base


def open_from_n23(program, para, stmt, src_ids, seq):
    seq[0] += 1
    return {
        "example_id": f"EX-{seq[0]:06d}", "source_id": src_ids.get(program),
        "reference_origin": "DETERMINISTIC_MAPPER", "construct_family": stmt.get("verb", "UNKNOWN"),
        "reference_status": "VERIFIED", "source_path": program, "source_span": "UNAVAILABLE_AT_PARAGRAPH_GRANULARITY",
        "paragraph": para, "decision": "OPEN", "open_reason": stmt["reason_code"],
    }


ARITHMETIC_OPCODE_FAMILY = ["DECIMAL_ADD", "DECIMAL_SUBTRACT", "DECIMAL_MULTIPLY", "DECIMAL_DIVIDE"]
CONDITION_OPERATOR_FAMILY = ["EQ", "NE", "GT", "GE", "LT", "LE"]


def _make_negative_base(pos, seq, error_type):
    seq[0] += 1
    neg = dict(pos)
    neg["example_id"] = f"EX-{seq[0]:06d}"
    neg["reference_origin"] = "CLAUDE_CODE_AUTHORED"
    neg["reference_status"] = "MECHANICAL_CORRUPTION_OF_VERIFIED"
    neg["decision"] = "CORRECT"
    neg["candidate_validity"] = "INVALID"
    neg["error_type"] = error_type
    neg["corrupted_from_example_id"] = pos["example_id"]
    return neg


def make_wrong_opcode_negative(pos, seq, rng):
    """N29-IMB-02 (D023/Section 14): operation is deterministically known
    to be wrong - substitutes a DIFFERENT real opcode from the same
    arithmetic family, never the true one."""
    if pos.get("operation") not in ARITHMETIC_OPCODE_FAMILY:
        return None
    choices = [o for o in ARITHMETIC_OPCODE_FAMILY if o != pos["operation"]]
    neg = _make_negative_base(pos, seq, "WRONG_OPCODE")
    neg["candidate_operation"] = rng.choice(choices)
    neg["operation"] = pos["operation"]  # correct answer retained, per Section 14
    return neg


def make_wrong_target_negative(pos, seq, rng, fields_by_program):
    """Substitutes target_operand with a DIFFERENT real field from the
    SAME program's symbol table - deterministically known to be wrong
    because it is not the field the source statement actually assigns."""
    if not pos.get("target_operand") or not pos.get("source_path"):
        return None
    pool = [f for f in fields_by_program.get(pos["source_path"], []) if f != pos["target_operand"]]
    if not pool:
        return None
    neg = _make_negative_base(pos, seq, "WRONG_TARGET")
    neg["candidate_target_operand"] = rng.choice(pool)
    neg["target_operand"] = pos["target_operand"]
    return neg


def make_wrong_source_negative(pos, seq, rng, fields_by_program):
    """Same as make_wrong_target_negative but for source_operand."""
    if not pos.get("source_operand") or not pos.get("source_path"):
        return None
    pool = [f for f in fields_by_program.get(pos["source_path"], []) if f != pos["source_operand"]]
    if not pool:
        return None
    neg = _make_negative_base(pos, seq, "WRONG_SOURCE")
    neg["candidate_source_operand"] = rng.choice(pool)
    neg["source_operand"] = pos["source_operand"]
    return neg


def make_wrong_condition_negative(pos, seq, rng):
    """For CONDITION_TEST examples: substitutes a DIFFERENT relational
    operator - deterministically known to be wrong since the true
    operator (from N22's 100.0%-verified mapping) is retained separately."""
    if pos.get("condition_operator") not in CONDITION_OPERATOR_FAMILY:
        return None
    choices = [c for c in CONDITION_OPERATOR_FAMILY if c != pos["condition_operator"]]
    neg = _make_negative_base(pos, seq, "WRONG_CONDITION")
    neg["candidate_condition_operator"] = rng.choice(choices)
    neg["condition_operator"] = pos["condition_operator"]
    return neg


def make_invalid_symbol_negative(pos, seq, seq_suffix_counter):
    """Substitutes target_operand with a SYNTHETIC name guaranteed not to
    exist in any real program's symbol table (a fixed, deterministic
    suffix appended to a real name) - the clearest possible
    'deterministically known to be wrong' case per Section 14."""
    if not pos.get("target_operand"):
        return None
    neg = _make_negative_base(pos, seq, "INVALID_SYMBOL")
    seq_suffix_counter[0] += 1
    neg["candidate_target_operand"] = f"{pos['target_operand']}-NOTREAL-{seq_suffix_counter[0]:04d}"
    neg["target_operand"] = pos["target_operand"]
    return neg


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


def fields_by_program_lookup():
    """All real field names per program, from N09 - used by WRONG_TARGET/
    WRONG_SOURCE to pick a deterministically-real-but-wrong substitute."""
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    lookup = {}
    for p in n09["per_program"]:
        names = [f["name"] for f in p["working_storage_fields"] + p.get("linkage_section_fields", [])]
        lookup[p["program"]] = names
    return lookup


def main():
    src_ids = src_id_lookup()
    fields_by_program = fields_by_program_lookup()
    seq = [0]
    n21 = json.load(open(FACT_GRAPH / "N21_move_arithmetic_mapping.json"))
    n22 = json.load(open(FACT_GRAPH / "N22_if_evaluate_mapping.json"))
    n23 = json.load(open(FACT_GRAPH / "N23_perform_call_io_mapping.json"))

    positives = []
    open_examples = []
    for p in n21["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n21(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)
                else:
                    open_examples.append(open_from_n21(p["program"], para, s, src_ids, seq))
    for p in n22["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n22(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)
                # N22 has 0 OPEN entries (100% mapping rate); nothing to add here.
    for p in n23["per_program"]:
        for para, stmts in p["per_paragraph"].items():
            for s in stmts:
                if s["cmir_node"] != "OPEN":
                    ex = positive_from_n23(p["program"], para, s, src_ids, seq)
                    if ex:
                        positives.append(ex)
                else:
                    open_examples.append(open_from_n23(p["program"], para, s, src_ids, seq))

    rng = random.Random(NEGATIVE_SAMPLE_SEED)
    eligible = [p for p in positives if p.get("source_operand") and p.get("target_operand")]
    sample_n = max(1, int(len(eligible) * NEGATIVE_SAMPLE_FRACTION))
    sampled = rng.sample(eligible, min(sample_n, len(eligible)))
    negatives = [n for n in (make_operand_reversal_negative(p, seq) for p in sampled) if n]

    # N29-IMB-02 (D023/Section 14): deterministic hard-negative expansion.
    # Each corruption type sampled independently from ITS OWN eligible
    # pool (not the same 10% sample as OPERAND_REVERSAL) at the same
    # NEGATIVE_SAMPLE_FRACTION, fixed seed, reproducible. Correct answers
    # always retained (candidate_* holds the corrupted proposal).
    invalid_symbol_counter = [0]
    for make_fn, eligibility, extra_args in [
        (make_wrong_opcode_negative, lambda p: p.get("operation") in ARITHMETIC_OPCODE_FAMILY, (rng,)),
        (make_wrong_target_negative, lambda p: bool(p.get("target_operand")), (rng, fields_by_program)),
        (make_wrong_source_negative, lambda p: bool(p.get("source_operand")), (rng, fields_by_program)),
        (make_wrong_condition_negative, lambda p: p.get("condition_operator") in CONDITION_OPERATOR_FAMILY, (rng,)),
        (make_invalid_symbol_negative, lambda p: bool(p.get("target_operand")), (invalid_symbol_counter,)),
    ]:
        pool = [p for p in positives if eligibility(p)]
        n_sample = max(1, int(len(pool) * NEGATIVE_SAMPLE_FRACTION)) if pool else 0
        sample = rng.sample(pool, min(n_sample, len(pool))) if pool else []
        negatives.extend(n for n in (make_fn(p, seq, *extra_args) for p in sample) if n)

    all_examples = positives + open_examples + negatives

    # Program-LEVEL train/val/test split (N29 prerequisite, added after
    # discovering N26/N28 had no held-out split at all - every number
    # reported for N28 so far was training loss, not a generalization
    # measure). Negatives inherit their POSITIVE twin's split (not an
    # independent random assignment) - a negative and its positive share
    # the same underlying statement/paragraph, so splitting them apart
    # would leak the paragraph across train/eval exactly as much as
    # splitting by statement would.
    counts_by_program = {}
    for ex in positives + open_examples:
        counts_by_program[ex["source_path"]] = counts_by_program.get(ex["source_path"], 0) + 1
    program_split, split_totals = assign_program_splits(counts_by_program)
    for ex in positives + open_examples:
        ex["split"] = program_split[ex["source_path"]]
    positive_by_id = {p["example_id"]: p for p in positives}
    for neg in negatives:
        src_pos = positive_by_id.get(neg["corrupted_from_example_id"])
        neg["split"] = src_pos["split"] if src_pos else program_split[neg["source_path"]]

    with open(OUT, "w", encoding="utf-8") as f:
        for ex in all_examples:
            f.write(json.dumps(ex) + "\n")

    by_origin = {}
    by_family = {}
    by_decision = {}
    open_reason_counts = {}
    by_split = {}
    for ex in all_examples:
        by_origin[ex["reference_origin"]] = by_origin.get(ex["reference_origin"], 0) + 1
        by_family[ex["construct_family"]] = by_family.get(ex["construct_family"], 0) + 1
        by_decision[ex["decision"]] = by_decision.get(ex["decision"], 0) + 1
        by_split[ex["split"]] = by_split.get(ex["split"], 0) + 1
        if ex.get("open_reason"):
            open_reason_counts[ex["open_reason"]] = open_reason_counts.get(ex["open_reason"], 0) + 1

    summary = {
        "node": "N26",
        "total_examples": len(all_examples),
        "positive_count": len(positives),
        "open_count": len(open_examples),
        "negative_count": len(negatives),
        "by_reference_origin": by_origin,
        "by_construct_family": by_family,
        "by_decision": by_decision,
        "open_reason_counts": open_reason_counts,
        "by_split": by_split,
        "program_split_assignment": program_split,
        "negative_corruption_types_implemented": [
            "OPERAND_REVERSAL", "WRONG_OPCODE", "WRONG_TARGET", "WRONG_SOURCE",
            "WRONG_CONDITION", "INVALID_SYMBOL"],
        "negative_corruption_types_not_yet_implemented": [
            "MISSING_OPERATION", "WRONG_CONTROL_TARGET"],
        "negative_by_error_type": {
            et: sum(1 for n in negatives if n.get("error_type") == et)
            for et in {n.get("error_type") for n in negatives}
        },
        "acceptance": (f"CLOSED (fourth pass, N29-IMB-02/D023: deterministic hard-negative expansion) - "
                       f"{len(positives)} verified ACCEPT/CORRECT positives from N21/N22/N23, "
                       f"{len(open_examples)} real decision=OPEN examples, {len(negatives)} mechanical "
                       f"negatives across 6/8 corruption types (added WRONG_OPCODE/WRONG_TARGET/"
                       f"WRONG_SOURCE/WRONG_CONDITION/INVALID_SYMBOL this pass - each sampled "
                       f"independently from its own eligible pool at {NEGATIVE_SAMPLE_FRACTION:.0%}, fixed "
                       f"seed, correct answer always retained separately from the corrupted candidate). "
                       f"Split by SOURCE PROGRAM (never by statement) so no COBOL program's statements "
                       f"appear in more than one split - by_split={by_split}, target was "
                       f"{SPLIT_TARGET_FRACTION}. Negatives inherit their positive twin's split. "
                       f"MISSING_OPERATION and WRONG_CONTROL_TARGET remain NOT_YET_IMPLEMENTED (no "
                       f"control_target field exists in the corpus yet to corrupt), disclosed not "
                       f"silently skipped."),
    }
    json.dump(summary, open(OUT_SUMMARY, "w", encoding="utf-8"), indent=2)
    print(json.dumps(summary, indent=2))
    print("wrote:", OUT, "and", OUT_SUMMARY)


if __name__ == "__main__":
    main()
