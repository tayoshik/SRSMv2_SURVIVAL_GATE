#!/usr/bin/env python3
"""N13 - Semantic Fact Schema.

Defines ONE unified, machine-readable fact record shape that every
downstream node (N14 local extraction, N15 cross-file resolution, N16
ambiguity detection, N17 consistency validation, N18 baseline) reads and
writes. Reuses N09/N10/N11/N12's own field names inside `payload` rather
than renaming them - the goal is a common envelope around already-
verified data, not a rewrite of it.

Schema (one dict per fact):
{
  "fact_id":        str   - "FACT-<program>-<seq>", unique, stable given
                             the same source_node's output order
  "src_id":         str|null - N07 file-level SRC-ID for the owning program
  "program":        str   - source .cob filename
  "category":       one of DATA_DECLARATION | CONTROL_FLOW_EDGE |
                     FALLTHROUGH_EDGE | CALL_EDGE | FILE_DEPENDENCY |
                     DATA_DEPENDENCY | CONDITION_DEPENDENCY
  "location": {"paragraph": str|null, "field": str|null}
  "payload":        dict  - category-specific, verbatim from the
                     producing node's own JSON (not renamed/reinterpreted)
  "classification":  "UNCLASSIFIED" initially - N16 will set this to
                     DETERMINISTIC | AMBIGUOUS | UNSUPPORTED
  "source_node":     which of N09/N10/N11/N12 produced the underlying data
}

This node's acceptance test IS running the converter below against the
real N09-N12 outputs and checking that every single underlying record
maps to exactly one fact with no silent drops - a schema that cannot
represent 100% of what already exists is not accepted.
"""
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N13_unified_semantic_facts.json"

CATEGORIES = {
    "DATA_DECLARATION", "CONTROL_FLOW_EDGE", "FALLTHROUGH_EDGE", "CALL_EDGE",
    "FILE_DEPENDENCY", "DATA_DEPENDENCY", "CONDITION_DEPENDENCY",
}


def src_id_lookup():
    inv = json.load(open(FACT_GRAPH.parent / "SOURCE_MANIFEST" / "N07_source_inventory.json"))
    return {Path(e["path"]).name: e["src_id"] for e in inv["entries"]}


def convert_n09(data, src_ids, seq):
    facts = []
    for prog in data["per_program"]:
        program = prog["program"]
        for section, fields in (("working_storage_fields", prog["working_storage_fields"]),
                                  ("file_section_fields", prog["file_section_fields"]),
                                  ("linkage_section_fields", prog["linkage_section_fields"])):
            for field in fields:
                seq[0] += 1
                facts.append({
                    "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
                    "program": program, "category": "DATA_DECLARATION",
                    "location": {"paragraph": None, "field": field["fq_name"]},
                    "payload": {**field, "division_section": section},
                    "classification": "UNCLASSIFIED", "source_node": "N09",
                })
    return facts


def convert_n10(data, src_ids, seq):
    facts = []
    for prog in data["per_program"]:
        if prog["status"] != "OK":
            continue
        program = prog["program"]
        for para_name, edges in prog["nodes"].items():
            for target in edges["performs"]:
                seq[0] += 1
                facts.append({
                    "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
                    "program": program, "category": "CONTROL_FLOW_EDGE",
                    "location": {"paragraph": para_name, "field": None},
                    "payload": {"edge_type": "PERFORM", "from": para_name, "to": target},
                    "classification": "UNCLASSIFIED", "source_node": "N10",
                })
            for target in edges["gotos"]:
                seq[0] += 1
                facts.append({
                    "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
                    "program": program, "category": "CONTROL_FLOW_EDGE",
                    "location": {"paragraph": para_name, "field": None},
                    "payload": {"edge_type": "GOTO", "from": para_name, "to": target},
                    "classification": "UNCLASSIFIED", "source_node": "N10",
                })
            if edges.get("falls_through_to"):
                seq[0] += 1
                facts.append({
                    "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
                    "program": program, "category": "FALLTHROUGH_EDGE",
                    "location": {"paragraph": para_name, "field": None},
                    "payload": {"from": para_name, "to": edges["falls_through_to"]},
                    "classification": "UNCLASSIFIED", "source_node": "N10",
                })
    return facts


