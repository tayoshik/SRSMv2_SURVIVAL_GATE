# Research Ledger (Autonomous Research Constitution §21)

**Governing documents, in order:**
1. Autonomous Research Constitution (2026-10-12);
2. SRSM Evolution Lab prompt;
3. Final Niche Advantage DOE Program (DOE-N1 / N2).

**Level-3 changes need the owner:** hypotheses, oracle, metrics or thresholds after observation, test-set meaning, S\* / SF2 semantics, deleting results, or git gc / prune.

**Status values:** OPEN / BLOCKED / PROMISING / CONTRADICTED / CLOSED. Closed results are never removed.

| Node | Question | Hypothesis | Input evidence | Experiment | Result | Interpretation | Status | Next action |
|---|---|---|---|---|---|---|---|---|
| RL-001 | Does S\* have a niche over Transformers? | — | H-DOM22 R2: nS 0 / nT 2 / nI 14 / nB 6 | H-DOM22 | no S\* win | historical; not reinterpreted | CLOSED | — |
| RL-002 | Does SRSM integrate affective state better? | ARH | ARH v1 | ARH Stage A v1 | MIXED: SF2 has far access (E06 100% content-following, = T_global), no Q2 win | access, not reasoning | CLOSED | v2 |
| RL-003 | Same, with convergence control and no E04 shortcut | ARH | v1 confounds | ARH Stage A v2 (`3e2e14c`, `fd4b2c2`) | running; 4 / 24 pairs done | — | OPEN | finish → frozen analysis → hostile review |
| RL-004 | Where does SF2 separate from T_global? | prior regime A B C D E high (cell N1-15) | ARH, NICHE | DOE-N1 (`6fc91ac`) | not started (waits for ARH v2 and an S\* timing) | — | BLOCKED (compute) | uncontended timing → train 4 arms |
| RL-005 | Is any SRSM mechanism transferable to T_global? | M1–M4 transplant | SF2 mechanisms | DOE-N2 mechanism arms | arms being built | — | OPEN | implement + micro-test + preregister the design |
| RL-006 | Can SF2's sparse access be cheap? | H01 streaming | W04 (SF2 dense O(T²)) | CAND-001 equivalence | function-equivalent (2.4e-7) | the cost niche is possible in principle | OPEN | latency crossover on a quiet machine |
| RL-007 | Do gen-1 mechanisms activate and help? | H03, H05, H04 | W07, W08, W09 | EV discovery gen 1 (patience 3, cap 10) | SF2 never left its initial weights (val 0.46); T_global 0.56 | budget too short: **UNRESOLVED** (W15) | CLOSED (uninformative) | gen-1b |
| RL-008 | Same, under an adequate budget | H03, H05, H04 | gen-1 curves | EV discovery gen 1b (min 8 epochs, cap 20, fresh EV_PROMO2) | running | — | OPEN | probes + ablations → promote / reject |
