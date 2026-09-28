#!/usr/bin/env python3
"""N09 - Symbol and Copybook Resolution.

Builds, from the REAL VAULT-CBS source (not the synthetic-dataset
extractor N08 found inadequate):
  1. COPY-statement expansion (textual substitution, no REPLACING clauses
     present in this codebase - verified by exhaustive grep before writing
     this, not assumed).
  2. A general nested record hierarchy / symbol table covering every
     level number actually used (01, 05, 10, 15, 88 - verified by
     exhaustive grep; deeper nesting or level 66/77 would raise
     UnsupportedLevelError rather than being silently skipped).
  3. The copybook inclusion graph (program -> copybooks it COPYs).
  4. PIC metadata (type/length/decimal-places/sign) per field, general
     enough for any PIC 9/X/V/S combination, not the old restricted
     parser's fixed set of 3 patterns.

This supersedes generate_reference_cmir.py's declaration parser for real
source - it does not modify or depend on that file.
"""
import json
import re
import sys
from pathlib import Path

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
OUT_DIR = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = OUT_DIR / "N09_symbol_copybook_resolution.json"

KNOWN_LEVELS = {1, 5, 10, 15, 88}  # verified present in this codebase; anything else is unexpected, not silently handled


class ResolutionError(Exception):
    pass


def strip_comment(line):
    idx = line.find("*>")
    return line[:idx] if idx != -1 else line


def expand_copy(program_text, copybook_cache):
    """Replaces every `COPY <NAME>.` line with that copybook's raw text.
    Recursion depth 2 guards against a copybook itself containing COPY
    (not observed in this codebase, but not assumed absent either)."""
    used = []

    def expand_once(text, depth):
        out_lines = []
        for raw in text.splitlines():
            line = strip_comment(raw)
            m = re.match(r"^\s*COPY\s+([A-Za-z0-9-]+)\s*\.\s*$", line, re.IGNORECASE)
            if m:
                name = m.group(1).upper()
                used.append(name)
                if name not in copybook_cache:
                    cpy_path = BASE / "copybooks" / f"{name}.cpy"
                    if not cpy_path.exists():
                        raise ResolutionError(f"COPY target not found: {name} (looked for {cpy_path})")
                    copybook_cache[name] = cpy_path.read_text(encoding="utf-8", errors="replace")
                if depth >= 2:
                    raise ResolutionError(f"COPY nesting depth exceeded at {name} - not verified safe beyond depth 2")
                out_lines.append(expand_once(copybook_cache[name], depth + 1))
            else:
                out_lines.append(raw)
        return "\n".join(out_lines)

    expanded = expand_once(program_text, 0)
    return expanded, used


def split_sentences(division_text):
    """Splits DATA DIVISION text into period-terminated sentences,
    respecting quoted string literals (so a '.' inside a VALUE "..."
    literal never splits a sentence)."""
    sentences = []
    buf = []
    in_quote = False
    quote_char = None
    for line in division_text.splitlines():
        line = strip_comment(line)
        for ch in line:
            if in_quote:
                buf.append(ch)
                if ch == quote_char:
                    in_quote = False
            elif ch in ('"', "'"):
                in_quote = True
                quote_char = ch
                buf.append(ch)
            elif ch == ".":
                sentences.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        buf.append(" ")
    tail = "".join(buf).strip()
    if tail:
        sentences.append(tail)
    return [s for s in sentences if s]


PIC_TOKEN_RE = re.compile(
    r"PIC(?:TURE)?\s+(?:IS\s+)?(?P<sign>S)?9\((?P<intlen>\d+)\)(?:V9\((?P<declen>\d+)\)|V(?P<decbare>9+))?"
    r"|PIC(?:TURE)?\s+(?:IS\s+)?(?P<vsign>S)?V(?:9\((?P<vdeclen>\d+)\)|(?P<vdecbare>9+))"
    r"|PIC(?:TURE)?\s+(?:IS\s+)?(?P<xsign>S)?9(?P<int9s>9*)V?(?P<dec9s>9*)"
    r"|PIC(?:TURE)?\s+(?:IS\s+)?X\((?P<xlen>\d+)\)"
    r"|PIC(?:TURE)?\s+(?:IS\s+)?(?P<xbare>X+)",
    re.IGNORECASE,
)


def parse_pic(rest):
    m = PIC_TOKEN_RE.search(rest)
    if not m:
        return None
    if m.group("intlen") is not None:
        int_len = int(m.group("intlen"))
        dec_len = int(m.group("declen")) if m.group("declen") else (len(m.group("decbare")) if m.group("decbare") else 0)
        return {"kind": "DECIMAL", "signed": bool(m.group("sign")), "int_digits": int_len, "dec_digits": dec_len}
    if m.group("vdeclen") is not None or m.group("vdecbare") is not None:
        # all-fractional decimal (implied decimal point before any integer
        # digit, e.g. PIC V9(18)) - int_digits=0, distinct from the S9(n)V9(m)
        # branch above which requires at least one leading integer digit.
        dec_len = int(m.group("vdeclen")) if m.group("vdeclen") else len(m.group("vdecbare"))
        return {"kind": "DECIMAL", "signed": bool(m.group("vsign")), "int_digits": 0, "dec_digits": dec_len}
    if m.group("xlen") is not None:
        return {"kind": "STRING", "length": int(m.group("xlen"))}
    if m.group("xbare") is not None:
        return {"kind": "STRING", "length": len(m.group("xbare"))}
    if m.group("int9s") is not None:
        return {"kind": "DECIMAL", "signed": bool(m.group("xsign")), "int_digits": len(m.group("int9s")),
                "dec_digits": len(m.group("dec9s") or "")}
    return None


