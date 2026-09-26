#!/usr/bin/env python3
"""N20 - Data/PIC Deterministic Mapper.

Maps N09's PIC metadata to CMIR declaration nodes for WORKING-STORAGE
fields only (LINKAGE fields are CALL parameters, mapped at the Java-
method-parameter level by a later node, not as var_decls; FILE SECTION
fields are deferred per the FILE_IO_NOT_MODELED OPEN category).

Three mapped shapes, all already in CMIR v0.1's real grammar (verified
by N19, no extension needed for these):
  - scalar DECIMAL  -> var_decl NAME DECIMAL int_digits dec_digits SIGNED/UNSIGNED
  - scalar STRING   -> var_decl NAME STRING length
  - OCCURS DECIMAL  -> array_decl NAME DECIMAL int_digits dec_digits SIGNED/UNSIGNED SIZE n
  - 88-level        -> const88_decl NAME PARENT <nearest ancestor 01/05/10/15> EQ operand

One explicitly deferred shape (found during this node, not before -
DECISION_LOG D006): group-level (no-PIC) fields have no CMIR
representation at all yet -> OPEN "GROUP_LEVEL_COMPOSITE_NOT_MODELED".

One explicitly deferred shape found by inspection: OCCURS on a STRING
field - CMIR's array_decl is DECIMAL-only (verified in cmir_grammar.txt).
Checked whether this actually occurs in the real 25 programs before
deciding how to handle it (see counts below), rather than assuming.
"""
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N20_data_pic_mapping.json"


def nearest_01_ancestor(field, fields_by_fqname):
    """Walk fq_name's dotted-path parents to find the owning 01-level
    record name, needed for const88_decl's PARENT slot."""
    parts = field["fq_name"].split(".")
    for i in range(len(parts) - 1, -1, -1):
        candidate_fq = ".".join(parts[:i]) if i > 0 else parts[0]
        cand = fields_by_fqname.get(candidate_fq)
        if cand and cand["level"] == 1:
            return cand["name"]
    return parts[0]


def map_field(field, fields_by_fqname):
    pic = field["pic"]
    if field.get("is_condition_name"):
        parent = nearest_01_ancestor(field, fields_by_fqname)
        return {"cmir_node": "const88_decl", "name": field["name"], "parent": parent,
                "condop": "EQ", "operand": {"kind": "STRING", "value": field["value"]}}
    if pic is None:
        return {"cmir_node": "OPEN", "reason_code": "GROUP_LEVEL_COMPOSITE_NOT_MODELED", "name": field["name"]}
    if field.get("redefines"):
        return {"cmir_node": "OPEN", "reason_code": "REDEFINES_ALIASING_NOT_MODELED", "name": field["name"],
                "redefines_base": field["redefines"]}

    if pic["kind"] == "DECIMAL":
        base = {"name": field["name"], "int_digits": pic["int_digits"], "dec_digits": pic["dec_digits"],
                "signed": pic["signed"]}
        if field.get("occurs"):
            return {"cmir_node": "array_decl", **base, "size": field["occurs"]}
        init = None
        if field.get("value") is not None:
            init = {"kind": "INIT_DECIMAL" if pic["dec_digits"] else "INIT_INT", "value": field["value"]}
        return {"cmir_node": "var_decl", "type": "DECIMAL", **base, "init": init}

    if pic["kind"] == "STRING":
        if field.get("occurs"):
            return {"cmir_node": "OPEN", "reason_code": "STRING_ARRAY_NOT_IN_GRAMMAR", "name": field["name"],
                    "detail": "CMIR array_decl is DECIMAL-only per v0.1 grammar; no STRING array production exists"}
        init = {"kind": "INIT_STRING", "value": field["value"]} if field.get("value") is not None else None
        return {"cmir_node": "var_decl", "type": "STRING", "name": field["name"], "length": pic["length"], "init": init}

    return {"cmir_node": "OPEN", "reason_code": "UNKNOWN_PIC_KIND", "name": field["name"], "pic": pic}


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))

    results = []
    counts = {"var_decl": 0, "array_decl": 0, "const88_decl": 0, "OPEN": 0}
    open_reason_counts = {}
    for prog in n09["per_program"]:
        fields_by_fqname = {f["fq_name"]: f for f in prog["working_storage_fields"]}
        mapped = []
        for field in prog["working_storage_fields"]:
            m = map_field(field, fields_by_fqname)
            mapped.append(m)
            counts[m["cmir_node"]] += 1
            if m["cmir_node"] == "OPEN":
                open_reason_counts[m["reason_code"]] = open_reason_counts.get(m["reason_code"], 0) + 1
        results.append({"program": prog["program"], "mapped_declarations": mapped})

    total = sum(counts.values())
    manifest = {
        "node": "N20",
        "total_working_storage_fields": total,
        "counts_by_cmir_node": counts,
        "open_reason_counts": open_reason_counts,
        "deterministic_mapping_rate": round((total - counts["OPEN"]) / total, 4) if total else 0,
        "per_program": results,
        "acceptance": (f"CLOSED - {total - counts['OPEN']}/{total} WORKING-STORAGE fields mapped to a concrete "
                       f"CMIR declaration node ({round((total - counts['OPEN']) / total * 100, 1)}%), "
                       f"{counts['OPEN']} explicit OPEN items (0 silent drops)"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("counts_by_cmir_node:", counts)
    print("open_reason_counts:", open_reason_counts)
    print("deterministic_mapping_rate:", manifest["deterministic_mapping_rate"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
