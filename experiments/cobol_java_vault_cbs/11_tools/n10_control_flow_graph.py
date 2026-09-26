#!/usr/bin/env python3
"""N10 - Control Flow Graph.

Builds a paragraph-level CFG per program from real PROCEDURE DIVISION
text. Verified by direct inspection before writing this (not assumed):
  - paragraph headers are column-0 lines matching `<NAME>.` alone (no
    leading whitespace) - confirmed against ACCTMGMT.cob's raw bytes.
  - no PROCEDURE DIVISION SECTION headers exist anywhere in this codebase
    (the one "SECTION." match is INPUT-OUTPUT SECTION in the ENVIRONMENT
    DIVISION) - so paragraphs are flat, no SECTION grouping needed.
  - PERFORM targets are always a single paragraph name, no THRU ranges
    (135/135 matches were single-target).
  - GO TO is always single-target (8/8 matches), always to an "-EXIT"
    idiom paragraph (early-return pattern), never GO TO ... DEPENDING ON.
  - EXIT PARAGRAPH (a modern early-return statement) appears too - it
    does not create an edge to another paragraph, just ends the current
    paragraph's execution early; recorded as a paragraph attribute, not
    a CFG edge.

Edges recorded: PERFORM (paragraph -> paragraph), GOTO (paragraph ->
paragraph). Dangling PERFORM/GOTO targets (referring to a paragraph name
that does not exist in the same program) are NOT silently dropped - they
become OPEN items, since PROCEDURE DIVISION-USING dispatch or COPY'd
paragraph text is a plausible cause that this node does not attempt to
resolve.
"""
import json
import re
from pathlib import Path

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
OUT_DIR = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = OUT_DIR / "N10_control_flow_graph.json"

PARA_HEADER_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*)\.\s*$")
# COBOL reserved words that also match "<WORD>." alone but are scope
# terminators/keywords, never real paragraph names - verified against
# actual PROCEDURE DIVISION content in this codebase before excluding.
RESERVED_TERMINATORS = {
    "END-IF", "END-EVALUATE", "END-PERFORM", "END-READ", "END-WRITE",
    "END-STRING", "END-UNSTRING", "END-CALL", "END-ADD", "END-SUBTRACT",
    "END-MULTIPLY", "END-DIVIDE", "ELSE", "CONTINUE", "STOP",
}


def strip_comment(line):
    idx = line.find("*>")
    return line[:idx] if idx != -1 else line


def find_procedure_division_text(text):
    m = re.search(r"PROCEDURE\s+DIVISION[^\n]*\n", text, re.IGNORECASE)
    if not m:
        return None
    return text[m.end():]


IMPLICIT_MAIN_NAME = "(IMPLICIT-MAIN)"


def split_paragraphs(proc_text):
    """Returns dict {paragraph_name: {"start_line": i, "body": [lines]}}
    in source order, using the column-0-bare-name-period rule.

    BUG FOUND AND FIXED: code between the PROCEDURE DIVISION header and
    the first NAMED paragraph (a real, common COBOL structure - e.g.
    ACCTMGMT.cob's LS-FUNCTION dispatch EVALUATE + GOBACK) was being
    silently discarded because `current` started as None and text was
    only appended once a named-paragraph header was seen. That dispatch
    logic is exactly what made CHECK-DIGIT/CLOSE-ACCOUNT (and everything
    they in turn PERFORM) look "unreachable" in the first pass - they
    were reachable, just from a paragraph this parser hadn't named yet.
    Fixed by giving pre-first-paragraph text an explicit synthetic name,
    IMPLICIT-MAIN, and treating it as the program's real entry point."""
    lines = proc_text.splitlines()
    paragraphs = {IMPLICIT_MAIN_NAME: {"start_line": 0, "body": []}}
    order = [IMPLICIT_MAIN_NAME]
    current = IMPLICIT_MAIN_NAME
    for i, raw in enumerate(lines):
        line = strip_comment(raw)
        if line and not line[0].isspace():
            m = PARA_HEADER_RE.match(line.strip())
            if m and m.group(1).upper() not in RESERVED_TERMINATORS:
                name = m.group(1).upper()
                paragraphs[name] = {"start_line": i, "body": []}
                order.append(name)
                current = name
                continue
        paragraphs[current]["body"].append(line)
    if not paragraphs[IMPLICIT_MAIN_NAME]["body"]:
        del paragraphs[IMPLICIT_MAIN_NAME]
        order.remove(IMPLICIT_MAIN_NAME)
    return paragraphs, order


WORD_RE = re.compile(r"[A-Za-z0-9-]+")
INLINE_PERFORM_KEYWORDS = {"UNTIL", "VARYING"}


def ends_control_transfer(body_lines):
    """True if the paragraph's last real statement is GOBACK, STOP RUN,
    or GO TO (all of which mean control never falls through to the next
    paragraph in source order). Scans backward past blank/comment lines
    to find the last non-empty line."""
    for raw in reversed(body_lines):
        line = strip_comment(raw).strip()
        if not line:
            continue
        up = line.upper().rstrip(".")
        return bool(re.match(r"^(GOBACK|STOP\s+RUN|GO\s+TO\s+[A-Za-z0-9-]+)$", up))
    return False  # empty paragraph - falls through


