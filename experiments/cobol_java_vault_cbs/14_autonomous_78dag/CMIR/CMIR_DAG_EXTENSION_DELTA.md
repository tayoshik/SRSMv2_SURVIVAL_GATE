# CMIR DAG Extension Delta (N19)

**CMIR v0.1 (`13_cmir/CMIR_V0_1_SPEC.md`, `13_cmir/cmir_grammar.txt`,
`11_tools/cmir_parser.py`, `11_tools/cmir_to_java.py`) is frozen and
NOT modified by this node or any later node in this program.** Its own
header says so explicitly ("Status: frozen for Bootstrap Step B3. Do
not extend this grammar beyond what dataset_b2 requires... New syntax
needs are recorded as OPEN, not silently added"), and Steps
B3/B3.1/B3.2's already-committed, already-reported results depend on
that exact frozen grammar/parser/emitter never changing underneath them.

This document is the DELTA needed for real-program straight conversion,
kept as a separate, clearly-versioned artifact under this DAG's own
directory. Every addition below is justified by a specific N07-N18
finding, not invented speculatively.

## What v0.1 already covers, verified by reading its actual grammar (not assumed)

- **Fractional decimals**: `var_decl ::= "VAR" NAME "DECIMAL" INT INT
  (SIGNED|UNSIGNED) init?` already has two INT fields (int_digits,
  dec_digits) and `DECIMAL` literals - **PIC S9(n)V9(m) needs no grammar
  extension at all**, only N20's mapper needs to populate both INT
  fields from N09's already-extracted PIC metadata instead of leaving
  the second one at 0. (OPEN-N08-005 is resolved by USING v0.1 as-is,
  not by extending it.)
- **PERFORM of a named paragraph**: `perform_para ::= "PERFORM" NAME`
  already exists.
- **IF/EVALUATE/EVALUATE_TRUE/arithmetic/arrays/88-levels**: already
  fully specified and already exercised by 100/100 infrastructure
  validation in Step B3.
- **A generic escape-hatch node**: `open_node ::= "OPEN" NAME` already
  exists - this is exactly the mechanism used below for constructs
  Phase D chooses not to model yet, with no grammar change required.

## What is genuinely missing (verified: `program ::= decl* stmt* "END_PROGRAM"`
has no way to define a NAMED paragraph's own statement list, even
though `perform_para` can already reference one by name)

