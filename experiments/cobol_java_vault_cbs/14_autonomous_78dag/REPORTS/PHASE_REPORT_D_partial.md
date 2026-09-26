# Phase D Report (partial: N19-N24 CLOSED, N24B/N25 PENDING)

## Summary table

| Node | Result |
|---|---|
| N19 CMIR Straight-Conversion Schema | CLOSED. Read v0.1's real grammar first - found fractional decimals, PERFORM-by-name, and a generic OPEN escape hatch already exist. Specified 5 new productions + 3 OPEN-deferred categories, kept as a separate delta document, never touching frozen v0.1. |
| N20 Data/PIC Mapper | CLOSED. 88.3% of WORKING-STORAGE fields mapped. Found a bigger gap than N19 anticipated: no composite/record type at all (76/581 fields are group headers) - **this triggered your decision to add N24B**. |
| N21 MOVE/Arithmetic Mapper | CLOSED. 88.3% -> 98.91% across 4 real-error-fix rounds (FUNCTION calls, comma args, substring notation, niladic-paren ambiguity, signed literals). |
| N22 IF/EVALUATE Mapper | CLOSED. 68.6% -> 100.0% after fixing a WHEN-grammar-depends-on-EVALUATE-mode bug. Extended CMIR with and_cond/or_cond/not_cond (D008, bounded autonomous extension). |
| N23 PERFORM/CALL/IO Mapper | CLOSED. Reused N10/N15 data (0 re-parsing); added perform_until (D009). 100% success on all constructs actually attempted; 64 pre-declared file-I/O deferrals, not new gaps. |
| N24 88/OCCURS/REDEFINES Mapper | CLOSED. Audit, not new parsing: 88-level verified end-to-end; OCCURS-array usage honestly reported as **not actually working** on the only 2 real cases (already-known N21 gap); REDEFINES categorization explained. |

## The CMIR delta so far

Six new productions added across N19/N22/N23 (paragraph_def, goto_stmt,
call_program, return_stmt, and_cond/or_cond/not_cond, perform_until,
var_decl's REDEFINES suffix), four deferred-via-OPEN categories
(file I/O, REDEFINES aliasing, STRING coarse, group-level composite -
the last one now the subject of a dedicated node, N24B), all recorded
in `14_autonomous_78dag/CMIR/CMIR_DAG_EXTENSION_DELTA.md` and its
machine-readable companion, never touching the frozen `13_cmir/` files
Steps B3-B3.2 depend on.

## Metrics after N19-N24

```
Nodes CLOSED:  24 / 79
Real bugs found+fixed in this program's own tooling: 10
  (N10: 3, N12: 1+1 retroactive, N15: 1, N21: 5 rounds -> counted as 1
  major finding, N22: 1)
CMIR grammar extensions: 6 new productions + 4 deferred categories
User-directed DAG amendment: 1 (N24B, per D007)
Silent omissions: 0
Claude repairs of model output: 0
SRSM involvement: 0 (N25's interface design has not been implemented yet)
```

## Next runnable nodes

**N25** (SRSM Semantic Decision Interface - depends only on N18/N19,
runnable in parallel with Phase D's remainder) and **N24B** (Composite/
Group Type Design and Mapping, added per the user's decision).

## Concurrent external job

Step B3.2 (SRSM-softmax seed1) **fully complete**: parse=0/10 across
train/val/test - actually worse than B3.1's softmax (1/10 train, 1/10
val). Scheduled sampling did not fix B3.1's exposure-bias finding.
Softmax-free (shifted_l1) seed1 training now running.
