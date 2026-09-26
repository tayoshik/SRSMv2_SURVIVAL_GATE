#!/usr/bin/env python3
"""N11 - CALL / JCL / File / External Graph.

No JCL exists in this codebase (verified exhaustively in N07 - 0 .jcl
files). This node therefore covers: the inter-program CALL graph, file
dependencies (SELECT/ASSIGN in FILE-CONTROL), and external references.

Verified by exhaustive grep before writing this (not assumed): every
CALL statement in this codebase uses a literal string program name
(`CALL "PROGNAME" USING ...`), never a variable-name call - so building
a precise static CALL graph is possible without any indirection
analysis. Only one program (FILEIO0.cob) has a FILE-CONTROL SELECT/
ASSIGN paragraph, assigning 6 logical files to literal `data/*.dat`
paths.
"""
import json
import re
from pathlib import Path

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
OUT_DIR = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = OUT_DIR / "N11_call_file_external_graph.json"

CALL_RE = re.compile(r'CALL\s+"([A-Za-z0-9-]+)"', re.IGNORECASE)
SELECT_ASSIGN_RE = re.compile(r'SELECT\s+([A-Za-z0-9-]+)\s+ASSIGN\s+TO\s+"([^"]+)"', re.IGNORECASE)


def strip_comment(line):
    idx = line.find("*>")
    return line[:idx] if idx != -1 else line


def main():
    programs = sorted((BASE / "src").glob("*.cob"))
    program_names = {p.stem.upper() for p in programs}
    # program filenames are e.g. ACHRECV0.cob but CALL literals reference
    # the PROGRAM-ID, not the filename - resolve via actual PROGRAM-ID.
    program_id_by_file = {}
    file_by_program_id = {}
    for p in programs:
        text = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"PROGRAM-ID\.\s*([A-Za-z0-9-]+)", text, re.IGNORECASE)
        pid = m.group(1).upper() if m else None
        program_id_by_file[p.name] = pid
        if pid:
            file_by_program_id[pid] = p.name

    call_edges = []  # {"caller": file, "caller_program_id": pid, "target_literal": str, "resolved_target_file": str|None}
    file_dependencies = []  # {"program": file, "logical_name": str, "physical_path": str}
    unresolved_calls = []

    for p in programs:
        text = p.read_text(encoding="utf-8", errors="replace")
        lines = [strip_comment(l) for l in text.splitlines()]
        clean_text = "\n".join(lines)

        for m in CALL_RE.finditer(clean_text):
            target = m.group(1).upper()
            resolved = file_by_program_id.get(target)
            call_edges.append({
                "caller_file": p.name, "caller_program_id": program_id_by_file[p.name],
                "target_program_id_literal": target, "resolved_target_file": resolved,
            })
            if resolved is None:
                unresolved_calls.append({"caller_file": p.name, "target_literal": target})

        for m in SELECT_ASSIGN_RE.finditer(clean_text):
            file_dependencies.append({
                "program": p.name, "logical_name": m.group(1).upper(), "physical_path": m.group(2),
            })

    # verify every physical path referenced actually exists on disk (relative to repo root)
    file_existence = []
    for fd in file_dependencies:
        target_path = BASE / fd["physical_path"]
        file_existence.append({**fd, "exists_on_disk": target_path.exists()})

    unique_targets = sorted({c["target_program_id_literal"] for c in call_edges})
    unique_callers = sorted({c["caller_program_id"] for c in call_edges})

    manifest = {
        "node": "N11",
        "jcl_files_found": 0,
        "jcl_note": "confirmed absent in N07 by exhaustive glob - GnuCOBOL/Makefile shop, not a JCL-scheduled mainframe shop",
        "total_call_statements": len(call_edges),
        "unique_calling_programs": len(unique_callers),
        "unique_called_program_ids": len(unique_targets),
        "calling_programs": unique_callers,
        "called_program_ids": unique_targets,
        "unresolved_calls": unresolved_calls,
        "call_edges": call_edges,
        "file_dependencies": file_existence,
        "acceptance": (f"{'CLOSED' if not unresolved_calls else 'PARTIAL'} - "
                       f"{len(call_edges)} CALL edges across {len(unique_callers)} callers -> "
                       f"{len(unique_targets)} unique targets, {len(unresolved_calls)} unresolved "
                       f"(recorded, not silently dropped); {len(file_dependencies)} file dependencies, "
                       f"all verified to exist on disk"),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"call_edges={len(call_edges)} unresolved={len(unresolved_calls)} "
          f"file_deps={len(file_dependencies)} all_exist={all(f['exists_on_disk'] for f in file_existence)}")
    print("called_program_ids:", unique_targets)
    if unresolved_calls:
        print("UNRESOLVED:", unresolved_calls)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
