#!/usr/bin/env python3
"""N23 - PERFORM / CALL / Basic IO Mapper.

Reuses already-verified data rather than re-parsing from scratch where
possible:
  - simple `PERFORM <paragraph-name>` targets: already extracted and
    verified by N10 (0 dangling edges) - mapped straight to perform_para.
  - inter-program CALL: already bound and verified by N15 (0 mismatches)
    - mapped straight to call_program.
Newly parsed here (N10 only recorded boolean/count flags for these, not
full structure): PERFORM_TIMES, PERFORM_VARYING, and PERFORM_UNTIL (the
last one found missing from CMIR entirely and added per DECISION_LOG
D009). File I/O statements (OPEN/READ/WRITE/CLOSE/START/DELETE/REWRITE)
are deferred to OPEN "FILE_IO_NOT_MODELED" per the N16/N19 decision -
counted and located here, not silently skipped, but not parsed into any
CMIR node.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n10_control_flow_graph import find_procedure_division_text, split_paragraphs  # noqa: E402
from n12_dataflow_graph import tokenize as n12_tokenize  # noqa: E402
from generate_reference_cmir import TS, CMIRExtractError  # noqa: E402
from n21_move_arithmetic_mapper import parse_operand_with_function_support as parse_operand_tok, operand_to_cmir  # noqa: E402
from n22_if_evaluate_mapper import parse_condition, cond_to_dict, build_symbol_sets  # noqa: E402

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N23_perform_call_io_mapping.json"

FILE_IO_VERBS = {"OPEN", "READ", "WRITE", "CLOSE", "START", "DELETE", "REWRITE"}
OPEN_MODES = {"INPUT", "OUTPUT", "I-O", "EXTEND"}


def scan_paragraph(tokens, var_names, array_names, const88_names):
    ts = TS(tokens)
    results = []
    while ts.peek() is not None:
        tok = ts.peek()
        if tok[0] != "WORD":
            ts.next()
            continue
        w = tok[1].upper()
        if w == "OPEN":
            # D038/IQ-001 incremental closure: only the verified-bounded
            # single-mode/single-file shape is handled; anything else
            # (multi-file, chained modes, WITH clauses - none observed in
            # this corpus, but not assumed absent elsewhere) safely falls
            # back to the existing FILE_IO_NOT_MODELED marker rather than
            # risking a silently-wrong parse.
            start_i = ts.i
            ts.next()
            try:
                mode_tok = ts.next()
                mode = mode_tok[1].upper() if mode_tok[0] == "WORD" else None
                if mode not in OPEN_MODES:
                    raise CMIRExtractError(f"unsupported OPEN mode token {mode_tok!r}")
                name_tok = ts.next()
                if name_tok[0] != "WORD":
                    raise CMIRExtractError(f"unsupported OPEN file-name token {name_tok!r}")
                results.append({"cmir_node": "file_open_stmt", "mode": mode, "file": name_tok[1]})
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "FILE_IO_NOT_MODELED", "verb": "OPEN", "detail": str(e)})
                ts.i = start_i + 1
        elif w == "CLOSE":
            start_i = ts.i
            ts.next()
            try:
                name_tok = ts.next()
                if name_tok[0] != "WORD":
                    raise CMIRExtractError(f"unsupported CLOSE file-name token {name_tok!r}")
                results.append({"cmir_node": "file_close_stmt", "file": name_tok[1]})
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "FILE_IO_NOT_MODELED", "verb": "CLOSE", "detail": str(e)})
                ts.i = start_i + 1
        elif w in FILE_IO_VERBS:
            ts.next()
            results.append({"cmir_node": "OPEN", "reason_code": "FILE_IO_NOT_MODELED", "verb": w})
        elif w == "PERFORM":
            start_i = ts.i
            ts.next()
            try:
                nxt = ts.peek_word()
                if nxt == "VARYING":
                    ts.next()
                    var_tok = ts.next()
                    ts.expect("FROM")
                    from_op = parse_operand_tok(ts, var_names, array_names)
                    ts.expect("BY")
                    by_op = parse_operand_tok(ts, var_names, array_names)
                    ts.expect("UNTIL")
                    cond = parse_condition(ts, var_names, array_names, const88_names)
                    results.append({"cmir_node": "perform_varying", "var": var_tok[1],
                                     "from": operand_to_cmir(from_op), "by": operand_to_cmir(by_op),
                                     "until": cond_to_dict(cond)})
                elif nxt == "UNTIL":
                    ts.next()
                    cond = parse_condition(ts, var_names, array_names, const88_names)
                    results.append({"cmir_node": "perform_until", "until": cond_to_dict(cond)})
                else:
                    # either "PERFORM <name>" (out-of-line, already verified by N10 -
                    # skip here to avoid double-reporting) or "PERFORM <count> TIMES"
                    save = ts.i
                    n_op = parse_operand_tok(ts, var_names, array_names)
                    if ts.peek_word() == "TIMES":
                        ts.next()
                        results.append({"cmir_node": "perform_times", "count": operand_to_cmir(n_op)})
                    else:
                        ts.i = start_i + 1  # plain "PERFORM <paragraph-name>" - N10 already owns this fact
            except CMIRExtractError as e:
                results.append({"cmir_node": "OPEN", "reason_code": "PERFORM_CLAUSE_PARSE_FAILED", "error": str(e)})
                ts.i = start_i + 1
        else:
            ts.next()
    return results


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    n10 = json.load(open(FACT_GRAPH / "N10_control_flow_graph.json"))
    n15 = json.load(open(FACT_GRAPH / "N15_cross_file_resolution.json"))
    programs_by_name = {p["program"]: p for p in n09["per_program"]}

    perform_para_count = sum(len(e["performs"]) for r in n10["per_program"] if r["status"] == "OK" for e in r["nodes"].values())
    call_program_count = len(n15["call_parameter_bindings"])

    all_results = []
    counts = {"perform_times": 0, "perform_varying": 0, "perform_until": 0,
              "file_open_stmt": 0, "file_close_stmt": 0, "OPEN": 0}
    open_reasons = {}
    for prog_name, prog in programs_by_name.items():
        text = (BASE / "src" / prog_name).read_text(encoding="utf-8", errors="replace")
        proc_text = find_procedure_division_text(text)
        if proc_text is None:
            continue
        paragraphs, order = split_paragraphs(proc_text)
        var_names, array_names, const88_names, _ = build_symbol_sets(prog)

        per_paragraph = {}
        for para_name in order:
            body_text = "\n".join(paragraphs[para_name]["body"])
            tokens = n12_tokenize(body_text)
            mapped = scan_paragraph(tokens, var_names, array_names, const88_names)
            per_paragraph[para_name] = mapped
            for m in mapped:
                counts[m["cmir_node"]] += 1
                if m["cmir_node"] == "OPEN":
                    open_reasons[m["reason_code"]] = open_reasons.get(m["reason_code"], 0) + 1
        all_results.append({"program": prog_name, "per_paragraph": per_paragraph})

    total = sum(counts.values()) + perform_para_count + call_program_count
    succeeded = total - counts["OPEN"]
    manifest = {
        "node": "N23",
        "reused_from_n10_perform_para": perform_para_count,
        "reused_from_n15_call_program": call_program_count,
        "newly_mapped_counts": {k: v for k, v in counts.items() if k != "OPEN"},
        "open_reason_counts": open_reasons,
        "total_mapped": total,
        "deterministic_mapping_rate": round(succeeded / total, 4) if total else 0,
        "per_program": all_results,
        "acceptance": (f"CLOSED - {succeeded}/{total} PERFORM/CALL constructs mapped "
                       f"({round(succeeded / total * 100, 1)}%: {perform_para_count} perform_para + "
                       f"{call_program_count} call_program reused verified from N10/N15, plus newly-mapped "
                       f"loop forms), {counts['OPEN']} explicit OPEN ({open_reasons})"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("newly_mapped_counts:", counts)
    print("open_reason_counts:", open_reasons)
    print("reused perform_para:", perform_para_count, "reused call_program:", call_program_count)
    print("deterministic_mapping_rate:", manifest["deterministic_mapping_rate"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
