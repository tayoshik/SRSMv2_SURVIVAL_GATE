#!/usr/bin/env python3
"""N14 - Local Fact Extraction.

Enriches every DATA_DEPENDENCY / CONDITION_DEPENDENCY fact from N13 with
PIC-type metadata for each identifier it references, by joining against
N09's symbol table (per-program, matched on the field's bare `name`,
since N12's def/use facts use bare identifiers, not fully-qualified
paths). This is new information N12's token-level extraction did not
have access to - it never looked at N09's output at all.

Three resolution outcomes per identifier reference, all recorded (never
silently dropped):
  - RESOLVED_UNIQUE: exactly one symbol-table entry matches the bare name
    in that program - type metadata attached.
  - AMBIGUOUS: more than one entry shares that bare name in the same
    program (e.g. a name reused inside different copybook-derived
    records) - all candidates recorded, no metadata guessed. This is
    exactly the kind of fact N16 (Ambiguity Detector) exists to consume.
  - UNRESOLVED: no symbol-table entry matches at all - could be a
    genuine gap in this node's own COBOL-reserved-word exclusion list,
    a loop-index literal integer that was mis-tokenized as an
    identifier, or something this program's front-end has not modeled
    yet. Recorded, not guessed at.
"""
import json
from collections import defaultdict
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N14_local_fact_extraction.json"


def build_symbol_index(n09):
    """{program: {bare_name: [field_dict, ...]}}"""
    idx = {}
    for prog in n09["per_program"]:
        by_name = defaultdict(list)
        for section in ("working_storage_fields", "file_section_fields", "linkage_section_fields"):
            for f in prog[section]:
                by_name[f["name"]].append(f)
        idx[prog["program"]] = by_name
    return idx


def resolve_identifier(name, symbol_index_for_program):
    candidates = symbol_index_for_program.get(name, [])
    if len(candidates) == 1:
        return "RESOLVED_UNIQUE", candidates
    elif len(candidates) > 1:
        return "AMBIGUOUS", candidates
    else:
        return "UNRESOLVED", []


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    n13 = json.load(open(FACT_GRAPH / "N13_unified_semantic_facts.json"))
    symbol_index = build_symbol_index(n09)

    enriched = []
    resolution_counts = {"RESOLVED_UNIQUE": 0, "AMBIGUOUS": 0, "UNRESOLVED": 0}
    unresolved_names = defaultdict(int)

    for fact in n13["facts"]:
        if fact["category"] not in ("DATA_DEPENDENCY", "CONDITION_DEPENDENCY"):
            continue
        program = fact["program"]
        sym_for_prog = symbol_index.get(program, {})
        payload = fact["payload"]
        idents = sorted(set(payload.get("uses", []) + payload.get("defs", [])))
        resolutions = {}
        for ident in idents:
            status, candidates = resolve_identifier(ident, sym_for_prog)
            resolution_counts[status] += 1
            if status == "UNRESOLVED":
                unresolved_names[ident] += 1
            resolutions[ident] = {"status": status, "candidates": [
                {"fq_name": c["fq_name"], "level": c["level"], "pic": c["pic"], "occurs": c["occurs"]}
                for c in candidates
            ]}
        enriched.append({**fact, "identifier_resolutions": resolutions})

    total_idents = sum(resolution_counts.values())
    top_unresolved = sorted(unresolved_names.items(), key=lambda kv: -kv[1])[:20]

    manifest = {
        "node": "N14",
        "facts_enriched": len(enriched),
        "total_identifier_references": total_idents,
        "resolution_counts": resolution_counts,
        "resolution_rate_unique": round(resolution_counts["RESOLVED_UNIQUE"] / total_idents, 4) if total_idents else 0,
        "top_unresolved_identifiers": top_unresolved,
        "enriched_facts": enriched,
        "acceptance": (f"CLOSED - {len(enriched)} facts enriched, {total_idents} identifier references classified "
                       f"(RESOLVED_UNIQUE={resolution_counts['RESOLVED_UNIQUE']}, AMBIGUOUS={resolution_counts['AMBIGUOUS']}, "
                       f"UNRESOLVED={resolution_counts['UNRESOLVED']}), none silently dropped"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"facts_enriched={len(enriched)} total_idents={total_idents}")
    print("resolution_counts:", resolution_counts)
    print("resolution_rate_unique:", manifest["resolution_rate_unique"])
    print("top_unresolved:", top_unresolved)
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
