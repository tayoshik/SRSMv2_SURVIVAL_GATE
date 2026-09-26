#!/usr/bin/env python3
"""N16 - Ambiguity Detector.

Classifies every N13 semantic fact as DETERMINISTIC / AMBIGUOUS /
UNSUPPORTED, using rules driven by what N09-N15 actually verified about
each construct - not a guess. Reasoning per category:

- DATA_DECLARATION: DETERMINISTIC by default (N09's parser is verified
  25/25). Downgraded to AMBIGUOUS if the field has REDEFINES (storage
  aliasing implications are not yet reasoned about by any node - N12's
  dataflow facts do not know that writing through a REDEFINES alias
  also mutates the base storage) or belongs to a FILE_SECTION (tied to
  file-I/O semantics no node has modeled - see FILE_DEPENDENCY below).
- CONTROL_FLOW_EDGE / FALLTHROUGH_EDGE: DETERMINISTIC (N10 verified 0
  dangling edges, 0 unreachable paragraphs after its own bug fixes).
- CALL_EDGE: DETERMINISTIC (N15 verified all 14 real CALL sites bind
  cleanly, 0 mismatches).
- FILE_DEPENDENCY: UNSUPPORTED. N11 only captured the SELECT/ASSIGN
  declaration; no node models OPEN/READ/WRITE/CLOSE/START/DELETE/
  REWRITE statement semantics at all (N12's tokenizer treats them as
  statement-boundary keywords, deliberately not attempting def/use
  extraction for them - see n12's TOP_VERBS comment). This is a real,
  currently-unaddressed capability gap, not a false negative.
- DATA_DEPENDENCY / CONDITION_DEPENDENCY: DETERMINISTIC for verbs N12
  gave full def/use fidelity (MOVE, COMPUTE, ADD, SUBTRACT, MULTIPLY,
  DIVIDE, IF, WHEN). AMBIGUOUS for verbs N12 explicitly marked "coarse"
  (EVALUATE, STRING, UNSTRING, INITIALIZE - all identifiers recorded as
  both use and def since a fine split was not attempted for these lower-
  frequency verbs, disclosed in n12's own docstring).

This is the FIRST node to actually use the "coarse" flag N12 recorded on
some facts three nodes ago - showing why that flag was worth keeping
instead of discarding once N12 itself closed.
"""
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N16_ambiguity_classification.json"

COARSE_VERBS = {"EVALUATE", "STRING", "UNSTRING", "INITIALIZE"}
FILE_SECTION_MARKERS = {"file_section_fields"}


def classify(fact):
    cat = fact["category"]
    payload = fact["payload"]

    if cat == "DATA_DECLARATION":
        if payload.get("redefines"):
            return "AMBIGUOUS", "REDEFINES storage-aliasing not modeled by any node yet"
        if payload.get("division_section") == "file_section_fields":
            return "AMBIGUOUS", "FILE SECTION field tied to unmodeled file-I/O semantics"
        return "DETERMINISTIC", "N09 symbol resolution verified 25/25 programs, 0 failures"

    if cat in ("CONTROL_FLOW_EDGE", "FALLTHROUGH_EDGE"):
        return "DETERMINISTIC", "N10 CFG verified 0 dangling edges, 0 unreachable paragraphs"

    if cat == "CALL_EDGE":
        return "DETERMINISTIC", "N15 verified all real CALL sites bind cleanly, 0 mismatches"

    if cat == "FILE_DEPENDENCY":
        return "UNSUPPORTED", "no node models OPEN/READ/WRITE/CLOSE/START/DELETE/REWRITE statement semantics"

    if cat in ("DATA_DEPENDENCY", "CONDITION_DEPENDENCY"):
        verb = payload.get("verb")
        if payload.get("coarse") or verb in COARSE_VERBS:
            return "AMBIGUOUS", f"N12 recorded {verb} with coarse (undifferentiated use=def) extraction, not fine-grained"
        return "DETERMINISTIC", f"N12/N14 verified fine-grained def/use extraction for {verb}, 100% identifier resolution"

    return "UNSUPPORTED", f"unrecognized category {cat!r} - should not happen given N13's schema validation"


def main():
    n13 = json.load(open(FACT_GRAPH / "N13_unified_semantic_facts.json"))

    classified = []
    counts = {"DETERMINISTIC": 0, "AMBIGUOUS": 0, "UNSUPPORTED": 0}
    counts_by_category = {}
    reasons = {}
    for fact in n13["facts"]:
        classification, reason = classify(fact)
        counts[classification] += 1
        counts_by_category.setdefault(fact["category"], {"DETERMINISTIC": 0, "AMBIGUOUS": 0, "UNSUPPORTED": 0})
        counts_by_category[fact["category"]][classification] += 1
        reasons.setdefault((classification, reason), 0)
        reasons[(classification, reason)] += 1
        classified.append({**fact, "classification": classification, "classification_reason": reason})

    total = len(classified)
    manifest = {
        "node": "N16",
        "total_facts_classified": total,
        "counts": counts,
        "counts_by_category": counts_by_category,
        "reason_breakdown": [{"classification": c, "reason": r, "count": n} for (c, r), n in
                              sorted(reasons.items(), key=lambda kv: -kv[1])],
        "classified_facts": classified,
        "acceptance": f"CLOSED - {total}/{total} facts classified, 0 left UNCLASSIFIED",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print("counts:", counts)
    print("counts_by_category:", json.dumps(counts_by_category, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
