#!/usr/bin/env python3
"""N22 - IF / EVALUATE Mapper.

Maps every real IF/EVALUATE CONDITION to the CMIR cond grammar
(extended per DECISION_LOG D008 with and_cond/or_cond/not_cond, since
v0.1's cond has no compound-condition support at all and real
conditions use AND/OR ~29+ times, verified before extending).

Scope, matching N21's precedent (leaf-level mapping, not full recursive
body assembly - that is N31's job combining every mapper's output):
this node parses and classifies every IF/EVALUATE's CONDITION correctly,
and records the block boundary (IF/ELSE/END-IF or EVALUATE/WHEN/
END-EVALUATE), but does not recursively populate nested statement
bodies with N21's move/arithmetic nodes here - that integration belongs
to N31.

Real-syntax facts checked before writing this (not assumed):
  - EVALUATE is almost always "EVALUATE <operand>" (matches v0.1's
    existing `evaluate` production exactly); exactly 1 real "EVALUATE
    TRUE" (matches `evaluate_true`) - both already in v0.1's grammar.
  - "<operand> NOT <relop> <operand>" is a real, used form (a negated
    relational test, e.g. `ACCT-STATUS NOT = "A"`) - mapped to NOT_COND
    wrapping the base relational COND, not a separate relop.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n10_control_flow_graph import find_procedure_division_text, split_paragraphs  # noqa: E402
from n12_dataflow_graph import tokenize as n12_tokenize  # noqa: E402
from generate_reference_cmir import TS, CMIRExtractError  # noqa: E402
from n21_move_arithmetic_mapper import parse_operand_with_function_support as parse_operand_tok  # noqa: E402

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N22_if_evaluate_mapping.json"

RELOP_MAP = {"=": "EQ", ">": "GT", "<": "LT", ">=": "GE", "<=": "LE"}


def build_symbol_sets(prog):
    var_names, array_names, const88_names, group_names = set(), set(), set(), set()
    for section in ("working_storage_fields", "linkage_section_fields"):
        for f in prog[section]:
            if f.get("is_condition_name"):
                const88_names.add(f["name"])
            elif f["pic"] is None:
                group_names.add(f["name"])
            elif f.get("occurs"):
                array_names.add(f["name"])
            else:
                var_names.add(f["name"])
    return var_names, array_names, const88_names, group_names


def cond_to_dict(c):
    if c[0] in ("AND_COND", "OR_COND"):
        return {"op": c[0], "left": cond_to_dict(c[1]), "right": cond_to_dict(c[2])}
    if c[0] == "NOT_COND":
        return {"op": "NOT_COND", "inner": cond_to_dict(c[1])}
    if c[0] in ("TRUE_88", "NOT_88"):
        return {"op": c[0], "name": c[1]}
    if c[0] == "COND":
        return {"op": c[1], "left": operand_to_dict(c[2]), "right": operand_to_dict(c[3])}
    return {"op": "UNKNOWN", "raw": str(c)}


def operand_to_dict(op):
    kind, val = op[0], op[1]
    if kind == "VAR":
        return {"kind": "VAR", "name": val}
    if kind == "INT":
        return {"kind": "INT", "value": val}
    if kind == "STRING":
        return {"kind": "STRING", "value": val}
    if kind == "ARR":
        return {"kind": "ARRAY_REF", "name": val}
    if kind == "FIGURATIVE":
        # D047 finding: parse_operand_with_function_support (D031b) already
        # correctly parses figurative constants (SPACES/ZERO/etc.) as
        # ("FIGURATIVE", word) - this function just never had a case for
        # that kind, falling through to UNKNOWN. Same bug family as D031b,
        # a different call site (condition operands, not MOVE/arithmetic).
        return {"kind": "FIGURATIVE", "value": val}
    return {"kind": "UNKNOWN", "raw": str(op)}


def parse_condition_term(ts, var_names, array_names, const88_names):
    if ts.peek_word() == "NOT" and ts.i + 1 < len(ts.t):
        nxt = ts.t[ts.i + 1]
        if nxt[0] == "WORD" and (nxt[1] == "(" or nxt[1].upper() in const88_names):
            ts.next()  # consume NOT
            if ts.peek_word() == "(":
                ts.next()
                inner = parse_condition(ts, var_names, array_names, const88_names)
                ts.expect(")")
                return ("NOT_COND", inner)
            name = ts.next()[1]
            return ("NOT_88", name)

    if ts.peek_word() == "(":
        ts.next()
        inner = parse_condition(ts, var_names, array_names, const88_names)
        ts.expect(")")
        return inner

    first_word = ts.peek_word()
    if first_word and first_word.upper() in const88_names:
        ts.next()
        return ("TRUE_88", first_word)

    op1 = parse_operand_tok(ts, var_names, array_names)
    negate = False
    if ts.peek_word() == "NOT":
        ts.next()
        negate = True
    relop_tok = ts.next()
    if relop_tok[0] != "WORD" or relop_tok[1] not in RELOP_MAP:
        raise CMIRExtractError(f"expected relational operator, got {relop_tok!r}")
    op2 = parse_operand_tok(ts, var_names, array_names)
    base = ("COND", RELOP_MAP[relop_tok[1]], op1, op2)
    return ("NOT_COND", base) if negate else base


def parse_condition(ts, var_names, array_names, const88_names):
    left = parse_condition_term(ts, var_names, array_names, const88_names)
    while ts.peek_word() in ("AND", "OR"):
        op = ts.next()[1]
        right = parse_condition_term(ts, var_names, array_names, const88_names)
        left = ("AND_COND" if op == "AND" else "OR_COND", left, right)
    return left


def scan_paragraph(tokens, var_names, array_names, const88_names, group_names):
    """WHEN's grammar depends on which EVALUATE it belongs to: `EVALUATE
    <operand> WHEN <operand>` (40/41 real occurrences) needs a bare
    operand for WHEN, `EVALUATE TRUE WHEN <cond>` (1/41) needs a full
    condition. A flat scanner has no nesting awareness by default, so an
    explicit mode stack is tracked here (pushed on EVALUATE, popped on
    END-EVALUATE) purely to answer "which WHEN grammar applies right
    now" - not a general nested-block parser (that is N31's job)."""
    ts = TS(tokens)
    results = []
    evaluate_mode_stack = []
    while ts.peek() is not None:
        tok = ts.peek()
        if tok[0] != "WORD":
            ts.next()
            continue
        w = tok[1].upper()
        if w == "IF":
            start_i = ts.i
            ts.next()
            try:
                cond = parse_condition(ts, var_names, array_names, const88_names)
                results.append({"cmir_node": "if_stmt", "cond": cond_to_dict(cond)})
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "CONDITION_PARSE_FAILED", "verb": "IF", "error": str(e)})
                ts.i = start_i + 1
        elif w == "EVALUATE":
            start_i = ts.i
            ts.next()
            try:
                if ts.peek_word() == "TRUE":
                    ts.next()
                    results.append({"cmir_node": "evaluate_true", "subject": "TRUE"})
                    evaluate_mode_stack.append("TRUE")
                else:
                    subj = parse_operand_tok(ts, var_names, array_names)
                    results.append({"cmir_node": "evaluate", "subject": operand_to_dict(subj)})
                    evaluate_mode_stack.append("OPERAND")
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "EVALUATE_SUBJECT_PARSE_FAILED", "error": str(e)})
                ts.i = start_i + 1
                evaluate_mode_stack.append("OPERAND")  # best-effort default so nested WHENs still get a mode
        elif w == "END-EVALUATE":
            ts.next()
            if evaluate_mode_stack:
                evaluate_mode_stack.pop()
        elif w == "WHEN" and ts.i + 1 < len(ts.t) and ts.t[ts.i + 1][1].upper() == "OTHER":
            ts.next()
            ts.next()
            results.append({"cmir_node": "when_other"})
        elif w == "WHEN":
            start_i = ts.i
            ts.next()
            mode = evaluate_mode_stack[-1] if evaluate_mode_stack else "OPERAND"
            try:
                if mode == "TRUE":
                    cond = parse_condition(ts, var_names, array_names, const88_names)
                    results.append({"cmir_node": "when", "value": cond_to_dict(cond)})
                else:
                    val = parse_operand_tok(ts, var_names, array_names)
                    results.append({"cmir_node": "when", "value": operand_to_dict(val)})
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "WHEN_VALUE_PARSE_FAILED", "error": str(e)})
                ts.i = start_i + 1
        else:
            ts.next()
    return results


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    programs_by_name = {p["program"]: p for p in n09["per_program"]}

    all_results = []
    counts = {"if_stmt": 0, "evaluate": 0, "evaluate_true": 0, "when": 0, "when_other": 0, "OPEN": 0}
    open_reasons = {}
    for prog_name, prog in programs_by_name.items():
        text = (BASE / "src" / prog_name).read_text(encoding="utf-8", errors="replace")
        proc_text = find_procedure_division_text(text)
        if proc_text is None:
            continue
        paragraphs, order = split_paragraphs(proc_text)
        var_names, array_names, const88_names, group_names = build_symbol_sets(prog)

        per_paragraph = {}
        for para_name in order:
            body_text = "\n".join(paragraphs[para_name]["body"])
            tokens = n12_tokenize(body_text)
            mapped = scan_paragraph(tokens, var_names, array_names, const88_names, group_names)
            per_paragraph[para_name] = mapped
            for m in mapped:
                counts[m["cmir_node"]] += 1
                if m["cmir_node"] == "OPEN":
                    open_reasons[m["reason_code"]] = open_reasons.get(m["reason_code"], 0) + 1
        all_results.append({"program": prog_name, "per_paragraph": per_paragraph})

    total = sum(counts.values())
    manifest = {
        "node": "N22",
        "cmir_extension_used": "and_cond/or_cond/not_cond (DECISION_LOG D008)",
        "total_conditions_mapped": total,
        "counts_by_cmir_node": counts,
        "open_reason_counts": open_reasons,
        "deterministic_mapping_rate": round((total - counts["OPEN"]) / total, 4) if total else 0,
        "per_program": all_results,
        "acceptance": (f"CLOSED - {total - counts['OPEN']}/{total} IF/EVALUATE/WHEN conditions mapped "
                       f"({round((total - counts['OPEN']) / total * 100, 1)}%), {counts['OPEN']} explicit OPEN"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("counts_by_cmir_node:", counts)
    print("open_reason_counts:", open_reasons)
    print("deterministic_mapping_rate:", manifest["deterministic_mapping_rate"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
