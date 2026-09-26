# IR22 Architecture Report

Overlay research program on top of the existing 79-node DAG, per the
"22-Layer IR Boundary-Centric DOE" instruction (2026-09-27,
DECISION_LOG.md D018). Purpose: a common coordinate system to determine
where semantic information is preserved/lost/ambiguous, where AI is
necessary, and whether CMIR-mediated lowering beats direct lowering into
LLVM IR or JVM bytecode - NOT a requirement that every program
physically traverses 22 materialized formats.

## Core research transition (unchanged from the prior redesign)

```
OLD: COBOL -> long autoregressive CMIR text -> failure (B3.2, NOT_SUPPORTED)
NEW: COBOL -> deterministic semantic facts -> short structured semantic
     decisions -> deterministic IR lowering -> multiple execution
     backends -> differential verification
```

## B3.2 integration into IR22 (Section 31 - mandatory distinction)

B3.2 evaluated three backbones (SRSM-Softmax, SRSM-SoftmaxFree,
Transformer) on the COUPLED task of semantic understanding + multi-layer
serialization + long free-running textual generation, all as ONE
undifferentiated task. It did **not** isolate any individual IR
boundary (T01-T21 or any composite). Therefore:

- B3.2 **is** evidence against the coupled long-serialization route
  (`B3.2 LONG-AUTOREGRESSIVE-CMIR PATH = NOT SUPPORTED`, CLM-B32-FINAL).
- B3.2 **is not** evidence that every individual CMIR layer/boundary is
  defective (recorded formally as CLM-IR22-B32-001, CONTRADICTED - this
  claim is explicitly false and would be an overclaim).

This distinction is why IR22 exists: to let future evidence say
something more specific than "migration failed" - e.g. "structured
decisions succeed at the L03->L04 boundary but downstream deterministic
lowering (T04_20) has not been built yet" (Case B in the interpretation
framework, Section 39 of the governing instruction) rather than treating
the whole pipeline as one opaque failure.

## Status snapshot at IR22 bootstrap (2026-09-27)

- Layer registry: 22/22 layers registered (`IR22-REGISTRY-PASS`: PASS).
- Boundary registry: 21/21 adjacent boundaries + 11 composite boundaries
  registered, 0 duplicate IDs (`IR22-REGISTRY-PASS`: PASS).
- Existing-artifact mapping: N19-N29 mapped, gaps explicitly
  UNCLASSIFIED_WITH_REASON, not silently omitted.
- LLVM toolchain: absent (clang/llc/opt/llvm-as/llvm-dis/lli all not
  found; llvmlite not installed). `libllvm20` runtime library present
  via an unrelated package dependency but does NOT provide a usable
  compiler toolchain. L19/L21 recorded `BLOCKED_EXTERNAL_TOOLCHAIN`.
- JVM bytecode: javac/javap ARE available (OpenJDK 21.0.12.1); L20 is
  materializable today via the indirect route. Inspected a real existing
  `.class` file as baseline evidence (not yet from this trial's own
  Straight-Java emitter, which does not exist yet - N37-N42 PENDING).
- N28 (Structured SRSM training) remains PARTIAL and IS continuing in
  parallel with this IR22 bootstrap, per Section 16's explicit
  instruction not to pause it. A real data-leakage bug was found and
  fixed the same day (D017: N26 had no train/val/test split) - a clean
  training run is in progress as of this report.
- No DOE (RESEARCH-DOE-01..05 or the IR22-17 AI-boundary DOE) has been
  EXECUTED yet - all remain PENDING, blocked on N29-N42 not existing yet
  for the parts that need real CMIR assembly/Java emission.

## What this report does NOT claim

- Does not claim any RESEARCH-DOE hypothesis (H1-H5, H-IR1-H-IR4) is
  verified - all remain HYPOTHESIS.
- Does not claim L04 is the deterministically-sufficient layer -
  CLM-IR22-004 is explicitly OPEN, audit not yet run (IR22-08).
- Does not claim the LLVM or direct-bytecode routes have been
  attempted, tested, or ruled out on technical merit - only that the
  toolchain for one of them (LLVM) is currently absent from this
  specific environment.
