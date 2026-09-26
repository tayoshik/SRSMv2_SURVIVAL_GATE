#!/usr/bin/env python3
"""N18 - Semantic Fact Graph Baseline (Phase C's critical gate).

Freezes N13-N17's combined output as one fixed, hashed snapshot that
every later phase (D: CMIR mappers, E: SRSM resolver, ...) reads from -
they must treat this as read-only ground truth, not re-derive it.
"""
import hashlib
import json
from pathlib import Path

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
OUT = FACT_GRAPH / "N18_BASELINE.json"


def sha256_of(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def main():
    n13 = json.load(open(FACT_GRAPH / "N13_unified_semantic_facts.json"))
    n14 = json.load(open(FACT_GRAPH / "N14_local_fact_extraction.json"))
    n15 = json.load(open(FACT_GRAPH / "N15_cross_file_resolution.json"))
    n16 = json.load(open(FACT_GRAPH / "N16_ambiguity_classification.json"))
    n17 = json.load(open(FACT_GRAPH / "N17_semantic_consistency_validation.json"))

    # gate criteria - all must hold for this to be a valid baseline
    checks = {
        "N13_100pct_coverage": all(v["match"] for v in n13["coverage_check"].values()),
        "N14_100pct_resolution": n14["resolution_counts"]["UNRESOLVED"] == 0 and n14["resolution_counts"]["AMBIGUOUS"] == 0,
        "N15_0_call_mismatches": len(n15["binding_mismatches"]) == 0,
        "N16_all_classified": n16["total_facts_classified"] == n13["total_facts"],
        "N17_findings_disclosed_not_asserted": "confirmed_false_positive_class" in n17,
    }
    gate_pass = all(checks.values())

    baseline = {
        "node": "N18",
        "gate": "SEMANTIC-FACT-GRAPH-BASELINE",
        "gate_checks": checks,
        "gate_result": "PASS" if gate_pass else "FAIL",
        "total_facts": n16["total_facts_classified"],
        "classification_summary": n16["counts"],
        "consistency_findings": {
            "uninitialized_read_candidates": n17["uninitialized_read_candidate_count"],
            "dead_definition_candidates": n17["dead_definition_candidate_count"],
        },
        "source_node_hashes": {
            "N13": sha256_of(n13["facts"]),
            "N14": sha256_of(n14["enriched_facts"]),
            "N15": sha256_of(n15["call_parameter_bindings"]),
            "N16": sha256_of(n16["classified_facts"]),
            "N17": sha256_of(n17["uninitialized_read_candidates"] + n17["dead_definition_candidates"]),
        },
        "frozen": True,
        "note": "This file is the READ-ONLY baseline for every later phase. Phase D-M nodes must reference it, not re-derive N13-N17 independently.",
    }
    baseline["baseline_hash"] = sha256_of(baseline["source_node_hashes"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(baseline, open(OUT, "w", encoding="utf-8"), indent=2)
    print("gate_checks:", json.dumps(checks, indent=2))
    print("gate_result:", baseline["gate_result"])
    print("baseline_hash:", baseline["baseline_hash"])
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
