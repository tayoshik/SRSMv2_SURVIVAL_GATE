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
