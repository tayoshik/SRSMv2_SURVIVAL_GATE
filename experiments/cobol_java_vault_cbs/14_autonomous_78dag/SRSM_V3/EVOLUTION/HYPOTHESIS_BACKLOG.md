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
| H16 | SF2 collapse from near-closed initial far paths | gen-1b | NOT SUPPORTED at 256 steps (v0 init also collapses; window too short to see escape) |
| H17 | Confidence-driven far gate (child of CAND-002) | gen-1b | RANKED (after collapse) |
| H18 | Class-balanced loss control | gen-1b | NOT SUPPORTED at 256 steps (still collapsed) |
| H19 | Shifted-L1 normalisation ill-conditioned → start-up collapse (S* and SF2) | gen-1b, ARH v2 | REJECTED (G2-D1: SF2 score gradient 4.0× T_global, not smaller; softmax variant also collapses) |
| H20 | Local-first far-mass warm start | gen-1b | RANKED (training schedule) |
| H21 | Route polarity to a decision slot (child of CAND-004) | gen-1b | RANKED (after collapse) |
| H22 | CAND-SF2-005: SF2 + sparsemax / entmax normalisation (softmax-free) | H19 | ARCHIVED (motivation H19 rejected; init score gradient 150× T_global = instability risk) |
| H23 | SF2 score instability: 4× larger score-path gradient than T_global (sparsemax 150×) keeps it in the collapsed state; a bounded score scale / gradient-normalised salience would let it escape | G2-D1 | REJECTED as stated (RL-010a, existing gen-1b curves: SF2 leaves the loss plateau at epoch 2 like T_global, and its validation then falls *below* majority, i.e. not a stuck / constant-output basin). A reformulation (instability → poor generalisation) is held until RL-010a reads |
| H24 | Data scale: SF2's EV failure is a small-data generalisation gap; at 8192 examples SF2 generalises above majority | RL-010a (gen-1b curves, RL-009b) | SUPPORTED (RL-010a: SF2 best val 0.749 at 8192 vs majority 0.507; `G2_D2/RL010A_RESULT.json`) |
| H25 | Far access not activated at the tested scales: SF2 learns the same near / local cues as T_LOCAL | RL-010a | REJECTED on aggregate (RL-010a: SF2 − T_LOCAL best val +0.109 > 2 SE); per-cell answer still from the frozen DOE-N1 analysis |
| H26 | The EV dev validation set (n = 82, SE 0.055) exaggerated the SF2 vs T_global learnability gap | RL-010a | NEW (methodological: use n ≥ 800 validation sets for later learnability claims) |
| N2-M | Transplant M1 salience, M2 signed, M3 dual polarity, M4 gated state into T_global | Decision B of the DOE program | SELECTED (arms being built) |
