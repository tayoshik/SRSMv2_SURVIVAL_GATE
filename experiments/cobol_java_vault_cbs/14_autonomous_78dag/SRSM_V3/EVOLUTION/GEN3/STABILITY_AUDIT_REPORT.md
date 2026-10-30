# GEN3 EXPLORATORY_STABILITY_AUDIT — H28 READOUT vs SF2

**Status: EXPLORATORY.**
- It does not change the frozen MT-SUBJ Run 2b verdict (`82b584d`).
- It cannot promote to SF3 / SF4 on its own.
- The definitions are from `STABILITY_AUDIT_PLAN.md`, fixed before the audit ran.
- The analysis is `stability_audit.py`, committed before it was run.
- The output is `STABILITY_AUDIT_RESULTS.json`.

**Runs.**
- Paired seeds 1–6. Seed 1 is the frozen run 2b; seeds 2–6 are new, with the same IDs for both arms.
- All 10 new trainings finished with rc = 0 (`RESULTS/run_stab.log`, 17:43Z–22:10Z, 2026-10-30).
- Budget and data are identical to run 2b: 3,000 steps, batch 16, lr 3e-4, fixed data RNG. The seed changes only initialisation and data order.
- Code: `mt_subj.py` sha256 `c5e17555…`.

## Per seed (TEST)

| Seed | READOUT far acc | READOUT far AUC | SF2 far acc | SF2 far AUC |
|---|---|---|---|---|
| 1 | 0.4176 | 0.6087 | 0.3556 | 0.5197 |
| 2 | 0.3976 | 0.6006 | 0.3826 | 0.5306 |
| 3 | 0.4146 | 0.6034 | 0.3387 | 0.5065 |
| 4 | 0.4096 | 0.6206 | 0.3407 | 0.5025 |
| 5 | 0.4176 | 0.6108 | 0.3487 | 0.5101 |
| 6 | 0.4056 | 0.6091 | 0.3317 | 0.5076 |

The confusion matrices, predicted-class fractions, near / overall accuracy and the per-seed item-bootstrap AUC intervals are in the JSON.

## Frozen criteria

| # | Criterion | Observed | Met |
|---|---|---|---|
| 1 | R_σ = SD_READOUT / SD_SF2 (far acc) ≤ 0.67 | 0.0079 / 0.0182 = **0.432**. Paired seed-bootstrap 95% interval [0.228, 0.798]. | yes |
| 2 | mean far AUC difference ≥ −0.02 | 0.6089 − 0.5128 = **+0.096** | yes |
| 3 | collapse rate ≤ SF2's (collapse = best val ≤ 0.399; realised val majority 0.349 + 0.05) | 0 / 6 vs 0 / 6 | yes |
| 4 | SD_READOUT < SD_SF2 in ≥ 5 / 6 leave-one-seed-out sets | 6 / 6 (ratios 0.39–0.57) | yes |

**→ STABILITY_MECHANISM_CANDIDATE (exploratory).**

## Caveats (recorded so the result is not over-read)

1. **Precision of R_σ.** The bootstrap upper bound of R_σ (0.80) is above 0.67. Six seeds do not pin it down.
2. **Strongest confound.** READOUT has a working question-aware far route. SF2's far AUC is near 0.5 (0.50–0.53), which means it does not retrieve far evidence. SF2's larger spread may therefore be the variability of a model without a far route, which falls back on varying spurious cues; it may not be a distinct instability of SF2's mechanism. The lower variance may be a by-product of "learned the far route" rather than a stability mechanism. Separating the two needs a parent that also retrieves far evidence.
3. **Hybrid.** The gain comes from one softmax read at the decision position. It is a transfer of Transformer attention to SF2 and never counts as an SRSM advantage (H28 card).
4. **No T_GLOBAL comparison.** T_GLOBAL was trained with seed 1 only (far acc 0.379, near the majority of 0.371). No claim relative to T_GLOBAL is made from this audit.
5. **Absolute level.** Far AUC 0.61 is far retrieval at a low level, and far accuracy ≈ 0.41 is in a 3-class task. W16, the task-informativeness problem, still applies.

## What this changes

**Evolution tree.** CAND_SF2_010 gets the added tag STABILITY_MECHANISM_CANDIDATE (exploratory). It needs independent confirmation on an informative task. Its status stays PASS_FALSIFIERS_HYBRID_ONLY.

**Consistency across seeds.** READOUT is above SF2 on far accuracy in 6 / 6 paired seeds: mean +0.061, far AUC +0.096. This is consistent with W17: SF2 lacks question-conditioned far access, and adding it at the decision position restores some far retrieval. It is exploratory evidence, not a confirmation of W17 as the cause of the N2 failure.

**Next for this line:**
- **H52 ASSOC+READ:** an SRSM-native question-conditioned read.
- **H53 ladder:** an informative task on which T_GLOBAL learns far retrieval. Without it, no READOUT vs T_GLOBAL comparison is meaningful.