| New production | Grammar | Justified by |
|---|---|---|
| `paragraph_def` | `"PARAGRAPH" NAME stmt* "END_PARAGRAPH"` | N10: 157 real paragraphs across 25 programs, including the synthetic `(IMPLICIT-MAIN)` pre-first-paragraph block N10 had to introduce. Paragraph ORDER in the emitted list is significant: absent an explicit PERFORM/GOTO/GOBACK/STOP redirecting control, execution falls through to the NEXT `paragraph_def` in program order (matches N10's verified fall-through semantics exactly - no new "FALLTHROUGH" node needed, it is implicit in sequence). |
| `goto_stmt` | `"GOTO" NAME` | N10/N11: 8 real GOTO occurrences, all single-target, all to a `-EXIT` idiom paragraph. |
| `call_program` | `"CALL_PROGRAM" STRLIT "USING" NAME*` | N11/N15: 14 real inter-program CALL sites, all literal-string targets, all now bound positionally to callee LINKAGE parameters with 0 mismatches. |
| `return_stmt` | `"RETURN"` (distinct from existing `"STOP"`) | Real programs overwhelmingly end with `GOBACK` (return to caller), not `STOP RUN` (terminate the whole process) - these are NOT synonyms once inter-program CALL exists (v0.1's dataset never called between programs, so `STOP` alone was sufficient; it no longer is). Per design principle 5 (no synonyms), this is a new, distinct node, not a reuse of `STOP`. |
| `redefines` suffix on `var_decl` | append `("REDEFINES" NAME)?` | N09: 3 real REDEFINES fields (N16: classified AMBIGUOUS - aliasing semantics deferred, but the DECLARATION itself must still be representable so N20 does not have to silently drop the field). |
| `and_cond` / `or_cond` / `not_cond` | `"AND_COND" cond cond`, `"OR_COND" cond cond`, `"NOT_COND" cond` (recursive - `cond` becomes `condop operand operand \| "TRUE_88" NAME \| "NOT_88" NAME \| and_cond \| or_cond \| not_cond`) | N22 (found here, not N19): v0.1's `cond` grammar has no compound-condition support at all (only a single relop-pair or an 88-level test). Real IF conditions use `AND`/`OR` ~29+ times by a rough count (verified via grep before deciding this was needed, not assumed); one case is parenthesized (`IF (A OR B)`), none found with 3+ chained operators - simple binary recursion is sufficient, not full precedence-climbing. |
| `perform_until` | `"PERFORM_UNTIL" cond stmt* "END_PERFORM"` | N23 (found here, not N19): v0.1 only has `perform_times`/`perform_varying`, no standalone while-loop form; 2 real occurrences use bare `PERFORM UNTIL <cond>` with no `VARYING` clause at all (`DATEUTIL.cob`, `EODPROC0.cob`). |
| `file_open_stmt` | `"FILE_OPEN" ("INPUT"\|"OUTPUT"\|"I-O"\|"EXTEND") NAME` | D038/IQ-001 incremental closure (found via Track D feasibility analysis, not blindly implementing the full file-IO model first): 18 real `OPEN` statements, all in `FILEIO0.cob`, exhaustively grep-verified single-mode/single-file, no `WITH`/`LOCK`/`REWIND`/inline `FILE STATUS` clause - a bounded, low-risk subset of the general COBOL `OPEN` grammar (which also permits multiple files per mode and multiple mode-clauses chained in one statement, neither observed in this corpus). |
| `file_close_stmt` | `"FILE_CLOSE" NAME` | D038/IQ-001, same scope discipline as `file_open_stmt`: 12 real `CLOSE` statements, all single-file, no `WITH LOCK`/`WITH NO REWIND` clause. |

## What is deferred via the EXISTING `open_node` escape hatch (no grammar change)

- File I/O RECORD-level statement semantics (`READ`/`WRITE`/`START`/
  `DELETE`/`REWRITE` as COBOL statements - not to be confused with
  CMIR's own unrelated `open_node ::= "OPEN" NAME` marker, which reuses
  the keyword coincidentally). N16 classified all 6
  FILE_DEPENDENCY facts UNSUPPORTED for exactly this reason; `OPEN`/
  `CLOSE` themselves were moved OUT of this deferred set by D038 (see
  `file_open_stmt`/`file_close_stmt` above) since their semantics are a
  pure state transition with no record buffer/key/FILE STATUS/INVALID
  KEY involved - genuinely simpler than the remaining 5 verbs.
  Represented for now as `OPEN "FILE_IO_NOT_MODELED"` wherever one of
  these REMAINING 5 statements would otherwise need a CMIR node -
  explicit, never silently dropped.
- REDEFINES storage-aliasing *semantics* (the declaration is now
  representable per above, but no mapper reasons about what writing
  through the alias does to the base field yet) - `OPEN
  "REDEFINES_ALIASING_NOT_MODELED"` at any statement that writes through
  a REDEFINES target, until a later node addresses it.
- STRING statement fine-grained semantics (N12/N16 already flagged this
  "coarse") - emit `OPEN "STRING_COARSE_NOT_MODELED"` rather than a
  best-effort CMIR STRING node, until N21 (or a dedicated follow-up)
  builds real STRING support. UNSTRING needs no entry - verified 0
  occurrences in this codebase (N08's feature scan already confirmed
  this; re-verified here, not assumed).
- **Group-level (composite) fields and statements that target them
  directly** - found during N20, not N19 (see DECISION_LOG D006):
  `var_decl`/`array_decl` are scalar-only (DECIMAL or STRING, no nested
  record type exists in v0.1's grammar at all). 76/581 real
  WORKING-STORAGE fields (13.1%) are group headers with no PIC clause,
  and 47 DATA_DEPENDENCY facts (2.8%) have a group name as their direct
  MOVE/COMPUTE target (e.g. `MOVE FUNCTION CURRENT-DATE TO
  WS-CURRENT-DATE-DATA`, confirmed in N17). This is a materially bigger
  gap than anything else on this list - it needs an actual composite/
  record type design (nested named fields + byte-level group-MOVE
  semantics), not just a new leaf production - deliberately NOT
  attempted here. Emit `OPEN "GROUP_LEVEL_COMPOSITE_NOT_MODELED"` for
  any declaration or statement that involves a group-level field.

## Versioning decision (recorded per DECISION_LOG D005)

This delta is informally "CMIR v0.1 + DAG extensions," not a bumped
`CMIR_VERSION` header inside actual `.cmir` text yet - no `.cmir` file
has been emitted by this program (that starts at N31/N32). When N31
first emits real straight-conversion CMIR text, it must decide whether
to bump the `CMIR_VERSION` line to `0.2` (marking these additions in the
text format itself) or keep `0.1` and treat the additions as this
program's own private superset. That choice is deferred to N31, not
made here - N19's job is only to specify what the additions ARE, not
how the eventual text format announces them.
