#!/usr/bin/env python3
"""N15 - Cross-File Fact Resolution.

No JCL (confirmed absent, N07/N11). Two cross-file connections to make:

1. Copybook cross-reference: which programs share which copybook-derived
   record layout - already partially known from N09's copybook_usage_count,
   formalized here into an explicit {copybook: [programs]} + per-program
   {copybook: [field names it contributes]} structure.

2. CALL parameter binding: for every CALL edge (N11), bind the caller's
   actual USING arguments (re-extracted from source here, since N11 only
   recorded the CALL target, not its argument list) to the callee's
   LINKAGE SECTION top-level (01-level) fields **in COPY-expanded order**
   (from N09, which already did COPY expansion - critical, since e.g.
   REGDCHK0.cob's first LINKAGE parameter, ACCT-RECORD, only exists
   because of a `COPY CPYACCT.` inside its own LINKAGE SECTION; a naive
   re-grep of the raw file would miss it and wrongly report a parameter-
   count mismatch, verified by direct inspection before writing this).

Every CALL is checked for argument-count match against the callee's
parameter count; mismatches are recorded as real cross-file consistency
findings (feeding N17), never silently ignored.
"""
import json
import re
from pathlib import Path

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N15_cross_file_resolution.json"

# COBOL statements inside one "sentence" are NOT individually
# period-terminated - only the last statement in a sentence carries the
# period (verified directly: ACHRECV0.cob's CALL "REGDCHK0" USING ...
# has no period of its own; it is followed directly by two more IF
# statements before the sentence's one closing period). A naive
# "capture up to the next period" regex therefore swallows unrelated
# following statements. Use keyword-boundary tokenization instead, the
# same approach n12_dataflow_graph.py already uses for this reason.
STATEMENT_KEYWORDS = {"IF", "MOVE", "COMPUTE", "ADD", "SUBTRACT", "MULTIPLY", "DIVIDE",
                       "PERFORM", "DISPLAY", "EVALUATE", "INITIALIZE", "STRING", "UNSTRING",
                       "OPEN", "READ", "WRITE", "CLOSE", "START", "DELETE", "REWRITE",
                       "GO", "GOBACK", "STOP", "CALL", "END-IF", "ELSE"}
WORD_RE = re.compile(r'"[^"]*"|[A-Za-z0-9-]+|\.')


def strip_comment(line):
    idx = line.find("*>")
    return line[:idx] if idx != -1 else line


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    n11 = json.load(open(FACT_GRAPH / "N11_call_file_external_graph.json"))

    # --- 1. copybook cross-reference ---
    copybook_to_programs = {}
    program_to_copybook_fields = {}
    field_index_by_program = {p["program"]: p for p in n09["per_program"]}
    for prog in n09["per_program"]:
        for cpy in prog["copybooks_used"]:
            copybook_to_programs.setdefault(cpy, []).append(prog["program"])

    copybook_field_names = {}
    for cpy_path in (BASE / "copybooks").glob("*.cpy"):
        text = cpy_path.read_text(encoding="utf-8", errors="replace")
        names = re.findall(r"^\s*(?:01|05|10|15|88)\s+([A-Za-z0-9-]+)", text, re.MULTILINE)
        copybook_field_names[cpy_path.stem] = sorted(set(n.upper() for n in names))

    # --- 2. CALL parameter binding ---
    program_id_to_file = {}
    for prog in n09["per_program"]:
        text = (BASE / "src" / prog["program"]).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"PROGRAM-ID\.\s*([A-Za-z0-9-]+)", text, re.IGNORECASE)
        if m:
            program_id_to_file[m.group(1).upper()] = prog["program"]

    bindings = []
    mismatches = []
    occurrence_counter = {}  # (caller_file, target_literal) -> how many we've already consumed
    for call_edge in n11["call_edges"]:
        caller_file = call_edge["caller_file"]
        callee_file = call_edge["resolved_target_file"]
        text = (BASE / "src" / caller_file).read_text(encoding="utf-8", errors="replace")
        clean = "\n".join(strip_comment(l) for l in text.splitlines())
        target_literal = call_edge["target_program_id_literal"]
        key = (caller_file, target_literal)
        want_occurrence = occurrence_counter.get(key, 0)
        occurrence_counter[key] = want_occurrence + 1

        toks = WORD_RE.findall(clean)
        args = None
        seen = 0
        for i, t in enumerate(toks):
            if t.strip('"').upper() == target_literal and i >= 1 and toks[i - 1].upper() == "CALL":
                if seen != want_occurrence:
                    seen += 1
                    continue
                j = i + 1
                if j < len(toks) and toks[j].upper() == "USING":
                    j += 1
                    collected = []
                    while j < len(toks):
                        tk = toks[j]
                        if tk == "." or tk.upper() in STATEMENT_KEYWORDS:
                            break
                        collected.append(tk)
                        j += 1
                    args = collected
                break
        if args is None:
            mismatches.append({"caller": caller_file, "callee": callee_file, "reason": "COULD_NOT_RE_EXTRACT_USING_CLAUSE"})
            continue

        callee_prog = field_index_by_program.get(callee_file)
        callee_params = [f["name"] for f in callee_prog["linkage_section_fields"] if f["level"] == 1] if callee_prog else []

        binding = {"caller": caller_file, "callee": callee_file, "call_target_literal": target_literal,
                   "caller_args": args, "callee_params": callee_params,
                   "arg_count": len(args), "param_count": len(callee_params),
                   "count_match": len(args) == len(callee_params),
                   "positional_binding": list(zip(args, callee_params))}
        bindings.append(binding)
        if not binding["count_match"]:
            mismatches.append({"caller": caller_file, "callee": callee_file,
                                "reason": "ARG_COUNT_MISMATCH", "arg_count": len(args), "param_count": len(callee_params)})

    manifest = {
        "node": "N15",
        "copybook_cross_reference": {
            "copybook_to_programs": copybook_to_programs,
            "copybook_field_names": copybook_field_names,
        },
        "call_parameter_bindings": bindings,
        "binding_mismatches": mismatches,
        "acceptance": (f"{'CLOSED' if not mismatches else 'PARTIAL'} - {len(bindings)}/{len(n11['call_edges'])} "
                       f"CALL edges bound to callee LINKAGE parameters (COPY-expanded order), "
                       f"{len(mismatches)} mismatches (recorded, not silently ignored)"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"copybooks cross-referenced: {len(copybook_to_programs)}")
    print(f"call bindings: {len(bindings)}/{len(n11['call_edges'])}, mismatches: {len(mismatches)}")
    if mismatches:
        print(json.dumps(mismatches, indent=2))
    for b in bindings[:3]:
        print(" ", b["caller"], "->", b["callee"], b["positional_binding"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
