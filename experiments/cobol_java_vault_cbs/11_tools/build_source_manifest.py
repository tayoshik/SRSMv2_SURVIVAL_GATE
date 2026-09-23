#!/usr/bin/env python3
"""
Source Manifest Builder for VAULT-CBS COBOL Independent Verification Trial.

Mechanical, regex-based structural inventory of COBOL constructs.
This tool does NOT interpret business logic and does NOT translate anything.
It only records WHERE each of a fixed list of syntactic constructs occurs,
so that every occurrence can later be assigned TRANSLATED / OPEN /
IGNORED_WITH_REASON and Silent Omission can be measured as:

    TOTAL = TRANSLATED + OPEN + IGNORED_WITH_REASON + SILENTLY_OMITTED

Constructs tracked (per instructions, section 20):
PROGRAM-ID, SECTION, PARAGRAPH, COPY, CALL, PERFORM, PERFORM THRU, IF,
EVALUATE, GO TO, READ, WRITE, REWRITE, OPEN, CLOSE, PIC, COMP, COMP-3,
REDEFINES, OCCURS, OCCURS DEPENDING ON, 88-level.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY_DIR = ROOT / "02_inventory"
COBOL_LIST = INVENTORY_DIR / "cobol_files.txt"

# Regexes are applied to the UPPERCASED, comment-stripped line.
# COBOL free-format comments start with *>
PATTERNS = [
    ("PROGRAM-ID", re.compile(r"^\s*PROGRAM-ID\.")),
    ("SECTION", re.compile(r"^\s*[A-Z0-9][A-Z0-9-]*\s+SECTION\s*\.")),
    ("COPY", re.compile(r"\bCOPY\s+[A-Z0-9-]+")),
    ("PERFORM_THRU", re.compile(r"\bPERFORM\b.*\b(THRU|THROUGH)\b")),
    ("PERFORM", re.compile(r"\bPERFORM\b")),
    ("CALL", re.compile(r"\bCALL\b")),
    ("EVALUATE", re.compile(r"\bEVALUATE\b")),
    ("IF", re.compile(r"^\s*IF\b|\s+IF\b")),
    ("GO_TO", re.compile(r"\bGO\s+TO\b")),
    ("READ", re.compile(r"\bREAD\b")),
    ("WRITE", re.compile(r"\bWRITE\b")),
    ("REWRITE", re.compile(r"\bREWRITE\b")),
    ("OPEN", re.compile(r"^\s*OPEN\b|\s+OPEN\b")),
    ("CLOSE", re.compile(r"^\s*CLOSE\b|\s+CLOSE\b")),
    ("OCCURS_DEPENDING_ON", re.compile(r"\bOCCURS\b.*\bDEPENDING\s+ON\b")),
    ("OCCURS", re.compile(r"\bOCCURS\b")),
    ("REDEFINES", re.compile(r"\bREDEFINES\b")),
    ("COMP-3", re.compile(r"\bCOMP-3\b|\bCOMPUTATIONAL-3\b|\bPACKED-DECIMAL\b")),
    ("COMP", re.compile(r"\bCOMP\b|\bCOMPUTATIONAL\b")),
    ("PIC", re.compile(r"\bPIC(TURE)?\b")),
    ("LEVEL-88", re.compile(r"^\s*88\s+[A-Z0-9]")),
]

# Paragraph names: a line consisting of a single label (col-area free format)
# ending in a period, not a reserved word, not a SECTION line, appearing
# under PROCEDURE DIVISION. We detect them heuristically.
PARAGRAPH_LINE = re.compile(r"^\s*([A-Z0-9][A-Z0-9-]*)\s*\.\s*$")
RESERVED_LABELS = {"END-IF", "END-EVALUATE", "END-PERFORM", "END-READ",
                    "END-WRITE", "END-ADD", "END-STRING", "END-COMPUTE",
                    "CONTINUE", "END-CALL", "GOBACK", "STOP", "END-SEARCH"}


def strip_comment(line: str) -> str:
    idx = line.find("*>")
    if idx != -1:
        line = line[:idx]
    # fixed-format comment indicator in column 7
    if len(line) > 6 and line[6] in ("*", "/"):
        return ""
    return line


def is_paragraph_line(raw_line: str, in_procedure_division: bool) -> str | None:
    if not in_procedure_division:
        return None
    m = PARAGRAPH_LINE.match(raw_line.strip())
    if not m:
        return None
    name = m.group(1)
    if name in RESERVED_LABELS:
        return None
    if name.endswith("DIVISION") or name.endswith("SECTION"):
        return None
    return name


def scan_file(path: Path):
    """Yield (line_no, construct, raw_line_stripped, detail) for one file."""
    in_procedure_division = False
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for lineno, raw in enumerate(f, start=1):
            stripped = raw.rstrip("\n")
            clean = strip_comment(stripped)
            upper = clean.upper()

            if re.search(r"\bPROCEDURE\s+DIVISION\b", upper):
                in_procedure_division = True

            para = is_paragraph_line(clean, in_procedure_division)
            if para:
                yield lineno, "PARAGRAPH", stripped.strip(), para

            for name, pat in PATTERNS:
                if pat.search(upper):
                    yield lineno, name, stripped.strip(), None


def main():
    files = [ln.strip() for ln in COBOL_LIST.read_text().splitlines() if ln.strip()]
    jsonl_path = INVENTORY_DIR / "source_manifest.jsonl"
    csv_path = INVENTORY_DIR / "source_manifest.csv"
    dep_path = INVENTORY_DIR / "dependency_graph.json"

    rows = []
    seq = 0
    dep_graph = {}  # program -> {"copy": [...], "call": [...]}
    current_program = None

    for relpath in files:
        p = Path(relpath)
        if not p.is_absolute():
            p = (ROOT / relpath).resolve()
        rel_for_report = relpath
        current_program = p.stem
        dep_graph.setdefault(current_program, {"file": rel_for_report, "copy": [], "call": []})

        for lineno, construct, text, detail in scan_file(p):
            seq += 1
            src_id = f"SRC-{seq:08d}"
            row = {
                "id": src_id,
                "file": rel_for_report,
                "program": current_program,
                "line": lineno,
                "construct": construct,
                "detail": detail,
                "text": text[:200],
            }
            rows.append(row)

            if construct == "COPY":
                m = re.search(r"\bCOPY\s+([A-Z0-9-]+)", text.upper())
                if m:
                    dep_graph[current_program]["copy"].append(m.group(1))
            elif construct == "CALL":
                m = re.search(r"\bCALL\s+[\"']([A-Z0-9-]+)[\"']", text.upper())
                if m:
                    dep_graph[current_program]["call"].append(m.group(1))

    with jsonl_path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "file", "program", "line", "construct", "detail", "text"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    with dep_path.open("w", encoding="utf-8") as f:
        json.dump(dep_graph, f, ensure_ascii=False, indent=2)

    # Summary counts
    from collections import Counter
    counts = Counter(r["construct"] for r in rows)
    print("TOTAL_SOURCE_IDS =", seq)
    for k in sorted(counts):
        print(f"  {k}: {counts[k]}")
    print("Files scanned:", len(files))
    print("Wrote:", jsonl_path)
    print("Wrote:", csv_path)
    print("Wrote:", dep_path)


if __name__ == "__main__":
    main()
