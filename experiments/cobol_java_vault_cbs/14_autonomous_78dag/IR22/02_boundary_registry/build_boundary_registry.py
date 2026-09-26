#!/usr/bin/env python3
"""IR22-01 - Boundary Registry Bootstrap.

Builds IR22_BOUNDARY_REGISTRY.jsonl: the 21 canonical adjacent
boundaries T01-T21 (T_k : L_k -> L_(k+1)) plus composite boundaries for
transitions this trial's ALREADY-EXISTING work actually measures (many
real transformations here skip layers - e.g. N20 goes straight from the
Semantic Fact Graph L03 to PIC/attribute facts L07 in one deterministic
step, never materializing L04/L05/L06 as separate artifacts for that
purpose - per Section 6, this MUST be represented as an explicit
composite boundary, never hidden as if it were T06 or T07 alone).

Written as a script (not hand-authored JSONL) so re-running it after
future evidence updates is reproducible, matching this project's
existing FACT_GRAPH-building convention (n20_*.py, n26_*.py, etc.).
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).parent
OUT_JSONL = OUT_DIR / "IR22_BOUNDARY_REGISTRY.jsonl"
OUT_MD = OUT_DIR / "IR22_BOUNDARY_REGISTRY.md"

LAYER_NAMES = {
    1: "Business Intent", 2: "Business Rule & Decision Table", 3: "Semantic Fact Graph",
    4: "Canonical Semantic Decision", 5: "COBOL Paragraph & Scope", 6: "High-Level Data Record",
    7: "Extended Data Attribute & Qualification", 8: "Compound Condition & Boolean",
    9: "High-Precision Arithmetic & Rounding", 10: "Control Flow Graph", 11: "Data Dependency & Flow",
    12: "Abstract Storage & Memory Layout", 13: "OCCURS & Subscripting", 14: "Abstract IO & File Record",
    15: "Abstract VM Opcode", 16: "SSA-Oriented", 17: "Low-Level Basic Block",
    18: "Register-Agnostic Assembly", 19: "LLVM IR", 20: "JVM Bytecode IR",
    21: "Native Machine Code", 22: "Runtime & Deployment Composition",
}

PENDING = {
    "transform_type": "PENDING", "domain_description": "not yet isolated/measured in this trial",
    "input_count": 0, "success_count": 0, "open_count": 0, "failure_count": 0,
    "well_formedness_preservation": None, "typing_preservation": None, "control_preservation": None,
    "data_dependency_preservation": None, "business_observation_preservation": None,
    "observational_divergence": None, "reconstruction_error": None, "silent_omission_count": 0,
    "dominant_failure_mode": None, "claim_ids": [], "artifact_paths": [], "artifact_hashes": [],
    "task_status": "PENDING", "evidence_status": "OPEN",
}


def adjacent(k, **overrides):
    entry = {
        "boundary_id": f"T{k:02d}", "source_layer": f"L{k:02d}", "target_layer": f"L{k+1:02d}",
        "transform_name": f"{LAYER_NAMES[k]} -> {LAYER_NAMES[k+1]}",
    }
    entry.update(PENDING)
    entry.update(overrides)
    return entry


def composite(src, tgt, **overrides):
    entry = {
        "boundary_id": f"T{src:02d}_{tgt:02d}", "source_layer": f"L{src:02d}", "target_layer": f"L{tgt:02d}",
        "transform_name": f"{LAYER_NAMES[src]} -> {LAYER_NAMES[tgt]} (composite, skips intermediate layers)",
    }
    entry.update(PENDING)
    entry.update(overrides)
    return entry


def main():
    entries = []

    # T01-T21: the 21 canonical adjacent boundaries. Most are PENDING
    # (this trial has not isolated single-adjacent-layer transformations
    # for L01-L02, L15-L18, L21) - real evidence is attached below only
    # where a boundary genuinely corresponds to existing, already-run work.
    for k in range(1, 22):
        entries.append(adjacent(k))

    # T03 (L03->L04): the CORE existing SRSM research boundary - N25-N29.
    entries[2].update({
        "transform_type": "AI_ASSISTED", "domain_description": "Semantic Fact Graph -> Canonical Semantic Decision (N25-N29, StructuredSRSM)",
        "input_count": 1632, "success_count": None, "open_count": 80, "failure_count": None,
        "task_status": "PARTIAL", "evidence_status": "OBSERVED",
        "claim_ids": ["CLM-N28-TRAIN-001", "CLM-N25-STRUCT-001", "CLM-RDOE-H1"],
        "artifact_paths": ["14_autonomous_78dag/FACT_GRAPH/N26_teacher_corpus.jsonl",
                            "14_autonomous_78dag/FACT_GRAPH/N28_rendered_corpus.jsonl"],
        "dominant_failure_mode": "not yet computed - N29 evaluation pending (see D017)",
    })

    # T19 (L19->L20): irrelevant/not applicable directly, but T18->T19
    # (L18->L19, i.e. index 18) is the LLVM ingress boundary - mark BLOCKED.
    entries[17].update({  # T18: L18 -> L19
        "transform_type": "EXTERNAL_COMPILER", "domain_description": "lowering into LLVM IR",
        "task_status": "BLOCKED_EXTERNAL", "evidence_status": "OPEN",
        "dominant_failure_mode": "BLOCKED_EXTERNAL_TOOLCHAIN - no clang/llc/opt/llvm-as/llvmlite in this environment",
        "artifact_paths": ["14_autonomous_78dag/IR22/09_llvm/LLVM_TOOLCHAIN_CHECK.json"],
        "claim_ids": ["CLM-RDOE-HIR1"],
    })
    # T19: L19 -> L20 (LLVM IR -> JVM bytecode) - not a real route anyone uses; keep PENDING/N-A.
    entries[18].update({
        "domain_description": "not a planned route (LLVM IR is not converted to JVM bytecode in this research program)",
        "task_status": "NOT_APPLICABLE", "evidence_status": "OPEN",
    })
    # T20: L20 -> L21 (JVM bytecode -> native machine code) - not planned (JIT/JVM handles this at runtime, out of scope).
    entries[19].update({
        "domain_description": "JVM bytecode's own runtime JIT compilation - out of scope for this research program's own tooling",
        "task_status": "NOT_APPLICABLE", "evidence_status": "OPEN",
    })
    # T21: L21 -> L22 (native machine code -> runtime/deployment composition)
    entries[20].update({
        "domain_description": "native executable -> runtime-wrapped deployment", "task_status": "BLOCKED_EXTERNAL",
        "dominant_failure_mode": "depends on L21 (native machine code), itself BLOCKED_EXTERNAL_TOOLCHAIN",
    })

    # Composite boundaries: REAL, ALREADY-MEASURED transitions that skip
    # intermediate layers, per Section 6's explicit requirement to
    # represent skips honestly rather than mis-filing them as T06/T07/etc.
    entries.append(composite(3, 7,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> PIC/type attributes (N20 Data/PIC Deterministic Mapper)",
        input_count=581, success_count=571, open_count=10, failure_count=0,
        task_status="CLOSED", evidence_status="VERIFIED",
        claim_ids=["CLM-CMIR-N20-001"], artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N20_data_pic_mapping.json"],
        dominant_failure_mode="76/581 fields (13.1%) are PIC-less group headers, CONTRADICTED for full data-declaration coverage - see CLM-CMIR-N20-001",
    ))
    entries.append(composite(3, 6,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> High-Level Data Record (N24B composite/group type mapping)",
        input_count=119, success_count=119, open_count=0, failure_count=0,
        task_status="CLOSED", evidence_status="VERIFIED",
        claim_ids=["CLM-CMIR-N24B-001"], artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N24B_composite_mapping.json"],
    ))
    entries.append(composite(3, 9,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> MOVE/Arithmetic/FUNCTION operations (N21, post-D011 fix)",
        input_count=1626, success_count=1610, open_count=16, failure_count=0,
        task_status="CLOSED", evidence_status="VERIFIED",
        claim_ids=["CLM-N21-FUNC-002"], artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N21_move_arithmetic_mapping.json"],
        dominant_failure_mode="16 residual OPEN (GROUP_LEVEL_COMPOSITE_NOT_MODELED=14, STATEMENT_PARSE_FAILED=2)",
    ))
    entries.append(composite(3, 8,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> IF/EVALUATE compound conditions (N22)",
        input_count=619, success_count=619, open_count=0, failure_count=0,
        task_status="CLOSED", evidence_status="VERIFIED",
        claim_ids=["CLM-CMIR-N22-001"], artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N22_if_evaluate_mapping.json"],
    ))
    entries.append(composite(3, 10,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> PERFORM/control-flow (N23, including perform_until D009)",
        input_count=None, success_count=None, open_count=64, failure_count=0,
        task_status="CLOSED", evidence_status="VERIFIED",
        artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N23_perform_call_io_mapping.json"],
        dominant_failure_mode="64 OPEN entries are FILE_IO_NOT_MODELED (L14 concern, not a control-flow failure)",
    ))
    entries.append(composite(3, 12,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> storage/REDEFINES (N24, N24B)",
        input_count=4, success_count=4, open_count=0, failure_count=0,
        task_status="PARTIAL", evidence_status="VERIFIED",
        dominant_failure_mode="structural representability only (4/4); runtime-alias semantics OPEN_REDEFINES_RUNTIME_SEMANTICS",
        artifact_paths=["14_autonomous_78dag/FACT_GRAPH/N24_88_occurs_redefines_audit.json"],
    ))
    entries.append(composite(3, 13,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> OCCURS/subscripting (N24, N24B)",
        input_count=2, success_count=0, open_count=2, failure_count=0,
        task_status="OPEN", evidence_status="CONTRADICTED",
        claim_ids=["CLM-CMIR-N24-001"],
        dominant_failure_mode="0/2 real statement-level OCCURS-array usages succeeded - do not claim OCCURS support as verified (D010's explicit instruction)",
    ))
    entries.append(composite(3, 14,
        transform_type="DETERMINISTIC", domain_description="Semantic Fact Graph -> file IO constructs (N23)",
        input_count=64, success_count=0, open_count=64, failure_count=0,
        task_status="OPEN", evidence_status="OPEN",
        dominant_failure_mode="FILE_IO_NOT_MODELED for all 64 - construct recognized/attempted, semantics not modeled",
    ))
    entries.append(composite(4, 20,
        transform_type="COMPOSITE", domain_description="Canonical Semantic Decision -> JVM bytecode, via CMIR assembly (N31-36) + Java emitter (N37-42) + javac - NOT YET BUILT",
        task_status="PENDING", evidence_status="OPEN",
        dominant_failure_mode="blocked on N29-N42, none of which exist yet",
        claim_ids=["CLM-RDOE-H1"],
    ))
    entries.append(composite(4, 19,
        transform_type="COMPOSITE", domain_description="Canonical Semantic Decision -> LLVM IR, via CMIR + deterministic LLVM lowering - NOT YET BUILT, BLOCKED_EXTERNAL_TOOLCHAIN",
        task_status="BLOCKED_EXTERNAL", evidence_status="OPEN",
        claim_ids=["CLM-RDOE-HIR1", "CLM-RDOE-HIR4"],
    ))
    entries.append(composite(14, 19,
        transform_type="COMPOSITE", domain_description="Abstract IO/File Record -> LLVM IR (file IO lowering) - NOT YET BUILT, BLOCKED_EXTERNAL_TOOLCHAIN",
        task_status="BLOCKED_EXTERNAL", evidence_status="OPEN",
    ))

    with open(OUT_JSONL, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")

    n_adjacent = sum(1 for e in entries if not ("_" in e["boundary_id"]))
    n_dup = len(entries) - len({e["boundary_id"] for e in entries})
    gate = {
        "gate": "IR22-REGISTRY-PASS",
        "adjacent_boundaries_registered": n_adjacent, "adjacent_required": 21,
        "duplicate_ids": n_dup,
        "pass": n_adjacent == 21 and n_dup == 0,
    }
    print(json.dumps(gate, indent=2))

    lines = ["# IR22 Boundary Registry (human-readable index)", "",
              "Machine-readable source of truth: `IR22_BOUNDARY_REGISTRY.jsonl`.", "",
              f"Gate `IR22-REGISTRY-PASS`: {gate}", "",
              "| Boundary | Source | Target | Type | Status | Evidence |", "|---|---|---|---|---|---|"]
    for e in entries:
        lines.append(f"| {e['boundary_id']} | {e['source_layer']} | {e['target_layer']} | "
                      f"{e['transform_type']} | {e['task_status']} | {e['evidence_status']} |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote:", OUT_JSONL, "and", OUT_MD)


if __name__ == "__main__":
    main()
