# SRSM-NICHE Stage A (Track A) — Frozen result and hostile review

**Run:** clean rerun after NICHE-D1 and NICHE-D2 (lr 1e-4), 9/9 pairs complete. **Analysis:** the frozen `niche_analyze.py` was run once (`NICHE_STAGEA_RESULT.json`). The frozen labels are reported unchanged below; the hostile review **overrides their interpretation, not the labels**.

| Task | Q1 (S\* vs T_local) | Q2 (S\* vs T_global) | Pattern |
|---|---|---|---|
| N02 | NEUTRAL | REVERSE (pooled −0.070) | D |
| N03 | NO_DIFFERENCE_DETECTED | PROMISING (pooled +0.190 [0.156, 0.226]) | OTHER |
| N06 | NEUTRAL | REVERSE (pooled −0.190) | D |

## Hostile review (§33/§47): every apparent signal is explained by a confound → no Stage-B candidate

1. **N03 Q2 "PROMISING" = DECOY_INVERSION_SHORTCUT.**
   - **Design flaw:** the decoy `STATUZ=<opposite>;` is always adjacent to the decision and always carries the opposite of the true value. The label is therefore exactly "NOT the decoy value", which can be read inside the last ~30 positions.
   - **Evidence:** T_local, which is physically blind beyond ~60 positions (N00), scores **1.00 at distance 1000**. S\* scores 1.00 in its *unreachable* stratum (n = 369). Both solve the task without the far evidence.
   - **T_global's lower accuracy (0.69–0.94)** is consistent with it also attending to the far evidence plus the near decoy, i.e. it is not using the shortcut cleanly.
   - **Conclusion:** the S\* > T_global difference is a shortcut-exploitation difference, **not** long-range reasoning.
2. **N02 = DISTRACTOR_MAJORITY_SHORTCUT plus an unlearned RANDOM family.**
   - HARD distractors always carry the opposite value, so "opposite of the majority of FLAG-like values" solves HARD at d ≥ 4.
   - RANDOM at d ≥ 4 is at chance for **all** arms (0.47–0.55). The decisive line was not learned once any distractor is present.
3. **N06 = S\* not learned.**
   - S\* is at chance at every position, including p = 1.0 (distance 20, inside its own horizon), where T_local scores 1.00.
   - S\*'s low across-position variance (0.0015) is the variance of a chance-level model, **not** position robustness.
   - T_global solves only p = 0 (0.94).
4. **Process:** these shortcuts would have been caught by the local-window lexical-shortcut audit later added to ARH (`arh_audit.py`). The NICHE generator had no such audit. That is a design-process failure, recorded here.

## Stage A Track A conclusion

**No valid PROMISING signal.**
- N03 is **CONFOUNDED** (decoy inversion).
- N02 is **CONFOUNDED / partly UNLEARNED**.
- N06 has **S\* UNLEARNED**.
- Nothing advances to Stage B.

The NICHE tasks would need to be redesigned with a shortcut audit before any further reading. Under the owner's direction, ARH (which has that audit) and SRSM-SF2 are the next steps.

## Auxiliary cost (median latency per example, ms)

| Task | S\* | T_local | T_global |
|---|---|---|---|
| N02 | 32.6 | 6.4 | 6.4 |
| N03 | 160.0 | 16.8 | 16.5 |
| N06 | 1030.8 | 68.5 | 67.7 |

**On cost:** in this implementation T_global costs the same as T_local, because both compute dense T×T scores and differ only in the mask.
