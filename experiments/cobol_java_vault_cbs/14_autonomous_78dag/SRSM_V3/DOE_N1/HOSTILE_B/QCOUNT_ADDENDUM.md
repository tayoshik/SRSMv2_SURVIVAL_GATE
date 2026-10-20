# Hostile review B — addendum: redaction-count shortcut (found 2026-10-20 while drafting DOE-N2)

**The frozen B verdict is unchanged.** `DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE` (`cd06918`) was computed correctly under the preregistered rule. This addendum qualifies how that verdict can be interpreted.

**Scripts and results:** `HOSTILE/qcount_addendum.py`, `QCOUNT_ADDENDUM.json`, `QCOUNT_ADDENDUM_E0.json`. Zero-compute: frozen score files only.

## Finding

The N1 generator redacts exactly 2 distractor verbs in every scenario. Redaction of the decisive relation (F = 1) adds one `?`, or `??` for E1G1. In E0 F0 items, the non-decisive verb is also redacted in half of the scenarios.

The **total count of `?` in the input** therefore separates complete from redacted items:
- in every E = 1 cell, perfectly (2 vs 3–4);
- in E = 0 cells, partially.

A count-only classifier reaches **AUC 0.901** on N1 far items (0.907 on FRESH1). That is higher than any model (SF2 0.850, T_GLOBAL 0.792).

The far threshold-free endpoint of hostile reviews A and B is therefore reachable by a **global counting shortcut** that needs no retrieval of the subject's evidence. T_LOCAL cannot use it: it cannot see far `?`s.

## Shortcut-neutralised comparison

Only E = 0 far items with exactly 3 `?` are compared: complete items whose non-decisive verb is redacted, vs redacted items. The count is then identical across labels.

| Contrast | AUC (a / b) | ΔAUC [95% CI] |
|---|---|---|
| SF2 − T_GLOBAL, seed 1, original | 0.811 / 0.674 | **+0.137 [+0.101, +0.175]** |
| SF2 − T_GLOBAL, seed 1, FRESH1 | 0.781 / 0.671 | **+0.110 [+0.071, +0.154]** |
| SF2 − T_GLOBAL_PM, seed 1, original | 0.811 / 0.643 | +0.168 [+0.130, +0.207] |
| SF2_S2 − T_GLOBAL_S2, seed 2, original | 0.604 / 0.695 | **−0.092 [−0.145, −0.041]** |
| SF2_S2 − T_GLOBAL_S2, seed 2, FRESH1 | 0.639 / 0.651 | −0.012 [−0.065, +0.040] |
| T_LOCAL − T_GLOBAL, seed 1, original | 0.428 / 0.674 | −0.246 (T_LOCAL at chance) |

## Interpretation

- With the shortcut neutralised, the SF2 advantage is **large for seed 1 and absent or reversed for seed 2**.
- The B criteria passed because the full far region includes the shortcut-solvable items, on which SF2 (both seeds) scores higher.
- **The surviving niche is therefore classified, as an interpretation, DATA_SHORTCUT-CONFOUNDED and SEED-UNSTABLE.**
- The far completeness signal is not established as "SF2 retrieves and judges far evidence better".

## Consequences

- No public claim of a far-evidence niche on the basis of N1 / B.
- **DOE-N2:**
  - the generator must make the number and form of redaction marks identical across F (generator change G5, audit N16);
  - the power planning must use the seed-unstable shortcut-free estimates above.
- The seed-1 vs seed-2 divergence is itself a weakness to record: SF2's learned strategy depends on initialisation (cf. W06).

## Owner classification (2026-10-20)

The scientific interpretation of the DOE-N1 / hostile-B result is **CONFOUNDED / SHORTCUT_CONTAMINATED**. The frozen verdict is kept as history. DOE-N2 is a fresh decisive experiment with a corrected generator, not a replication.
