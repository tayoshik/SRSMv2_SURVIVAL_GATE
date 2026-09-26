# IR22 Layer Registry (human-readable index)

Machine-readable source of truth: `IR22_LAYER_REGISTRY.yaml`. This is a
verification coordinate system, not a requirement that every artifact
physically traverses all 22 formats.

Gate `IR22-REGISTRY-PASS`: 22/22 layers registered, 21/21 adjacent
boundaries registered (see `../02_boundary_registry/`), 0 duplicate IDs.
**Status: 22/22 layers registered below. See boundary registry for the
21/21 boundary count.**

| Layer | Name | Materialized in this trial? | Trial nodes | Status |
|---|---|---|---|---|
| L01 | Business Intent IR | No | - | not attempted |
| L02 | Business Rule & Decision Table IR | No | - | not attempted |
| L03 | Semantic Fact Graph IR | **Yes** | N09-N18 | existing Phase C |
| L04 | Canonical Semantic Decision IR | **Yes** | N25-N29 | existing Phase E, N28 PARTIAL |
| L05 | COBOL Paragraph & Scope IR | Yes (carried in N10/N15) | N10, N15 | existing |
| L06 | High-Level Data Record IR | **Yes** | N24B | CLOSED (N24B-STRUCTURAL-PASS) |
| L07 | Extended Data Attribute & Qualification IR | **Yes** | N09, N20 | existing |
| L08 | Compound Condition & Boolean IR | **Yes** | N22, N24 | existing |
| L09 | High-Precision Arithmetic & Rounding IR | **Yes** | N21 | existing, 99.03% (D011) |
| L10 | Control Flow Graph IR | **Yes** | N10, N23 | existing |
| L11 | Data Dependency & Flow IR | **Yes** | N12, N14 | existing |
| L12 | Abstract Storage & Memory Layout IR | Partial | N24, N24B | REDEFINES structural only; RENAMES OPEN (absent from corpus) |
| L13 | OCCURS & Subscripting IR | Partial | N24, N24B | schema-level only; statement-level 0/2, NOT verified |
| L14 | Abstract IO & File Record IR | Partial | N23 | construct recognized, FILE_IO_NOT_MODELED (64 real OPEN entries) |
| L15 | Abstract VM Opcode IR | No | - | CMIR's own node types serve this role one layer up |
| L16 | SSA-Oriented IR | No | - | treated as a property, not built as separate format |
| L17 | Low-Level Basic Block IR | No | - | not attempted |
| L18 | Register-Agnostic Assembly IR | No | - | not attempted |
| L19 | LLVM IR | No | - | **BLOCKED_EXTERNAL_TOOLCHAIN** (no clang/llc/opt/llvm-as/llvmlite) |
| L20 | JVM Bytecode IR | **Yes (indirect)** | - | CMIR->Java->javac route available; direct emitter experimental, not built |
| L21 | Native Machine Code | No | - | **BLOCKED_EXTERNAL_TOOLCHAIN** |
| L22 | Runtime & Deployment Composition | Planned | N37-N41 | all PENDING |

## Reading this table

"Materialized" means a concrete artifact/format exists in this trial
that corresponds to the layer's purpose - it does NOT mean the layer is
fully correct, complete, or verified. See each layer's `note` in the
YAML for exact scope and caveats (in particular L09/L12/L13/L14, which
have real, disclosed gaps).
