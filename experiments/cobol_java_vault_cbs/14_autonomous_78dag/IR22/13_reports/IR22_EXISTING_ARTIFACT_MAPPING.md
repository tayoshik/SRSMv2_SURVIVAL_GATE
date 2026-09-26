# IR22 Existing Artifact Mapping (IR22-02)

Maps N19-N28's already-existing artifacts onto the 22-layer taxonomy.
Per the governing instruction ("do not freeze this mapping before
inspecting the actual implementation"), each row below was checked
against the real artifact file, not assumed from the node's title alone.
Full detail and real numbers are in `../01_layer_registry/IR22_LAYER_REGISTRY.yaml`
(the `note` field of each layer) - this report is the index required by
IR22-02's gate ("every current CMIR-related artifact mapped or
explicitly UNCLASSIFIED_WITH_REASON").

| Node | Title | Primary layer(s) | Real evidence checked | Status |
|---|---|---|---|---|
| N19 | CMIR Straight-Conversion Schema | L04-L14 (family-wide concern) | CMIR v0.1 audit found most needed constructs already present; gaps limited to paragraph_def/goto/inter-program CALL/RETURN/REDEFINES qualification | CLOSED |
| N20 | Data/PIC Deterministic Mapper | L07 (composite from L03) | N20_data_pic_mapping.json: 88.3% initial, 76/581 group-header gap found | CLOSED (CONTRADICTED for full coverage, CLM-CMIR-N20-001) |
| N21 | MOVE/Arithmetic Mapper | L09 (composite from L03) | N21_move_arithmetic_mapping.json: 99.03% post-D011 FUNCTION-bug fix | CLOSED (CLM-N21-FUNC-002 VERIFIED) |
| N22 | IF/EVALUATE Mapper | L08 (composite from L03) | N22_if_evaluate_mapping.json: 100.0%, 619/619 | CLOSED (CLM-CMIR-N22-001 VERIFIED) |
| N23 | PERFORM/CALL/Basic IO Mapper | L05/L10 (control) + L14 (IO, OPEN) | N23_perform_call_io_mapping.json: 100% of attempted constructs; 64 FILE_IO_NOT_MODELED OPEN | CLOSED (L14 portion OPEN) |
| N24 | 88/OCCURS/REDEFINES Semantic Mapper | L08 (88-level), L12 (REDEFINES), L13 (OCCURS) | N24_88_occurs_redefines_audit.json: 4/4, structural-only; 0/2 OCCURS | CLOSED (OCCURS CONTRADICTED, CLM-CMIR-N24-001) |
| N24B | Composite/Group Type Design and Mapping | L06 (records), L12/L13 (storage/OCCURS extension) | N24B_composite_mapping.json: 119/119 groups, N24B-STRUCTURAL-PASS | CLOSED (CLM-CMIR-N24B-001 VERIFIED, schema-level scope only) |
| N25 | Structured Semantic Decision Interface | L04 | N25_STRUCTURED_DECISION_SCHEMA.md: input segments + target fields, matches L04's purpose exactly | CLOSED (design) |
| N26 | Semantic Decision Training Corpus | L03->L04 evidence | N26_teacher_corpus.jsonl: 2331 examples, program-level split (D017) | CLOSED |
| N27 | Structured SRSM Heads and Multi-Task Objective | L03->L04 model design | N27_STRUCTURED_HEADS_DESIGN.md | CLOSED (design) |
| N28 | Softmax/SoftmaxFree/Transformer Structured Training | L03->L04 experimental evidence | N28_training_smoke_result.json: training-loss only so far, no held-out eval yet | PARTIAL |
| N29 | Structured Semantic Generalization Evaluation | L03->L04 held-out evidence | n29_structured_eval.py written, not yet run (blocked on N28 training completing) | PENDING |

## What is explicitly NOT mapped (and why)

- **L01 (Business Intent)** and **L02 (Business Rule/Decision Table)**: no
  node in N01-N78 produces these. Recorded as `UNCLASSIFIED_WITH_REASON:
  no corresponding artifact exists in this trial` rather than force-fit
  onto an unrelated node.
- **L15-L18 (Abstract VM Opcode / SSA / Basic Block / Register-Agnostic
  Assembly)**: no node materializes these as separate physical formats;
  CMIR's own node types serve an equivalent role one layer up (L04's
  operation field), and downstream lowering (N31+) has not been built.
- **L19 (LLVM IR)**, **L21 (Native Machine Code)**: `BLOCKED_EXTERNAL_TOOLCHAIN`,
  see `../09_llvm/LLVM_TOOLCHAIN_CHECK.json`.
- **L20 (JVM Bytecode)**: materializable via the indirect javac route
  (see `../10_jvm_bytecode/JVM_BYTECODE_BASELINE.json`), but not yet
  produced FROM this trial's own CMIR/Straight-Java pipeline specifically
  (N37-N42 are all still PENDING).
- **L22 (Runtime & Deployment Composition)**: planned via N37-N41, all
  PENDING - not yet materialized.

## Gate status

`IR22-ARTIFACT-MAPPING-PASS` (informal name for IR22-02's gate): every
CMIR-related artifact that exists today (N19-N29) is mapped above; every
layer with no corresponding artifact is explicitly listed as
UNCLASSIFIED_WITH_REASON rather than silently omitted. **PASS.**
