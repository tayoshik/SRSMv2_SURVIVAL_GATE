#!/usr/bin/env python3
"""N28 (continued) - render N26's structured target labels into actual
model INPUT TEXT per N25's schema.

For each N26 example, renders:
  <COBOL>    the ENCLOSING PARAGRAPH's full source text (v1 scope: not
             the single statement's exact line - N26 already recorded
             source_span as UNAVAILABLE_AT_PARAGRAPH_GRANULARITY, so
             this rendering honestly matches that granularity, not
             claiming more precision than the corpus actually has)
  <LOCAL_FACTS>  PIC/type facts for the source_operand and target_operand
             specifically (not the whole symbol table - keeps input
             length bounded and directly relevant)
  <DECIDE>   the query marker

Tags reuse the exact same literal-text convention every prior step of
this trial (B0-B3.2) already uses for the char-level tokenizer (e.g.
<COBOL>...</COBOL>) - no new tokenizer or vocabulary needed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n10_control_flow_graph import find_procedure_division_text, split_paragraphs  # noqa: E402

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N28_rendered_corpus.jsonl"

TAG_COBOL_OPEN, TAG_COBOL_CLOSE = "<COBOL>\n", "\n</COBOL>\n"
TAG_FACTS_OPEN, TAG_FACTS_CLOSE = "<LOCAL_FACTS>\n", "\n</LOCAL_FACTS>\n"
TAG_DECIDE = "<DECIDE>"


def field_lookup(program_fields_by_name, name):
    if name is None or name not in program_fields_by_name:
        return None
    f = program_fields_by_name[name]
    if f["pic"] is None:
        return f"{name}: GROUP"
    if f["pic"]["kind"] == "DECIMAL":
        sign = "SIGNED" if f["pic"]["signed"] else "UNSIGNED"
        return f"{name}: DECIMAL({f['pic']['int_digits']},{f['pic']['dec_digits']}) {sign}"
    return f"{name}: STRING({f['pic']['length']})"


def build_paragraph_cache(n09):
    """program -> {paragraph_name: source_text}, program -> {field_name: field_dict}"""
    para_text = {}
    field_by_name = {}
    for prog in n09["per_program"]:
        program = prog["program"]
        field_by_name[program] = {f["name"]: f for f in prog["working_storage_fields"] + prog["linkage_section_fields"]}
        try:
            text = (BASE / "src" / program).read_text(encoding="utf-8", errors="replace")
            proc_text = find_procedure_division_text(text)
            if proc_text is None:
                continue
            paragraphs, order = split_paragraphs(proc_text)
            para_text[program] = {name: "\n".join(paragraphs[name]["body"]) for name in order}
        except FileNotFoundError:
            continue
    return para_text, field_by_name


def render_example(ex, para_text, field_by_name):
    program = ex["source_path"]
    paragraph = ex.get("paragraph")
    cobol_text = para_text.get(program, {}).get(paragraph, "")
    fields = field_by_name.get(program, {})

    facts_lines = []
    for key in ("source_operand", "target_operand"):
        line = field_lookup(fields, ex.get(key))
        if line:
            facts_lines.append(line)
    facts_text = "\n".join(facts_lines)

    rendered = (TAG_COBOL_OPEN + cobol_text + TAG_COBOL_CLOSE
                + (TAG_FACTS_OPEN + facts_text + TAG_FACTS_CLOSE if facts_text else "")
                + TAG_DECIDE)
    return rendered


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    para_text, field_by_name = build_paragraph_cache(n09)

    n_rendered = 0
    n_empty_cobol = 0
    lengths = []
    with open(OUT, "w", encoding="utf-8") as out_f:
        for line in open(FACT_GRAPH / "N26_teacher_corpus.jsonl", encoding="utf-8"):
            ex = json.loads(line)
            rendered = render_example(ex, para_text, field_by_name)
            if not rendered.split(TAG_COBOL_CLOSE)[0].replace(TAG_COBOL_OPEN, "").strip():
                n_empty_cobol += 1
            lengths.append(len(rendered))
            out_f.write(json.dumps({**ex, "rendered_input": rendered}) + "\n")
            n_rendered += 1

    summary = {
        "node": "N28-render", "total_rendered": n_rendered, "empty_cobol_segment_count": n_empty_cobol,
        "input_length_stats": {"min": min(lengths), "max": max(lengths),
                                 "mean": sum(lengths) / len(lengths)} if lengths else {},
        "acceptance": (f"{'PARTIAL' if n_empty_cobol else 'CLOSED'} - {n_rendered} examples rendered, "
                        f"{n_empty_cobol} with an empty <COBOL> segment (paragraph text lookup failed - "
                        f"recorded, not silently dropped)"),
    }
    json.dump(summary, open(FACT_GRAPH / "N28_render_summary.json", "w", encoding="utf-8"), indent=2)
    print(json.dumps(summary, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
