#!/usr/bin/env python3
"""DOE-5G (D071) G0/G1 - relation schema freeze + verified graph
extraction, for the 2 buildable graph tasks (G17 cross-file
dependency, G19 missing-relation ranking). G18/G20 are BLOCKED (no
business-rule/design documents or Java modernization output exist in
this trial - see D071) and are NOT built here.

Ground truth source: N09_symbol_copybook_resolution.json's
Program<->Copybook usage table - a REAL, already-deterministically-
resolved relation (never fabricated, never AI-constructed), per the
user's explicit "graph truth must come from deterministic/verified
sources" principle.

G17 is a binary (program, candidate_copybook) relation-classification
task: TRUE iff candidate_copybook is in program's actual
copybooks_used list, per N09. G19 (missing-relation ranking) is NOT a
separately-generated dataset - it is a different AGGREGATION of the
same G17 pairwise records: group by query_group_id (one true edge
masked per program), rank candidates by predicted score, compute
MRR/Hits@k at analysis time. This keeps G17/G19 as one canonical
dataset with two evaluation views, per Section 11's "same input
representation for both tasks" requirement.

Factor C (Distance) is ADAPTED (disclosed in D071, not literal
hop-count - this flat usage graph has no deeper verified multi-hop
chain): Near = program uses exactly 1 copybook (unambiguous), Far =
program uses >=3 copybooks (real distribution, not a chosen threshold
that happens to also match "elbow" of program-copybook-count spread).
Factor D (Distractor Density): Clean = distractor candidates limited
to copybooks used by at least one other program sharing a domain
overlap with this program's OWN copybooks; Rich = full candidate pool
(all 16 real copybooks minus the true one(s) for this program).
Factor E (Evidence Completeness): Full = program's complete
working-storage field list shown; Partial = half of the field names
masked (never the answer itself - the copybook name is never a field
name in this schema, so no leakage risk).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL")))
sys.path.insert(0, str(Path(__file__).parent))

FACT_GRAPH = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/FACT_GRAPH")
DOE_ROOT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/DOE_DOM22_GRAPH")
SCHEMA_OUT = DOE_ROOT / "00_PREREG" / "DOE5G_relation_schema.json"
GRAPH_OUT = DOE_ROOT / "01_DATASET" / "DOE5G_verified_graph.json"
DATASET_OUT = DOE_ROOT / "01_DATASET" / "DOE5G_g17_g19_dataset.jsonl"


def load_graph():
    n09 = json.load(open(FACT_GRAPH / "N09_symbol_copybook_resolution.json", encoding="utf-8"))
    programs = {}
    all_copybooks = sorted(n09["copybook_usage_count"].keys())
    for p in n09["per_program"]:
        programs[p["program"]] = {
            "copybooks_used": sorted(p.get("copybooks_used") or []),
            "field_names": sorted(f["fq_name"] for f in p.get("working_storage_fields", [])),
        }
    return programs, all_copybooks


def render_g17(program, candidate_copybook, field_names, completeness):
    """Canonical serializer - stable alphabetical field order, no
    label leakage (the true/false answer is never stated in the text
    itself, only the candidate relation to be judged)."""
    fields = field_names
    if completeness == "PARTIAL":
        fields = fields[: max(1, len(fields) // 2)]
    lines = [
        "<GRAPH_TASK id=G17>",
        f"<NODE_A type=SOURCE_PROGRAM name={program}>",
        "fields=" + ",".join(fields),
        "</NODE_A>",
        f"<NODE_B type=COPYBOOK name={candidate_copybook}>",
        "</NODE_B>",
        "<CANDIDATE_RELATION>",
        f"{program} USES {candidate_copybook}",
        "</CANDIDATE_RELATION>",
        "<DECIDE>",
    ]
    return "\n".join(lines)


def distractor_pool(program, programs, all_copybooks, density):
    used = set(programs[program]["copybooks_used"])
    others = set(all_copybooks) - used
    if density == "CLEAN":
        # copybooks used by programs that share >=1 copybook with this one
        domain_progs = [p for p, d in programs.items() if p != program and used & set(d["copybooks_used"])]
        domain_cbs = set()
        for p in domain_progs:
            domain_cbs |= set(programs[p]["copybooks_used"])
        pool = sorted((domain_cbs & others)) or sorted(others)[:3]
    else:
        pool = sorted(others)
    return pool


def main():
    programs, all_copybooks = load_graph()

    schema = {
        "node": "DOE-5G-G0", "task": "RELATION_SCHEMA_FREEZE",
        "node_types": ["SOURCE_PROGRAM", "COPYBOOK"],
        "relation_types": ["USES"],
        "ground_truth_source": "N09_symbol_copybook_resolution.json (per_program.copybooks_used) - deterministically resolved, already-verified per N09's own acceptance gate",
        "n_programs": len(programs), "n_copybooks": len(all_copybooks),
        "programs_with_zero_copybooks": [p for p, d in programs.items() if not d["copybooks_used"]],
        "copybook_count_distribution": {p: len(d["copybooks_used"]) for p, d in programs.items()},
        "blocked_tasks": {"G18": "no business-rule/design documents exist in this trial (D071)",
                           "G20": "JAVA/ output directory empty, CMIR-to-Java pipeline never run (D071)"},
    }
    SCHEMA_OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(schema, open(SCHEMA_OUT, "w", encoding="utf-8"), indent=2)
    print("wrote:", SCHEMA_OUT)

    graph = {"programs": programs, "copybooks": all_copybooks,
             "edges": [{"program": p, "copybook": c} for p, d in programs.items() for c in d["copybooks_used"]]}
    GRAPH_OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(graph, open(GRAPH_OUT, "w", encoding="utf-8"), indent=2)
    print("wrote:", GRAPH_OUT, f"({len(graph['edges'])} verified edges)")

    records = []
    for program, data in programs.items():
        used = data["copybooks_used"]
        if not used:
            continue  # no true edge to mask/query for this program
        n_used = len(used)
        distance = "NEAR" if n_used == 1 else ("FAR" if n_used >= 3 else "MID_NOT_USED_IN_DESIGN")
        if distance == "MID_NOT_USED_IN_DESIGN":
            continue  # programs with exactly 2 copybooks fall outside the pre-registered Near(=1)/Far(>=3) design
        for query_idx, true_cb in enumerate(used):
            query_group_id = f"{program}::mask={true_cb}"
            for density in ("CLEAN", "RICH"):
                pool = distractor_pool(program, programs, all_copybooks, density)
                candidates = sorted(set(pool) | {true_cb})
                for completeness in ("FULL", "PARTIAL"):
                    for cand in candidates:
                        text = render_g17(program, cand, data["field_names"], completeness)
                        records.append({
                            "task": "G17", "query_group_id": query_group_id,
                            "program": program, "candidate_copybook": cand,
                            "label_true_edge": (cand == true_cb),
                            "distance": distance, "distractor_density": density,
                            "completeness": completeness,
                            "n_candidates_in_query": len(candidates),
                            "rendered_input": text,
                        })

    DATASET_OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(DATASET_OUT, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    n_groups = len(set(r["query_group_id"] for r in records))
    n_true = sum(1 for r in records if r["label_true_edge"])
    print(f"records written: {len(records)} ({n_groups} query groups, {n_true} true-edge positives)")
    print("wrote:", DATASET_OUT)


if __name__ == "__main__":
    main()
