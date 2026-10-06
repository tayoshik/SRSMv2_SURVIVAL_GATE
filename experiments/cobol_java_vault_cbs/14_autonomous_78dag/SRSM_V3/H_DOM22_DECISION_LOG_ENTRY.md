# Proposed DECISION_LOG entry (not yet merged)

`14_autonomous_78dag/DECISION_LOG.md` already carries uncommitted modifications from another work stream. To avoid mixing them into H-DOM22 commits, this entry is kept here for the owner to merge.

---

## D092 — 2026-10-06 — H-DOM22 operationalized and frozen; execution BLOCK_RUN (CHAMPIONS_NOT_FROZEN)

**What was done:** D069's 22-axis program was made executable without changing any of its rules:
- `H_DOM22_PREREG.json`: fair-match contract, validation-only champion selection rule, sign convention, Holm + margin + 3-seed win rule, per-axis definitions.
- `H_DOM22_THRESHOLDS.json`: NEW_PREREG_THRESHOLD margins (0.05 absolute; ln 1.2 for cost axes). D069 named the margins but never set values.
- Code: fail-closed readiness checker, model-free data/leakage audit, shared metric engine, observation exporter, evaluation driver, observation schema and unit tests, all hash-frozen.

The preregistration, thresholds, readiness checker and evaluation code were committed separately (A–C) before any result commit (D–F).

**Finding:** DOE-3R (D068) completed 3/6 cells:
- Done: SRSM_FIXED_SOFTMAX k16/k32 and SRSM_FIXED_SOFTMAXFREE k16.
- Not done: SRSM_FIXED_SOFTMAXFREE_k32 (checkpoint only), and both TRANSFORMER_CONTROL cells (never started).

S\* and T\* therefore cannot be frozen. No substitute checkpoint was used.

**Second finding:** the working-tree FACT_GRAPH N26/N28 corpus (2709 rows, X22 stream) no longer matches the DOE-3R freeze (2688 rows). The committed blobs still match exactly, and H-DOM22 reads only those. The DOE-3R runner, however, reads the working tree, so the missing cells must not be resumed until the frozen corpus is restored.

**Data audit (model-free):**
- Zero program, anchor, duplicate and evaluated-pair leakage.
- 10 label-conflict groups, none in test.
- Six axes would stay blocked even with champions: T06, T09, T10 data absent; T12 design; T18, T20 oracle absent (D071).
- T05 has only 8 pairs.

**Decision:** readiness = BLOCK_RUN; all 22 axes BLOCKED; H-DOM22 = NOT_EVALUATED (nS=nT=nE=nI=0, nB=22). H-DOM22 stays ACTIVE in the hypothesis ledger. No claim about either architecture.

**Next:** restore the frozen corpus for the DOE-3R runner (new entry), complete the 3 missing DOE-3R cells, write H_DOM22_CHAMPIONS.json from the validation-only rule, then re-run the checker.