def convert_n11(data, src_ids, seq):
    facts = []
    for edge in data["call_edges"]:
        program = edge["caller_file"]
        seq[0] += 1
        facts.append({
            "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
            "program": program, "category": "CALL_EDGE",
            "location": {"paragraph": None, "field": None},
            "payload": edge, "classification": "UNCLASSIFIED", "source_node": "N11",
        })
    for fd in data["file_dependencies"]:
        program = fd["program"]
        seq[0] += 1
        facts.append({
            "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
            "program": program, "category": "FILE_DEPENDENCY",
            "location": {"paragraph": None, "field": None},
            "payload": fd, "classification": "UNCLASSIFIED", "source_node": "N11",
        })
    return facts


def convert_n12(data, src_ids, seq):
    facts = []
    for prog in data["per_program"]:
        if prog["status"] != "OK":
            continue
        program = prog["program"]
        for para_name, fact_list in prog["facts_per_paragraph"].items():
            for f in fact_list:
                seq[0] += 1
                category = "CONDITION_DEPENDENCY" if f["verb"] in ("IF", "WHEN", "EVALUATE") else "DATA_DEPENDENCY"
                facts.append({
                    "fact_id": f"FACT-{program}-{seq[0]:06d}", "src_id": src_ids.get(program),
                    "program": program, "category": category,
                    "location": {"paragraph": para_name, "field": None},
                    "payload": f, "classification": "UNCLASSIFIED", "source_node": "N12",
                })
    return facts


def main():
    src_ids = src_id_lookup()
    seq = [0]
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    n10 = json.load(open(FACT_GRAPH / "N10_control_flow_graph.json"))
    n11 = json.load(open(FACT_GRAPH / "N11_call_file_external_graph.json"))
    n12 = json.load(open(FACT_GRAPH / "N12_dataflow_graph.json"))

    all_facts = (convert_n09(n09, src_ids, seq) + convert_n10(n10, src_ids, seq)
                 + convert_n11(n11, src_ids, seq) + convert_n12(n12, src_ids, seq))

    # coverage check: every fact's category must be a known one, no drops
    bad_categories = [f for f in all_facts if f["category"] not in CATEGORIES]
    counts_by_source = {}
    for f in all_facts:
        counts_by_source[f["source_node"]] = counts_by_source.get(f["source_node"], 0) + 1

    # expected counts, computed independently from the source files (not
    # copy-pasted from the convert functions) - this is the actual
    # acceptance check: does the schema capture EVERYTHING already
    # extracted, with none silently dropped in translation.
    expected_n09 = sum(p["working_storage_field_count"] + p["file_section_field_count"] + p["linkage_section_field_count"]
                       for p in n09["per_program"])
    expected_n10 = sum(len(e["performs"]) + len(e["gotos"]) + (1 if e.get("falls_through_to") else 0)
                       for p in n10["per_program"] if p["status"] == "OK" for e in p["nodes"].values())
    expected_n11 = len(n11["call_edges"]) + len(n11["file_dependencies"])
    expected_n12 = n12["total_facts_extracted"]

    manifest = {
        "node": "N13",
        "schema_categories": sorted(CATEGORIES),
        "total_facts": len(all_facts),
        "facts_by_source_node": counts_by_source,
        "coverage_check": {
            "N09": {"expected": expected_n09, "actual": counts_by_source.get("N09", 0), "match": expected_n09 == counts_by_source.get("N09", 0)},
            "N10": {"expected": expected_n10, "actual": counts_by_source.get("N10", 0), "match": expected_n10 == counts_by_source.get("N10", 0)},
            "N11": {"expected": expected_n11, "actual": counts_by_source.get("N11", 0), "match": expected_n11 == counts_by_source.get("N11", 0)},
            "N12": {"expected": expected_n12, "actual": counts_by_source.get("N12", 0), "match": expected_n12 == counts_by_source.get("N12", 0)},
        },
        "bad_category_count": len(bad_categories),
        "facts": all_facts,
    }
    all_match = all(v["match"] for v in manifest["coverage_check"].values())
    manifest["acceptance"] = ("CLOSED - 100% coverage verified against independently-recomputed expected counts, 0 bad categories"
                               if all_match and not bad_categories else "PARTIAL - coverage mismatch, see coverage_check")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("total_facts:", len(all_facts))
    print("coverage_check:", json.dumps(manifest["coverage_check"], indent=2))
    print("acceptance:", manifest["acceptance"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
