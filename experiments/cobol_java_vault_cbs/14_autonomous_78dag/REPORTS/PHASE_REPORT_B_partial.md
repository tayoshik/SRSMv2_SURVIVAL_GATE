# Phase B Report (partial: N07-N11 CLOSED, N12 PENDING)

## Summary table

| Node | Title | Result |
|---|---|---|
| N07 | Complete COBOL Source Inventory | CLOSED. 73 file-level SRC-IDs (24 PROGRAM, 1 TOY_EXAMPLE, 18 COPYBOOK, 30 TEST_DRIVER). 0 JCL (verified). |
| N08 | Lexer / Parser Coverage | CLOSED. The legacy synthetic-dataset extractor parses **0/25** real programs - expected, disclosed up front. Produced a precise 9-item construct-gap inventory (COPY, LINKAGE/USING, paragraphs, PIC V9, CALL, STRING, REDEFINES, FILE I/O, plus one distinct minor bug on `hello.cob`). |
| N09 | Symbol and Copybook Resolution | CLOSED. New general-purpose parser: COPY expansion + full nested record hierarchy + PIC metadata. **25/25 programs resolved, 0 failures.** 1005 WORKING-STORAGE fields, 1805 LINKAGE fields (full records passed by reference for CALL params), 26 FILE fields. 16/18 copybooks referenced (2 apparently unused). |
| N10 | Control Flow Graph | CLOSED. Paragraph-level CFG, 157 paragraphs across 25 programs. **3 real bugs found and fixed while building this**, not accepted at face value: (1) a regex-backtracking bug in PERFORM-target extraction, (2) pre-first-paragraph dispatch code being silently dropped, (3) missing COBOL implicit-fall-through semantics. Final state: 0 dangling edges, 0 unreachable paragraphs. |
| N11 | CALL / JCL / File / External Graph | CLOSED. 0 JCL. 14 CALL edges, 6 callers -> 8 unique targets, all resolved (0 unresolved) - **confirms REGDCHK0.cob is a real dependency**, called from ACHRECV0.cob. 6 file dependencies (all in FILEIO0.cob); only 3/6 backing `.dat` files exist on disk (plausibly created at runtime, not shipped as fixtures - recorded as observation, not a bug). |

## The recurring pattern this phase: verify, don't trust the first pass

Every node this phase that produced a graph (N10 especially) went through
at least one round of "the first result looked wrong/suspicious ->
inspected real source text directly -> found the actual cause -> fixed
it -> re-verified" before being marked CLOSED. This mirrors the same
discipline used throughout every prior Step (B0's causality bugs, B3's
COBOL-tokenizer bugs, B3.1's parser-diagnostics/pascal_case fixes) -
carried into this much larger program rather than relaxed for it.

## Metrics after N07-N11

```
Nodes CLOSED:  11 / 78
Nodes PENDING: 67 / 78
OPEN items recorded: 9 (all from N08, feeding Phase D's mapper design)
Silent omissions: 0
Claude repairs: 0 (no model output produced yet in this program)
Real bugs found and fixed in this program's OWN new tooling: 4
  (N10: 3; N08/N09: the hello.cob mandatory-WORKING-STORAGE bug, noted
  but deliberately not patched since Phase D supersedes that extractor)
```

## Next runnable node

**N12 — Data-Flow Graph** (deps N09, N10, both CLOSED). This requires
actual statement-level parsing (MOVE/COMPUTE/IF/ADD/SUBTRACT/etc. targets
and operands) across all 25 real programs to extract definition/use/
assignment/arithmetic/condition dependencies - a bigger lift than N07-N11
(none of which needed to parse individual PROCEDURE DIVISION statements,
only paragraph/CALL/file *structure*). Continuing without stopping, per
instructions, in the next work session.

## Concurrent external job

Step B3.2 (SRSM-softmax seed1, scheduled sampling) still running
untouched, ~50 minutes elapsed, at step 300/894 (~33.5% of budget) -
progressing about 2x slower per step than Step B3.1's plain teacher-
forcing baseline, consistent with the extra forward pass scheduled
sampling adds once corrupt_prob > 0 (expected, not a malfunction).
