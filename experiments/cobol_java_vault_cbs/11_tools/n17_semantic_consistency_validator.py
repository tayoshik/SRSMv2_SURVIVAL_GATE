#!/usr/bin/env python3
"""N17 - Semantic Consistency Validator.

Detects data contradictions using N14's per-program def/use facts:

1. UNINITIALIZED_READ candidates: a field that is USED somewhere but
   never DEFINED anywhere in the same program (no MOVE/COMPUTE/ADD/etc.
   target with that name) and has no VALUE clause at declaration.
   LINKAGE SECTION fields are excluded (they are legitimately defined by
   the CALLER before invocation - that is the entire point of a
   parameter, not a bug) and FILE SECTION fields are excluded (a READ
   statement is their definition, and N12 does not model READ's def/use
   at all - flagging them here would only repeat OPEN-N16 already
   recorded for FILE_DEPENDENCY, not add information).

2. DEAD_DEFINITION candidates: a WORKING-STORAGE field that is DEFINED
   somewhere but never USED anywhere in the same program. Scoped to
   WORKING-STORAGE only (same LINKAGE/FILE exclusion reasoning as above,
   reversed: a LINKAGE output parameter is legitimately written and
   never locally "used" by design, since its purpose is to be read by
   the caller after return).

Both checks are heuristic and disclosed as such: they operate on N12's
already-disclosed coarse extraction for EVALUATE/STRING/UNSTRING/
INITIALIZE (marked AMBIGUOUS by N16), and control-flow-conditional
definition (a field defined only inside one IF branch still counts as
"defined" here, since this is a flat per-paragraph def/use union, not a
path-sensitive analysis) - real false positives are possible and
expected; every finding is reported as a candidate for review, not
asserted as a proven bug.
"""
import json
from collections import defaultdict
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N17_semantic_consistency_validation.json"


def main():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json"))
    n16 = json.load(open(FACT_GRAPH / "N16_ambiguity_classification.json"))

    ws_fields_by_program = {p["program"]: {f["name"] for f in p["working_storage_fields"]} for p in n09["per_program"]}
    linkage_fields_by_program = {p["program"]: {f["name"] for f in p["linkage_section_fields"]} for p in n09["per_program"]}
    file_fields_by_program = {p["program"]: {f["name"] for f in p["file_section_fields"]} for p in n09["per_program"]}
    value_initialized_by_program = {
        p["program"]: {f["name"] for f in p["working_storage_fields"] if f.get("value") is not None}
        for p in n09["per_program"]
    }

    defs_by_program = defaultdict(set)
    uses_by_program = defaultdict(set)
    for fact in n16["classified_facts"]:
        if fact["category"] not in ("DATA_DEPENDENCY", "CONDITION_DEPENDENCY"):
            continue
        program = fact["program"]
        payload = fact["payload"]
        defs_by_program[program].update(payload.get("defs", []))
        uses_by_program[program].update(payload.get("uses", []))

    uninitialized_read_candidates = []
    dead_definition_candidates = []
    for program in ws_fields_by_program:
        ws = ws_fields_by_program[program]
        linkage = linkage_fields_by_program[program]
        file_fields = file_fields_by_program[program]
        value_init = value_initialized_by_program[program]
        defs = defs_by_program.get(program, set())
        uses = uses_by_program.get(program, set())

        for name in uses:
            if name in linkage or name in file_fields:
                continue
            if name in ws and name not in defs and name not in value_init:
                uninitialized_read_candidates.append({"program": program, "field": name})

        for name in ws:
            if name in linkage:
                continue
            if name not in uses and name not in defs:
                continue  # never referenced at all anywhere - not a "dead definition", just an unused declaration; different finding, not tracked here
            if name in defs and name not in uses:
                dead_definition_candidates.append({"program": program, "field": name})

    manifest = {
        "node": "N17",
        "scope_note": "heuristic, disclosed - not path-sensitive, not a proof of a real defect. See module docstring.",
        "confirmed_false_positive_class": (
            "Group-level MOVE does not propagate to subfield def facts. Verified directly: "
            "ACCTMGMT.cob's WS-CURRENT-DATE is flagged UNINITIALIZED_READ because its only real "
            "definition is `MOVE FUNCTION CURRENT-DATE TO WS-CURRENT-DATE-DATA` - the def target "
            "recorded is the GROUP name (WS-CURRENT-DATE-DATA), not the subfield (WS-CURRENT-DATE), "
            "since N12's flat def/use extraction has no record-hierarchy awareness. Any "
            "UNINITIALIZED_READ candidate whose field name is a subfield of a group that appears as "
            "a MOVE target elsewhere in the same program should be treated as this false-positive "
            "class, not a real defect, until a hierarchy-aware pass is built (not attempted in this node)."
        ),
        "uninitialized_read_candidate_count": len(uninitialized_read_candidates),
        "dead_definition_candidate_count": len(dead_definition_candidates),
        "uninitialized_read_candidates": uninitialized_read_candidates,
        "dead_definition_candidates": dead_definition_candidates,
        "acceptance": (f"CLOSED - {len(uninitialized_read_candidates)} uninitialized-read candidates, "
                       f"{len(dead_definition_candidates)} dead-definition candidates recorded as review items, "
                       f"not asserted as proven defects"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"uninitialized_read_candidates: {len(uninitialized_read_candidates)}")
    print(f"dead_definition_candidates: {len(dead_definition_candidates)}")
    print(json.dumps(uninitialized_read_candidates[:10], indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
