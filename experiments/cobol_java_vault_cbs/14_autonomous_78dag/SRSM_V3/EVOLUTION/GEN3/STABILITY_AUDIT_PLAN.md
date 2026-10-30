# GEN3 — Exploratory stability audit plan (owner, after `87466d7`)

**Order (binding):**
1. The 8 MT-SUBJ trainings finish unchanged: no change to budget, metric, falsifier or seed set, and no rescue.
2. The preregistered falsifiers of `GEN3_HYPOTHESES.md` give PASS / FAIL per candidate. That verdict is **committed and frozen**.
3. Only then, and only for candidates that PASSED, the **EXPLORATORY_STABILITY_AUDIT** runs. It is a separate experiment and never changes the original PASS / FAIL.

**Audit design:**
- **Freeze.** The candidate's code is frozen (hash).
- **Seeds.** 5 additional paired seed IDs (2, 3, 4, 5, 6), the same IDs for the candidate and for its parent SF2. The budget, data and metric are identical to MT-SUBJ.
- **Compared:**
  - mean far / near accuracy;
  - between-seed SD;
  - worst-seed performance;
  - convergence-failure rate (best val ≤ majority + 0.05).
- **Outcome.** If the candidate shows a clearly lower seed variance than SF2, record **STABILITY_MECHANISM_CANDIDATE** in the Weakness / Evolution ledgers. "Clearly" will be defined numerically and committed before the audit runs.
- **Memory.** The RSS guard applies (DOE-L O-L2 rule).

## Frozen definition of "clear seed-stability improvement" (owner, after `c1b2f17`; fixed before any audit run)

**Seeds.**
- 6 per arm: the original MT-SUBJ seed 1 (frozen PASS / FAIL run) + 5 additional paired seeds 2–6, identical IDs for the candidate and SF2.
- The leave-one-seed-out criterion below refers to these 6.

**Metric mapping (stated, not silent).**
- MT-SUBJ's preregistered performance metric is 3-class **accuracy**, not AUC.
- "mean_AUC" in the owner's criterion 2 is therefore applied to **TEST far accuracy** (primary), with TEST overall accuracy reported alongside.
- If the owner wants a true AUC (one-vs-rest macro AUC from the logits), it is computed from the same frozen checkpoints and reported. The choice must be confirmed before the audit runs.

**Primary stability metric.** R_σ = SD_candidate / SD_SF2. SD is the sample SD over the 6 seeds of TEST far accuracy. If SD_SF2 = 0, R_σ is undefined and criterion 1 is not met.

**STABILITY_MECHANISM_CANDIDATE** requires all four:
1. R_σ ≤ 0.67.
2. mean_candidate − mean_SF2 ≥ −0.02.
3. collapse_rate_candidate ≤ collapse_rate_SF2.
   - **Collapse** = best validation accuracy ≤ 0.383, the 3-class majority + 0.05. The realised validation majority share is used if it differs from 1/3, and it is reported.
4. In at least 5 of the 6 leave-one-seed-out sets, SD_candidate < SD_SF2.

**Reported:**
- candidate and SF2 mean;
- sample SD;
- R_σ, with a bootstrap 95% interval (paired resampling of seed indices, 2,000 resamples, seed 20263501);
- individual seed values;
- worst-seed performance;
- collapse count and rate;
- all six leave-one-seed-out SD ratios.

**Status.** EXPLORATORY_STABILITY_AUDIT. **No promotion to SF3 / SF4 from this result alone.** A positive result makes the candidate a target for an independent confirmation.

## Condition-2 performance metric (owner, frozen before any Run 2 result was seen; supersedes the accuracy mapping above for condition 2)

**Primary metric:** FAR-EVIDENCE AUC on the TEST far-evidence subset.

**Three-class extension** (stated, not silent):
- MT-SUBJ is a **3-class** task (label = verb s / c / k), so the owner's binary rule (score = logit_positive − logit_negative) is extended monotonically.
- Each class c gets the score s_c = logit_c − logsumexp_{j≠c} logit_j, which is the binary rule when there are 2 classes. It is monotone in softmax p_c, so no probability conversion is needed.
- Far AUC = the **macro average of the 3 one-vs-rest AUCs** (ties ½).

**Condition 2:** mean_far_AUC_candidate − mean_far_AUC_SF2 ≥ −0.02 (means over the 6 seeds).

**Bootstrap unit.** Each MT-SUBJ item is one independently generated latent scenario (no twins, no re-rendering), so items are resampled.

**AUC_UNDEFINED.** If any class has no positives or no negatives in the far subset, the run is recorded as AUC_UNDEFINED and the cause investigated. There is **no** fallback to accuracy.

**Secondary diagnostics** (always reported, never used for condition 2):
- far-evidence, near-evidence and overall accuracy;
- confusion matrix;
- predicted-class fraction;
- collapse rate;
- per-seed far AUC.

**Data source.** The per-item TEST logits are saved by `mt_subj.py` from run 2b on (`MT_SUBJ_<tag>_test_logits.json`, plus the best checkpoint `.pt`).

**Scope.** This fixes only the stability audit's performance-retention condition. It does not change MT-SUBJ Run 2 PASS / FAIL, falsifiers, budget, seeds, candidates, dataset or promotion rules. Run 1 stays INVALID_IMPLEMENTATION_RUN; only its runtime and memory diagnostics may be used.
