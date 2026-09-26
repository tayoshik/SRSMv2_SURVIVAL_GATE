# Phase C Report — Semantic Fact Graph (N13-N18, all CLOSED)

## Summary table

| Node | Result |
|---|---|
| N13 Semantic Fact Schema | CLOSED. Unified 7-category fact envelope, 5399 facts converted from N09-N12 with **100% coverage verified against independently-recomputed counts**. |
| N14 Local Fact Extraction | CLOSED. PIC-type enrichment via N09 symbol-table join. First pass 96.3%, investigated and fixed a tokenizer gap upstream in N12 (retroactive fix, disclosed in DECISION_LOG D004), reached **100.0% resolution**. |
| N15 Cross-File Fact Resolution | CLOSED. 16 copybooks cross-referenced; all 14 real CALL sites bound to callee LINKAGE parameters. Found and fixed a real bug (COBOL sentences without per-statement periods were swallowing unrelated later statements) - final: 0 mismatches. |
| N16 Ambiguity Detector | CLOSED. 5399 facts classified: 97.7% DETERMINISTIC, 2.2% AMBIGUOUS, 0.1% UNSUPPORTED - every classification traced to a specific, already-verified capability boundary from N09-N15. |
| N17 Semantic Consistency Validator | CLOSED. 46 uninitialized-read + 73 dead-definition candidates, explicitly disclosed as heuristic review items. Confirmed one systematic false-positive class directly against source (group-level MOVE not propagating to subfields). |
| N18 Semantic Fact Graph Baseline | CLOSED. **Critical gate: PASS** (all 5 checks). Frozen, hashed baseline (`a9c8803a...`) is now the read-only ground truth for Phase D onward. |

## What Phase C actually delivered

A single, internally-consistent, hash-verified semantic fact graph over
all 25 real programs - 5399 facts spanning data declarations, control
flow (including fall-through), CALL bindings, and data/condition
dependencies - with an honest ambiguity/gap map (117 AMBIGUOUS, 6
UNSUPPORTED facts, each with a specific, traceable reason) instead of a
false claim of complete understanding.

## The discipline held for 6 more nodes

Every node in this phase that produced a non-trivial result was checked
against real evidence before being trusted: N14's 96.3% first-pass
triggered an investigation that fixed N12 (already-closed) rather than
being written off as "good enough"; N15's first-pass 11/14 CALL
mismatches turned out to be this node's own bug, not a real code issue,
found by reading the actual source line-by-line; N17's candidate list
was spot-checked and one systematic false-positive mechanism was
confirmed and documented rather than left as an unexamined number.

## Metrics after Phase C

```
Nodes CLOSED:  18 / 78  (Phase A: 6/6, Phase B: 6/6, Phase C: 6/6)
Nodes PENDING: 60 / 78
Real bugs found+fixed in this program's own tooling: 7
  (N10: 3, N12: 1 [original] + 1 [retroactive, via N14], N15: 1)
OPEN items from N08: 9 (still feeding Phase D mapper design)
AMBIGUOUS facts: 117 | UNSUPPORTED facts: 6 (both with traceable reasons)
Silent omissions: 0
Claude repairs of model output: 0 (no CMIR/Java generated yet)
SRSM involvement: 0 (by design - first use is N25, still 7 nodes away)
```

## Next runnable node

**N19 — CMIR Straight-Conversion Schema** (Phase D: Deterministic CMIR
straight conversion), depends on N18 (CLOSED). This is where the
existing CMIR v0.1 grammar (from Steps B3/B3.1/B3.2) gets extended/reused
for straight, source-order-preserving conversion of the real programs -
the first point where this 78-node program's own COBOL front-end
connects to CMIR infrastructure from the earlier Step-B* research line.

## Concurrent external job

Step B3.2 (SRSM-softmax seed1, scheduled sampling) in validation
free-generation phase (1/10 as of this report). Train-sample free-gen
finished at 0/10 parse success - worse than B3.1's 1/10 on the same
sample - not yet conclusive pending val/test completion.
