# Research DOE Plan (RESEARCH-DOE-01..05)

**Naming note:** the existing 78-node DAG already has nodes named "DOE"
(N51-N54, Phase I: "Base 2-Way Covering Array" / "Adaptive 3-6 Way DOE" /
"Constraint-Aware DOE Filtering") - that is combinatorial **test-case**
design (covering arrays over test factors extracted from N43-N48), a
different thing from this document. The experiments below are named
`RESEARCH-DOE-01` through `RESEARCH-DOE-05` throughout this repo to
avoid collision with N51-N54's test-DOE.

Source: user instruction, two messages, 2026-09-27 (see DECISION_LOG.md
D016). Reproduced here as the durable artifact per this trial's "every
major instruction gets captured, not left only in chat" discipline.

## Common experimental conditions (all 5 scenarios)

Fixed across all RESEARCH-DOE scenarios:
- Dataset split (train/validation/test) - same as B0-B3.2/N19-N28.
- Seed: seed1 screening first; seed2/seed3 only if seed1 is promising.
- Training budget: unified supervised-token or example budget per
  comparison (no budget advantage to any arm).
- Same COBOL corpus.
- Evaluation set fixed in advance (no test-set tuning - `claude_repair=0`
  always, per this trial's standing rule).

Common KPIs:
```
Semantic Tuple Accuracy, Operation Accuracy, Source/Target/Control
Pointer Accuracy, FALSE_ACCEPT_RATE, OPEN Precision/Recall,
CMIR Reconstruction Rate, Java Compile Rate, Java Execute Rate,
Behavioral Equivalence Rate, Silent Omission Count
```
Top KPI: **COBOL <-> Java Behavioral Equivalence** (or, for
RESEARCH-DOE-04/05's IR variants, COBOL <-> {Java/LLVM-native/bytecode}
behavioral equivalence).

## RESEARCH-DOE-01 — Long Generation vs Structured Semantic Decision

**Question:** was B3.2's failure caused by the model, or by the "long
autoregressive CMIR text" task formulation itself?

Factor A (formulation): A0 = long autoregressive CMIR (B3.2's approach,
already run - CLM-B32-FINAL, NOT_SUPPORTED). A1 = structured semantic
decision -> deterministic CMIR builder (N25-N28 + N31 onward). Backbone
held constant at SRSM-Softmax for this comparison.

Pre-registered gate (`STRUCTURED-FORMULATION-SUPPORTED`):
`test CMIR reconstruction >= 5/10 AND long-CMIR baseline == 0/10`. One
or more `behavior_equivalent==true` cases -> `BEHAVIOR-MINIMAL-PASS`.

**Current blocker:** A0's numbers already exist (B3.2 SRSM-Softmax:
parse=0/10 all splits). A1's "CMIR reconstruction/compile/execute/
behavior" numbers do NOT exist yet - N29 (Structured Semantic
Generalization Evaluation), N30 (Confidence-Gated Correction), N31 (CMIR
Node Builder), N32 (CMIR Program Assembler), N33-36 (validators/gate)
are all still PENDING. N29 is the next runnable node per the ledger and
is the concrete next step toward this scenario.

## RESEARCH-DOE-02 — Transformer vs SRSM-Softmax vs SRSM-SoftmaxFree

**Question:** does the structured task reveal a SoftmaxFree advantage on
long-range/cross-context semantic decisions specifically (not overall
accuracy)?

Factor B (backbone): B0=Transformer, B1=SRSM-Softmax, B2=SRSM-SoftmaxFree.
Dataset stratified by construct family: Local / Composition / Long
Dependency / COPYBOOK / CALL / Cross-file / Control Target / Group-
OCCURS-REDEFINES. Expected signature if the hypothesis holds: Local strata
roughly tied across backbones; Long-dependency/Cross-file strata show
SoftmaxFree clearly ahead.

Pre-registered gate (`SOFTMAXFREE-CROSSCONTEXT-SIGNAL`):
`Long/Cross-context macro-F1 >= Softmax + 10pp AND FALSE_ACCEPT_RATE <= Softmax`.

Maps onto CLM-SRSM-SF-001 (currently HYPOTHESIS).

## RESEARCH-DOE-03 — Free Text vs Classifier+Pointer