def parse_data_division(text, division_name):
    """division_name in {WORKING-STORAGE, FILE, LINKAGE}. Returns a flat
    list of field dicts with level/name/parent/pic/occurs/redefines/value,
    fully qualified names built from the level-number nesting stack."""
    up = text.upper()
    start = up.find(f"{division_name} SECTION")
    if start == -1:
        return []
    # find end: next SECTION header at any known division-section name, or PROCEDURE DIVISION
    rest = text[start:]
    end_m = re.search(r"\n\s*(FILE|WORKING-STORAGE|LINKAGE)\s+SECTION|\n\s*PROCEDURE\s+DIVISION", rest[1:], re.IGNORECASE)
    section_text = rest[:end_m.start() + 1] if end_m else rest

    sentences = split_sentences(section_text)
    fields = []
    stack = []  # list of (level:int, fqname:str)
    for sent in sentences:
        if re.match(r"^\s*(WORKING-STORAGE|FILE|LINKAGE)\s+SECTION\s*$", sent, re.IGNORECASE):
            continue
        if re.match(r"^\s*FD\s+", sent, re.IGNORECASE) or re.match(r"^\s*SELECT\s+", sent, re.IGNORECASE):
            continue  # file-control entries handled separately by a later node (N23/N41), not a symbol
        m = re.match(r"^\s*(\d+)\s+([A-Za-z0-9-]+)\s*(.*)$", sent, re.DOTALL)
        if not m:
            continue
        level = int(m.group(1))
        name = m.group(2).upper()
        rest_clause = m.group(3).strip()
        if level not in KNOWN_LEVELS:
            raise ResolutionError(f"unexpected level number {level} in {division_name} (name={name}); "
                                    f"known set is {sorted(KNOWN_LEVELS)}, verified by prior grep - re-verify assumption")

        while stack and stack[-1][0] >= level:
            stack.pop()
        parent_fq = stack[-1][1] if stack else None
        fq = f"{parent_fq}.{name}" if parent_fq else name

        pic = parse_pic(rest_clause)
        occurs_m = re.search(r"OCCURS\s+(\d+)\s+TIMES", rest_clause, re.IGNORECASE)
        redefines_m = re.search(r"REDEFINES\s+([A-Za-z0-9-]+)", rest_clause, re.IGNORECASE)
        value_m = re.search(r'VALUE\s+(?:IS\s+)?"([^"]*)"|VALUE\s+(?:IS\s+)?(-?\d+(?:\.\d+)?)', rest_clause, re.IGNORECASE)
        value = None
        if value_m:
            value = value_m.group(1) if value_m.group(1) is not None else value_m.group(2)

        fields.append({
            "level": level, "name": name, "fq_name": fq, "parent": parent_fq,
            "pic": pic, "occurs": int(occurs_m.group(1)) if occurs_m else None,
            "redefines": redefines_m.group(1).upper() if redefines_m else None,
            "value": value, "is_condition_name": level == 88,
        })
        stack.append((level, fq))
    return fields


def main():
    programs = sorted((BASE / "src").glob("*.cob"))
    copybook_cache = {}
    results = []
    errors = []

    for p in programs:
        text = p.read_text(encoding="utf-8", errors="replace")
        try:
            expanded, copybooks_used = expand_copy(text, copybook_cache)
        except ResolutionError as e:
            errors.append({"program": p.name, "stage": "COPY_EXPANSION", "error": str(e)})
            continue

        try:
            ws_fields = parse_data_division(expanded, "WORKING-STORAGE")
            file_fields = parse_data_division(expanded, "FILE")
            linkage_fields = parse_data_division(expanded, "LINKAGE")
        except ResolutionError as e:
            errors.append({"program": p.name, "stage": "DATA_DIVISION_PARSE", "error": str(e)})
            continue

        results.append({
            "program": p.name,
            "copybooks_used": sorted(set(copybooks_used)),
            "working_storage_field_count": len(ws_fields),
            "file_section_field_count": len(file_fields),
            "linkage_section_field_count": len(linkage_fields),
            "working_storage_fields": ws_fields,
            "file_section_fields": file_fields,
            "linkage_section_fields": linkage_fields,
        })

    all_copybooks = sorted({name for r in results for name in r["copybooks_used"]})
    copybook_usage_count = {name: sum(1 for r in results if name in r["copybooks_used"]) for name in all_copybooks}

    manifest = {
        "node": "N09",
        "programs_attempted": len(programs),
        "programs_resolved": len(results),
        "programs_failed": len(errors),
        "errors": errors,
        "total_copybooks_referenced": len(all_copybooks),
        "total_copybooks_on_disk": len(list((BASE / "copybooks").glob("*.cpy"))),
        "copybook_usage_count": copybook_usage_count,
        "per_program": results,
        "acceptance": (f"{'CLOSED' if not errors else 'PARTIAL'} - {len(results)}/{len(programs)} programs "
                       f"fully COPY-expanded and symbol-resolved; {len(errors)} failed (recorded, not silently skipped)"),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"resolved={len(results)}/{len(programs)} failed={len(errors)}")
    if errors:
        print(json.dumps(errors, indent=2))
    print(f"copybooks referenced: {len(all_copybooks)}/{manifest['total_copybooks_on_disk']}")
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
