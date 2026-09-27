#!/usr/bin/env python3
"""Section 20 - Under-Specification Ledger.

Separates genuine under-specification (the deterministic mapper itself
could not resolve a construct - Class B, per the master instruction's
Section 5) from deliberately-wrong candidates (Class A, mechanical
corruptions). These are BOTH currently folded into decision=OPEN's
"NOT_SAFE_TO_ACCEPT" bucket for Stage 1 training/eval purposes, which
is DEFENSIBLE for the binary safety decision (both truly should not be
blindly ACCEPTed) but conflates two different underlying problems that
need different solutions (a validity check vs. recognizing insufficient
evidence) - this ledger makes that distinction explicit and auditable,
without changing Stage 1's existing training data or labels.

Populated from N26's own real decision=OPEN examples (all built from
N21/N23's genuine unresolved-mapping records, D017-era) - no invented
cases.
"""
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH.parent / "IR22" / "12_evidence" / "UNDER_SPECIFICATION_LEDGER.jsonl"

# Mapping from real, already-observed open_reason codes to IR22 layer/boundary,
# per the existing IR22_LAYER_REGISTRY.yaml/IR22_BOUNDARY_REGISTRY.jsonl (D018) -
# not invented here, cross-referenced against the already-established registry.
REASON_TO_IR22 = {
    "GROUP_LEVEL_COMPOSITE_NOT_MODELED": {
        "ir22_layer": "L06/L12/L13", "ir22_boundary": "T03_06 / T03_12 / T03_13",
        "missing_semantic_capability": "statement-level resolution of subscripted/qualified group-member references against N24B's group_decl tree",
        "required_evidence": "N24B's schema-level group representation exists (N24B-STRUCTURAL-PASS), but N21/N22/N23's statement parsers were never updated to consume it (D032/IQ-002, disclosed since D010)",
        "possible_future_closure_mechanism": "extend N21/N22/N23's shared tokenizer to recognize array_of_group_ref and resolve it against N24B's group_decl tree - IQ-002 in IMPROVEMENT_QUEUE.jsonl",
    },
    "STATEMENT_PARSE_FAILED": {
        "ir22_layer": "N/A (parser infrastructure, not a semantic layer)", "ir22_boundary": "N/A",
        "missing_semantic_capability": "N/A - this is a tooling limitation (2 real cases, N21's parser could not tokenize the statement at all), not a missing semantic capability per se",
        "required_evidence": "the 2 real statements' exact syntax (OFACCHK0.cob, D011's own investigation)",
        "possible_future_closure_mechanism": "extend N21's statement tokenizer to handle the specific syntax pattern that failed",
    },
    "FILE_IO_NOT_MODELED": {
        "ir22_layer": "L14", "ir22_boundary": "T03_14",
        "missing_semantic_capability": "file IO semantics (SELECT/FD/OPEN/CLOSE/READ/WRITE/REWRITE/START/FILE STATUS/INVALID KEY) - the construct is recognized/attempted but no semantic model exists",
        "required_evidence": "L14 was never designed (IQ-001 in IMPROVEMENT_QUEUE.jsonl, HIGH severity, single largest remaining scope gap - FILEIO0.cob alone has 253 N26 examples)",
        "possible_future_closure_mechanism": "design and implement L14's IO semantic model - the highest-value remaining deterministic-coverage gap per IQ-001",
    },
}


def main():
    examples = [json.loads(l) for l in open(FACT_GRAPH / "N26_teacher_corpus.jsonl")]
    open_examples = [e for e in examples if e.get("decision") == "OPEN"]
    print(f"total decision=OPEN examples: {len(open_examples)}", flush=True)

    ledger_entries = []
    by_reason_count = {}
    for ex in open_examples:
        reason = ex.get("open_reason")
        by_reason_count[reason] = by_reason_count.get(reason, 0) + 1
        ir22_info = REASON_TO_IR22.get(reason, {
            "ir22_layer": "OPEN (reason code not yet mapped)", "ir22_boundary": "OPEN",
            "missing_semantic_capability": "OPEN - unmapped reason code",
            "required_evidence": "OPEN", "possible_future_closure_mechanism": "OPEN",
        })
        entry = {
            "example_id": ex["example_id"], "source_id": ex.get("source_id"),
            "candidate_id": ex["example_id"],  # this corpus does not yet have a separate candidate_id concept
            "program": ex.get("source_path"), "paragraph": ex.get("paragraph"),
            "construct_family": ex.get("construct_family"),
            "reason_open": reason,
            "deterministic_mapper_status": "confirmed OPEN by N21/N23 (real, verified determination - not a guess)",
            "split": ex.get("split"),
            **ir22_info,
            "class": "B_genuine_under_specification",
        }
        ledger_entries.append(entry)

    with open(OUT, "w", encoding="utf-8") as f:
        for e in ledger_entries:
            f.write(json.dumps(e) + "\n")

    summary = {"total_under_specification_cases": len(ledger_entries), "by_reason": by_reason_count,
               "by_split": {s: sum(1 for e in ledger_entries if e["split"] == s) for s in ("train", "validation", "test")}}
    print(json.dumps(summary, indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