**Question:** does constraining output to classification + pointer
selection (already N27/N28's design) structurally eliminate hallucinated
identifiers/opcodes, vs letting the model free-generate text?

Factor C: C0 = generated text (would require reintroducing free-text
decoding - NOT currently how N28 is built; would need a separate
free-text-decision baseline model). C1 = classification + pointer
(already how StructuredSRSM/N28 works). Backbone fixed at SoftmaxFree.

Observed metrics: invalid opcode rate, invalid identifier rate, source/
target binding accuracy, exact semantic tuple, false accept rate.

**Current blocker:** C1 exists (N28, PARTIAL). C0 (a free-text decision
baseline) does not exist and would need to be built as a comparison arm
- not yet started.

## RESEARCH-DOE-04 — Intermediate representation comparison (revised)

**Question:** does CMIR (a high-level semantic IR) preserve COBOL meaning
better than lowering directly to LLVM IR or JVM bytecode, and does
direct lowering vs CMIR-mediated lowering matter independent of the
target representation?

Factor D (target IR): D0=CMIR->Straight Java (current path, via javac).
D1=LLVM IR. D2=JVM bytecode.
Factor E (lowering path): E0=direct (skip CMIR). E1=CMIR-mediated.

**Toolchain check (done 2026-09-27, concrete finding, not a judgment
call):** this environment has NO LLVM toolchain - `clang`, `llc`, `opt`,
`llvm-as` are all absent from PATH, and the `llvmlite` Python package is
not installed. `javac`/`javap` ARE available (already used throughout
N-series Java compile/execute checks). Consequences:
- D0/E1 (CMIR->Straight Java->javac->bytecode): fully available today,
  no new tooling - this is already what N40-N42 build.
- D2/E1 (CMIR->deterministic JVM bytecode emitter, skipping javac): would
  need a bytecode-emission library (e.g. ASM via Python/Java) - not yet
  evaluated, not installed.
- D1 (LLVM IR, either E0 or E1): **BLOCKED_EXTERNAL** - no toolchain
  present. Not attempted. Installing one (e.g. `apt install llvm clang`)
  is a real, if fairly reversible, environment change; deferred rather
  than done unprompted, since RESEARCH-DOE-04 is 4th in the user's own
  recommended sequence (01->03->02->04->05) and not yet reached.
- D2/E0 (COBOL->bytecode direct, skipping CMIR): would need the same
  bytecode-emission tooling as D2/E1, minus CMIR - not evaluated.

Hypotheses (H-IR1..H-IR4, all HYPOTHESIS status, none tested yet):
```
H-IR1: CMIR-mediated lowering has higher behavioral equivalence than
       direct lowering to LLVM IR/bytecode.
H-IR2: CMIR-mediated lowering has higher source traceability/
       auditability than direct lowering.
H-IR3: direct lowering may win on raw execution performance, but
       CMIR-mediated wins on semantic preservation and auditability.
H-IR4: SoftmaxFree SRSM's value is in the semantic-decision layer
       (pre-CMIR), not tied to any specific target language - i.e. the
       SAME trained decision model should feed CMIR->Java, CMIR->LLVM,
       and CMIR->bytecode equally well.
```

## RESEARCH-DOE-05 — End-to-end system comparison (revised)

Five system configurations (P0-P4):
```
P0  Direct Java/CMIR baseline (B3.2's long-generation approach)
P1  Structured CMIR -> Straight Java -> javac -> bytecode
P2  Structured CMIR -> LLVM lowering -> native executable  [BLOCKED_EXTERNAL, no LLVM toolchain]
P3  Structured CMIR -> JVM bytecode emitter -> .class      [needs bytecode-emission tooling, not yet evaluated]
P4  GnuCOBOL/static facts + LLM candidates + validator + SoftmaxFree SRSM corrector + CMIR -> {Java, LLVM, bytecode}
```
P4 depends on components that don't exist yet either (an LLM
candidate-generator integration, per the original Phase Q/R "LLM
candidate generator" idea) - this is the most speculative, longest-lead
scenario, deliberately last in sequence.

Metrics: CMIR valid rate, Java/native/bytecode build success, execute
success, behavioral equivalence, wrong-ACCEPT rate, OPEN rate, silent
omission; for P2/P3 additionally runtime performance, binary/class size,
lowering complexity, source-map completeness.

## RESEARCH-DOE-04 factor table (as specified)

| Metric | CMIR->Java | CMIR->LLVM | CMIR->bytecode | Direct LLVM | Direct bytecode |
|---|---|---|---|---|---|
| Source traceability | high (expected) | needs metadata | needs metadata | low (expected) | low (expected) |
| Semantic readability | high | low | very low | - | - |
| Deterministic validation | high | high | high | - | - |
| Executable proximity | medium | high | very high | - | - |
| Java-source generation ease | high | low | poor for reverse | - | - |
| Optimization potential | medium | very high | JVM-dependent | - | - |
| Behavioral verification | possible | possible | possible | possible | possible |
| Auditability | high (expected) | medium | medium-low | - | - |

All cells except the CMIR->Java column are UNMEASURED projections from
the user's plan, not yet-observed data - explicitly not to be treated as
results until actually run.

## Recommended sequence (user's own prioritization)

```
RESEARCH-DOE-01 -> RESEARCH-DOE-03 -> RESEARCH-DOE-02 -> RESEARCH-DOE-04 -> RESEARCH-DOE-05
```
Rationale (user's own): stabilize task formulation and output
constraints BEFORE comparing backbones, so backbone differences aren't
confounded by an unstable task/output format. LLVM/bytecode/full-pipeline
comparisons come last since they carry the largest new-infrastructure
cost and the most speculative components.

## Fractional factorial framing (deferred)

The user notes the 5 binary factors (A: long-vs-structured, B: softmax-
vs-softmaxfree, C: free-text-vs-pointer, D: raw-vs-facts, E: no-candidate-
vs-LLM-candidate) could in principle be run as a single fractional-
factorial design (8-16 runs instead of 2^5=32) to see main effects and
key interactions (AxB, AxC, BxD, BxE). Explicitly deferred: "safer to run
the 5 scenarios sequentially for now, since N28 is still PARTIAL and the
architecture is still evolving" (user's own reasoning).

## Status of underlying claims (see EVIDENCE_REGISTRY.jsonl for the
formal, machine-readable versions)

```
H1 (structured decision itself helps)        -> tested by RESEARCH-DOE-01, still PENDING (blocked on N29-N36)
H2 (SoftmaxFree helps long-range/cross-ctx)   -> tested by RESEARCH-DOE-02, PENDING
H3 (pointer/finite-choice reduces hallucination/collapse) -> tested by RESEARCH-DOE-03, PENDING
H4 (GnuCOBOL/deterministic facts help)        -> tested by RESEARCH-DOE-04(-adjacent)/existing N20-24B work, PARTIALLY already evidenced (deterministic mapping itself reached 98.91-100%)
H5 (LLM+SoftmaxFree+CMIR improves final behavioral equivalence) -> tested by RESEARCH-DOE-05, PENDING, longest lead time
H-IR1..H-IR4 (CMIR-as-canonical-semantic-IR)  -> tested by RESEARCH-DOE-04, PENDING, D1 (LLVM) branch BLOCKED_EXTERNAL
```
