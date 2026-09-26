# Phase B Report (partial: N07-N08 CLOSED, N09-N12 PENDING)

## N07 — Complete COBOL Source Inventory: CLOSED

73 file-level SRC-IDs assigned under `01_cobol_original/cobol-banking-system-main`:
24 `PROGRAM` (real production COBOL), 1 `TOY_EXAMPLE` (`hello.cob`, Step
A's original test case), 18 `COPYBOOK`, 30 `TEST_DRIVER`. 0 JCL files
(verified by exhaustive glob, not assumed - this is a GnuCOBOL/Makefile
shop). 9 non-COBOL files (README, `.sh`, `.dat`, `.gitignore`) explicitly
listed as out-of-scope, not silently dropped.

## N08 — Lexer/Parser Coverage: CLOSED — the most important finding this phase

The only existing COBOL parser in this repository
(`generate_reference_cmir.py`) was built exclusively for the 100-pair
**synthetic** dataset used in Steps B2/B3/B3.1/B3.2. Run against the 24
**real** VAULT-CBS production programs, it parses **0/25 (0%)**,
including `hello.cob` (which parsed fine in Step A but fails here for a
distinct, minor, separately-recorded reason - see OPEN-N08-009).

This is the expected, disclosed-in-advance result, not a surprise or a
bug in this measurement - the existing parser was never designed to
handle real production COBOL. What N08 actually produced of value is a
**precise, per-construct gap inventory**, so later phases know exactly
what a real front-end needs:

| Construct | Real programs affected | Blocks |
|---|---:|---|
| `COPY` statement expansion | 23/25 | N09 |
| `LINKAGE SECTION` / `PROCEDURE DIVISION USING` | 24/25 | N23 |
| `SECTION`/paragraph structure + named-paragraph `PERFORM` | 20/25 | N10, N23 |
| `PIC S9(n)V9(m)` fractional decimal | 14/25 | N20 |
| `CALL` (inter-program) | 6/25 | N11, N23 |
| `STRING` (concatenation) | 5/25 | N21 |
| `REDEFINES` | 3/25 | N24 |
| `FILE SECTION`/`SELECT`/`OPEN`/`READ`/`WRITE`/`CLOSE` | >=1/25 (likely more once COPY is expanded) | N23, N41 |

Plus one distinct, minor, **not real-world-complexity** bug: the existing
extractor unconditionally requires a `WORKING-STORAGE SECTION`, which
`hello.cob` legitimately lacks (it has no data declarations at all).
Deliberately **not patched** - Phase D's N19-N24 mapper suite will
supersede this extractor entirely, so fixing this one narrow case would
not move the needle on any of the 24 real programs, all of which fail for
the eight substantive reasons above instead.

**Implication for the rest of this program:** essentially every later
Phase B/D/G node (N09 copybook resolution, N10 CFG, N11 call graph, N20-24
CMIR mappers, N40-42 Java emitter) must be built to handle real,
paragraph-structured, copybook-including, file-I/O-capable COBOL from
scratch - it cannot simply extend the synthetic-dataset extractor. This
is disclosed now, honestly, rather than discovered as a surprise deep
into Phase D.

## Next runnable nodes

`N09` (Symbol and Copybook Resolution), `N10` (Control Flow Graph), `N11`
(CALL/JCL/File/External Graph) are all runnable now (deps satisfied).
Continuing without stopping, per instructions.

## Concurrent external job

Step B3.2 (SRSM-softmax seed1, scheduled sampling) still running in the
background, untouched, ~37 minutes elapsed, progressing normally (0.25x
checkpoint: train_acc=67.22%, comparable to B3.1's 65.61% at the same
fraction).
