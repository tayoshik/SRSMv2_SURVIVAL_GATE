# Hypothesis Backlog (Constitution §22)

**States:** NEW / RANKED / SELECTED / TESTING / PROMISING / REJECTED / CONFIRMATION_READY / ARCHIVED.

Full text, scores and cards are in `GEN1_HYPOTHESES.md`.

| ID | Hypothesis | Source weakness | State |
|---|---|---|---|
| H01 | Streaming SF2 (same function, O(T(w+k))) — CAND-SF2-001 | W04 | TESTING (equivalence passed; latency crossover pending) |
| H02 | Query-conditioned selection | W05, W13 | RANKED (first reserve) |
| H03 | Uncertainty-triggered retrieval — CAND-SF2-002 | W07 | TESTING |
| H04 | Polarity dual channel — CAND-SF2-004 | W09 | TESTING |
| H05 | State-change-gated admission — CAND-SF2-003 | W08 | TESTING |
| H06 | Event-level salience (pool the line before scoring) | W13 | RANKED |
| H07 | Gumbel exploration on top-k | W06 | RANKED (a training trick: no SF name possible) |
| H08 | Adaptive k | W14 | RANKED |
| H09 | Multi-timescale state | — | RANKED |
| H10 | Hierarchical renewal (local / episode / global) | — | RANKED |
| H11 | Supersession eviction | — | RANKED |
| H12 | Provenance subspace | — | RANKED |
| H13 | Regularity × salience coupling (irregular and salient) | — | RANKED (second reserve) |
| H14 | Counterfactual-importance salience | — | RANKED |
| H15 | Recovery reset gate | — | RANKED |
| H16 | SF2 collapse from near-closed initial far paths | gen-1b | RANKED (control) |
| H17 | Confidence-driven far gate (child of CAND-002) | gen-1b | RANKED (after collapse) |
| H18 | Class-balanced loss control | gen-1b | RANKED (control; training trick) |
| H19 | Shifted-L1 normalisation ill-conditioned → start-up collapse (S* and SF2) | gen-1b, ARH v2 | SELECTED (G2-D1 diagnostic) |
| H20 | Local-first far-mass warm start | gen-1b | RANKED (training schedule) |
| H21 | Route polarity to a decision slot (child of CAND-004) | gen-1b | RANKED (after collapse) |
| H22 | CAND-SF2-005: SF2 + sparsemax / entmax normalisation (softmax-free) | H19 | SELECTED (if H19 is supported) |
| N2-M | Transplant M1 salience, M2 signed, M3 dual polarity, M4 gated state into T_global | Decision B of the DOE program | SELECTED (arms being built) |
