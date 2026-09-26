# IR22 Sub-DAG Ledger

Overlay ledger for IR22-01 through IR22-22 (Section 33). Does NOT touch
or renumber the existing `NODE_LEDGER.jsonl`/`RUN_STATE.json` (N01-N78 +
N24B) - a completely separate tracking file for this overlay only, per
Section 2's explicit "do not renumber the existing DAG" instruction.

| Task | Title | Status | Evidence |
|---|---|---|---|
| IR22-01 | Registry Bootstrap | **CLOSED** | 22/22 layers, 21/21 boundaries, 0 duplicates (`IR22-REGISTRY-PASS` PASS) |
| IR22-02 | Existing Artifact Mapping | **CLOSED** | `13_reports/IR22_EXISTING_ARTIFACT_MAPPING.md`, N19-N29 mapped, gaps UNCLASSIFIED_WITH_REASON |
| IR22-03 | Observation Registry | **CLOSED** | `03_observations/OBSERVATION_DIMENSIONS.yaml`, O1-O12 defined |
| IR22-04 | Source->Layer Trace Schema | PENDING | not started - needs a real evaluation run to populate, schema only would be premature |
| IR22-05 | Boundary Metric Engine | PARTIAL | `02_boundary_registry/build_boundary_registry.py` computes registry-level gate only; a general success/open/failure/divergence/reconstruction engine across arbitrary future runs is not built |
| IR22-06 | Leakage Analyzer | PENDING | blocked on IR22-05 + real boundary-level data beyond the composite estimates already in the registry |
| IR22-07 | CMIR Family Registry | **CLOSED** | `07_cmir_family/CMIR_FAMILY_REGISTRY.yaml`, 5 families defined, no existing CMIR file renamed/modified |
| IR22-08 | Deterministic Sufficiency Audit | PENDING | candidates c=4,6,8,11,14 not yet audited (CLM-IR22-004 OPEN) |
| IR22-09 | AI Boundary DOE | PENDING | depends on N29-N42 existing for A1-A3 configurations to be measurable |
| IR22-10 | LLVM Toolchain Feasibility | **CLOSED** | `09_llvm/LLVM_TOOLCHAIN_CHECK.json` - BLOCKED_EXTERNAL_TOOLCHAIN, disclosed precisely (libllvm20 runtime present, no compiler binaries) |
| IR22-11 | CMIR->LLVM Prototype | BLOCKED_EXTERNAL | cannot start - IR22-10 found no usable toolchain |
| IR22-12 | JVM Bytecode Baseline | **CLOSED** | `10_jvm_bytecode/JVM_BYTECODE_BASELINE.json` - real existing .class inspected via javap |
| IR22-13 | Direct JVM Bytecode Feasibility | PENDING | not justified yet per Section 26 - indirect route (N37-N42) not yet stable/built |
| IR22-14 | Reconstruction Framework | PENDING | not started |
| IR22-15 | DOE-01 (Long vs Structured) | PENDING | blocked on N29-N36 (see RESEARCH_DOE_PLAN.md, D016/D017) |
| IR22-16 | DOE-02 (Backbone comparison) | PENDING | blocked on IR22-15's task formulation being stabilized first (user's own recommended sequence) |
| IR22-17 | DOE-03 (Free text vs constrained) | PENDING | needs a free-text decision baseline model, not built |
| IR22-18 | DOE-04 (CMIR/LLVM/JVM route comparison) | PENDING | LLVM route BLOCKED_EXTERNAL; CMIR->Java route needs N31-N42 |
| IR22-19 | DOE-05 (Full system comparison) | PENDING | longest-lead, needs LLM-candidate integration (does not exist) plus all of the above |
| IR22-20 | Boundary Evidence Consolidation | PENDING | needs real per-boundary data at scale first |
| IR22-21 | Multi-Backend Behavioral Oracle | PENDING | needs at least 2 working backends; only 1 (Java, indirect) is even partially feasible today |
| IR22-22 | Final IR22 Audit | PENDING | end-of-program gate, far downstream |

## Summary

**6 of 22 CLOSED** (IR22-01, IR22-02, IR22-03, IR22-07, IR22-10, IR22-12),
**1 PARTIAL** (IR22-05), **1 BLOCKED_EXTERNAL** (IR22-11), **14 PENDING**.
This reflects
the bootstrap/governance layer being complete; all execution-heavy tasks
(DOE-01 through DOE-05, the AI-boundary DOE, reconstruction, leakage
analysis at scale) genuinely depend on infrastructure (N29-N42) that
does not exist yet, consistent with Section 16's instruction not to
abandon or race ahead of the existing N25-N30 program.