def extract_edges(body_lines):
    text = "\n".join(body_lines)
    tokens = WORD_RE.findall(text.upper())

    performs = set()
    gotos = set()
    for i, tok in enumerate(tokens):
        if tok == "PERFORM" and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            if nxt in INLINE_PERFORM_KEYWORDS:
                continue  # PERFORM UNTIL / PERFORM VARYING - inline loop control, no paragraph target
            if i + 2 < len(tokens) and tokens[i + 2] == "TIMES":
                continue  # PERFORM <count-or-var> TIMES - target is a count, not a paragraph
            performs.add(nxt)
        elif tok == "GO" and i + 1 < len(tokens) and tokens[i + 1] == "TO" and i + 2 < len(tokens):
            gotos.add(tokens[i + 2])
    performs = sorted(performs)
    gotos = sorted(gotos)
    has_exit_paragraph = bool(re.search(r"\bEXIT\s+PARAGRAPH\b", text, re.IGNORECASE))
    inline_perform_until = len(re.findall(r"PERFORM\s+UNTIL\b", text, re.IGNORECASE))
    inline_perform_varying = len(re.findall(r"PERFORM\s+VARYING\b", text, re.IGNORECASE))
    inline_perform_times = len(re.findall(r"PERFORM\s+.*\bTIMES\b", text, re.IGNORECASE))
    return {
        "performs": performs, "gotos": gotos, "has_exit_paragraph": has_exit_paragraph,
        "inline_perform_until": inline_perform_until, "inline_perform_varying": inline_perform_varying,
        "inline_perform_times": inline_perform_times,
    }


def main():
    programs = sorted((BASE / "src").glob("*.cob"))
    results = []
    total_dangling = 0

    for p in programs:
        text = p.read_text(encoding="utf-8", errors="replace")
        proc_text = find_procedure_division_text(text)
        if proc_text is None:
            results.append({"program": p.name, "status": "NO_PROCEDURE_DIVISION_FOUND"})
            continue

        paragraphs, order = split_paragraphs(proc_text)
        para_names = set(paragraphs.keys())
        nodes = {}
        dangling = []
        for idx, name in enumerate(order):
            edges = extract_edges(paragraphs[name]["body"])
            dangling_performs = [t for t in edges["performs"] if t not in para_names]
            dangling_gotos = [t for t in edges["gotos"] if t not in para_names]
            dangling.extend([("PERFORM", name, t) for t in dangling_performs]
                             + [("GOTO", name, t) for t in dangling_gotos])
            # implicit COBOL fall-through: if this paragraph's last real
            # statement is not GOBACK/STOP RUN/GO TO, control continues
            # into the next paragraph in source order (simplification:
            # only the paragraph's own literal last line is checked, not
            # every branch of a nested IF/EVALUATE inside it - disclosed).
            falls_through_to = None
            if not ends_control_transfer(paragraphs[name]["body"]) and idx + 1 < len(order):
                falls_through_to = order[idx + 1]
            edges["falls_through_to"] = falls_through_to
            nodes[name] = edges

        entry_paragraph = order[0] if order else None
        reachable = set()
        if entry_paragraph:
            stack = [entry_paragraph]
            while stack:
                cur = stack.pop()
                if cur in reachable or cur not in nodes:
                    continue
                reachable.add(cur)
                stack.extend(nodes[cur]["performs"] + nodes[cur]["gotos"])
                if nodes[cur]["falls_through_to"]:
                    stack.append(nodes[cur]["falls_through_to"])
        unreachable = sorted(para_names - reachable)

        total_dangling += len(dangling)
        results.append({
            "program": p.name, "status": "OK",
            "paragraph_count": len(order), "paragraph_order": order,
            "entry_paragraph": entry_paragraph,
            "nodes": nodes,
            "dangling_edges": [{"type": t, "from": f, "to": to} for t, f, to in dangling],
            "unreachable_paragraphs": unreachable,
        })

    n_ok = sum(1 for r in results if r["status"] == "OK")
    total_paragraphs = sum(r.get("paragraph_count", 0) for r in results)
    total_unreachable = sum(len(r.get("unreachable_paragraphs", [])) for r in results)

    manifest = {
        "node": "N10",
        "programs_processed": len(results),
        "programs_ok": n_ok,
        "total_paragraphs": total_paragraphs,
        "total_dangling_edges": total_dangling,
        "total_unreachable_paragraphs": total_unreachable,
        "per_program": results,
        "acceptance": (f"{'CLOSED' if n_ok == len(results) and total_dangling == 0 else 'PARTIAL'} - "
                       f"{n_ok}/{len(results)} programs CFG-built; {total_dangling} dangling PERFORM/GOTO edges, "
                       f"{total_unreachable} unreachable paragraphs (recorded, not silently dropped)"),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"programs_ok={n_ok}/{len(results)} total_paragraphs={total_paragraphs} "
          f"dangling_edges={total_dangling} unreachable={total_unreachable}")
    for r in results:
        if r.get("dangling_edges") or r.get("unreachable_paragraphs"):
            print(f"  {r['program']}: dangling={r.get('dangling_edges')} unreachable={r.get('unreachable_paragraphs')}")
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
