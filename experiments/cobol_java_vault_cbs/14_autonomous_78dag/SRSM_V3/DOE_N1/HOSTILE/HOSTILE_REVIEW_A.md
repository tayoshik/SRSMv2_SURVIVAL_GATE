# DOE-N1 Hostile Review A (N1-10, zero-compute)

**Status preserved:** DOE-N1 = `CANDIDATE_NICHE_PENDING_HOSTILE_REVIEW`. Nothing below is promoted to SRSM_WIN, SF2_WIN or CONFIRMED_NICHE.

**Inputs:**
- frozen results `127fdee` (analysis run once, not rerun) and ledger `1825e75`;
- script `HOSTILE/hostile_a.py` → `HOSTILE/HOSTILE_A_RESULTS.json` (no model run, no new training).

**Rule for this document.** Diagnostics introduced here are hostile-review checks, not new metrics:
- the threshold-free evidence-detection AUC;
- the abstention decomposition;
- the distractor-count correlation.

They can **remove or narrow** a claim. They cannot create one.

## 0. Cross-cutting findings

### 0.1 Response-threshold (abstention) confound — the dominant alternative explanation

| | SF2 | T_LOCAL | T_GLOBAL | truth |
|---|---|---|---|---|
| share of INSUFFICIENT_EVIDENCE predictions | 0.444 | 0.543 | 0.543 | 0.400 |
| accuracy, R1 items (evidence complete) | 0.692 | 0.512 | 0.585 | |
| accuracy, R2 items (correct = OPEN) | 0.858 | 0.782 | 0.896 | |
| balanced (R1 + R2) / 2 | 0.775 | 0.647 | 0.741 | |

- **Committed accuracy** (R1 items on which the arm answers YES or NO) is essentially identical across arms in every informative R1 cell:
  - N1-01: 1.00 / 1.00 / 1.00
  - ANC-DISTRACT: 0.95 / 0.94 / 0.93
  - N1-07: 1.00 / — / 0.99
  - ANC-FAR: 1.00 / — / 1.00
  - N1-11, ANC-EASY, ANC-CONTRA: 1.00 for all
- The R1-cell differences in the primary metric are therefore differences in **how often an arm abstains on complete evidence**, not in answer polarity.
- **Frozen factor effects agree.** The main effect of F (completeness) on Δ(SF2 − T_GLOBAL) is **−0.129** [−0.155, −0.103]:
  - Δ is +0.092 on average at F = 0 and −0.038 at F = 1;
  - every T_GLOBAL-favoured cell (N1-08, N1-10, N1-16) is an R2 cell.
- This is the signature of a shifted abstention tendency, which trades R1 accuracy against R2 accuracy.

### 0.2 Threshold-free evidence detection

Score = 1 − P(OPEN) under the frozen 3-way decision rule. Measure = AUC for separating complete (F = 0) from redacted (F = 1) items. Paired bootstrap, stratified by cell, 2000 resamples.

| Region (cells) | F balanced against other main effects? | SF2 | T_LOCAL | T_GLOBAL | ΔAUC SF2 − T_GLOBAL [95% CI] |
|---|---|---|---|---|---|
| near, all B = 0 (8 cells) | yes (half-fraction) | 0.946 | 0.938 | 0.944 | +0.002 [−0.007, +0.011] |
| far, all B = 1 (8 cells) | yes (half-fraction) | 0.850 | 0.477 | 0.792 | **+0.058 [+0.041, +0.076]** |
| far × no contradiction B1C0 (05, 06, 13, 14) | yes (A, D, E, G balanced) | 0.905 | 0.463 | 0.722 | **+0.183 [+0.154, +0.211]** |
| far × density B1A0 (05, 06, 07, 08) | **no: F is confounded with E** in these 4 cells | 0.929 | 0.472 | 0.895 | +0.034 [+0.014, +0.055] (not interpretable) |

- **Near:** the three arms detect evidence equally well. Every near-cell primary difference is an abstention-threshold difference.
- **Far:** SF2 separates complete from redacted far evidence better than T_GLOBAL, independent of any threshold. T_LOCAL is at chance there, as it cannot reach the evidence.

### 0.3 Audit items

| Item | Finding |
|---|---|
| Receptive-field confound | T_LOCAL ≈ SF2 in both near candidate cells (§1, §2). T_LOCAL is at chance in every far cell, so far cells are not locality artifacts |
| Label imbalance | Test labels are 1440 YES / 1440 NO / 1920 OPEN, balanced per cell × family (audit 04). Arm-level abstention bias is §0.1 |
| S\* collapse | S\* predicts INSUFFICIENT_EVIDENCE on 4800 / 4800 items (best epoch 0). Its R2 "PROMISING" cells (N1-06, N1-10, N1-14, N1-16) are artifacts of constant output. **S\* is excluded from positive interpretation.** The raw results are unchanged |
| Family concentration | Each candidate cell has Δ > 0 in both FAM3 and FAM4. ANC-FAR and N1-07 are lopsided (FAM3 +0.117 / FAM4 +0.025; FAM3 +0.017 / FAM4 +0.092) |
| Template / length / position leakage | Audit READY: all inputs 1443 positions; position-gap lookup 0.51 (majority 0.50); last-60 lexical cue on far items 0.50; independent solver 100%. Check 08: subject-redaction presence predicts 0.79, a documented legitimate partial cue that is part of the task (locating a redacted subject line) |
| Anchor-cell cherry-picking | The primary niche is an anchor (ANC-DISTRACT, D only). In the D = 1 near R1 fraction cells (N1-03, N1-09) both SF2 and T_GLOBAL are < 0.60 (UNINFORMATIVE), so the anchor's advantage does not replicate as a credible D main effect (D effect on Δ +0.017 [−0.009, +0.044], not credible) |
| Factor aliasing (Res IV) | The frozen effects flag the **E×G chain** as credible: +0.077 [0.051, 0.103], same sign in both families. It is aliased **EG = −BC = −AD**. The B1C0 quadrant contrast therefore cannot be separated from E×G (path dependence × dynamic state) or A×D (density × distractors) in this design. The B main effect on Δ is not credible: +0.009 [−0.017, +0.035] |
| Training convergence | All arms CONVERGED_BY_RULE. SF2: 7 epochs, best 3, val 0.749. T_GLOBAL: 9 epochs, best 5, val 0.724. T_LOCAL: 10 epochs, best 6, val 0.639. S\*: 4 epochs, best 0 (degenerate) |
| Capacity | SF2 has 4,440,398 parameters; T_GLOBAL and T_LOCAL have 3,914,030 (SF2 +13%). This is not addressable without B1 (T_global_PM) |
| Single seed | N1 is exploratory with one seed by design. Not addressable without B2 |

## 1. ANC-DISTRACT (frozen primary niche)

| | |
|---|---|
| **Observed effect** | SF2 0.833, T_LOCAL 0.846, T_GLOBAL 0.496 (Δ +0.338 [0.267, 0.404]; both families ≈ +0.34) |
| **Strongest alternative** | T_GLOBAL abstains in the presence of distractor-type events, nearly all of which lie outside T_LOCAL's reach. Any restricted-access model avoids this. SF2 behaves like T_LOCAL |
| **Tests** | (a) Committed accuracy 0.95 / 0.94 / 0.93: T_GLOBAL is not misled into the wrong polarity. It **abstains** on 47% of items, against 12% (SF2) and 10% (T_LOCAL). (b) The D contrast ANC-EASY → ANC-DISTRACT raises T_GLOBAL abstention 0.08 → 0.47, SF2 0.02 → 0.12, T_LOCAL 0.08 → 0.10. (c) Item agreement: SF2–T_LOCAL 0.83, SF2–T_GLOBAL 0.58. (d) Distractor-count dose-response within the cell: T_GLOBAL abstention is **uncorrelated** with the number of subject-as-actor or near-miss-target distractors, far or within reach (\|r\| ≤ 0.12, reach 64 or 128). In this cell about 28 of about 29 structural distractors are outside T_LOCAL's reach in every item, so far and near distractors cannot be separated by correlation. "Far distractors cause it" is plausible by construction but **not causally tested** |
| **Survives?** | The alternative explanation **survives**. No SF2-specific component remains |
| **Classification** | **T_GLOBAL_DISTRACTOR_FAILURE (abstention type)**, scoped as **LOCAL_FILTERING_ADVANTAGE**: restricted or sparse access protects against distractor-type context under this generator. Not evidence that SF2 or SRSM reasons better than full attention |
| **Remaining claim** | "T_GLOBAL becomes over-cautious when distractor-type events are present; SF2 and T_LOCAL do not." The far-distractor causality would need a distractor-removal probe, recorded as a future diagnostic. Not added to N1 |

## 2. N1-01 (frozen secondary niche)

| | |
|---|---|
| **Observed effect** | SF2 0.971, T_LOCAL 0.967, T_GLOBAL 0.863 (Δ +0.108 [0.071, 0.150]) |
| **Strongest alternative** | Abstention threshold: T_GLOBAL is more conservative everywhere |
| **Tests** | Committed accuracy 1.00 for all three. Abstention 0.03 / 0.03 / 0.14. SF2–T_LOCAL item agreement **0.996**. Twins (polarity flip), both answers correct: 0.963 / 0.963 / 0.858. Near-region threshold-free detection AUC is equal (ΔAUC +0.002 [−0.007, +0.011]) |
| **Survives?** | The alternative **survives**. SF2 is item-for-item T_LOCAL here |
| **Classification** | **CONFOUNDED** (response threshold). No SRSM-specific inference advantage |
| **Remaining claim** | None for SF2 |

## 3. N1-07 (far, contradiction, dynamic state; R1)

| | |
|---|---|
| **Observed effect** | SF2 0.763, T_LOCAL 0.000, T_GLOBAL 0.708 (Δ +0.054 [0.000, 0.108]; FAM3 +0.017, FAM4 +0.092) |
| **Strongest alternative** | Same abstention tendency (SF2 abstains 0.24, T_GLOBAL 0.28; committed 1.00 vs 0.99) |
| **Tests** | Within a single R1 cell a threshold-free test is impossible (no negatives). Its quadrant B1C1 is T_GLOBAL-leaning: −0.048 [−0.078, −0.017] |
| **Survives?** | Direction only. The CI touches 0, one family is near 0, and the cell difference is fully accounted for by abstention |
| **Classification** | **UNRESOLVED (weak; consistent with response bias)** |
| **Remaining claim** | None on its own. It counts only as part of the far-region evidence (§0.2) |

## 4. ANC-FAR (far evidence only; R1)

| | |
|---|---|
| **Observed effect** | SF2 0.788, T_LOCAL 0.000, T_GLOBAL 0.717 (Δ +0.071 [0.017, 0.125]; FAM3 +0.117, FAM4 +0.025) |
| **Strongest alternative** | Abstention tendency (0.21 vs 0.28; committed 1.00 vs 1.00) |
| **Tests** | As for N1-07. Here, abstaining on complete far evidence *is* a failure to retrieve it, but the same tendency gives T_GLOBAL its R2 wins |
| **Survives?** | Direction survives. It cannot be separated from the abstention tendency at cell level. It is supported indirectly by the far-region threshold-free AUC (+0.058) |
| **Classification** | **UNRESOLVED (weak far-retrieval signal)** |
| **Remaining claim** | Part of the far-region evidence only |

## 5. far × density region (B1A0; frozen Δ +0.071 [0.045, 0.097], SF2-favoured)

| | |
|---|---|
| **Observed effect** | Region mean Δ +0.071 over N1-05 (+0.250), N1-06 (+0.100), N1-07 (+0.054), N1-08 (−0.121) |
| **Strongest alternative** | The mean is carried by **N1-05, which is UNINFORMATIVE** (SF2 0.53, T_GLOBAL 0.28, both < 0.60; there SF2 abstains 0.20 vs 0.55, committed accuracy 0.66 vs 0.63). Without it, the mean of the informative cells is +0.011 |
| **Tests** | Region AUC +0.034, but F is confounded with E in these four cells, so it is not interpretable |
| **Survives?** | **No** |
| **Classification** | **CONFOUNDED** (uninformative-cell carry + abstention) |
| **Remaining claim** | None |

## 6. far × no-contradiction region (B1C0; frozen Δ +0.111 [0.085, 0.139], SF2-favoured)

| | |
|---|---|
| **Observed effect** | Region mean Δ +0.111. The informative cells are both R2 cells: N1-06 +0.100 [0.062, 0.142] and N1-14 +0.104 [0.050, 0.158], both families positive. N1-05 and N1-13 are UNINFORMATIVE |
| **Strongest alternative (1): abstention** | **Rejected.** In N1-06 and N1-14 the correct answer is OPEN, and SF2 wins by abstaining *more* (1.00 vs 0.90; 0.91 vs 0.80). That is the opposite of its global tendency to abstain less. The region's threshold-free AUC is +0.183 [0.154, 0.211] with F balanced against A, D, E, G |
| **Strongest alternative (2): locality** | **Rejected.** T_LOCAL AUC 0.463, i.e. chance. The evidence (complete or redacted) is ≥ 1000 positions away |
| **Strongest alternative (3): aliasing** | **Not rejectable in N1.** The quadrant contrast is aliased with E×G and A×D (credible ExG chain +0.077). "Far × no contradiction" is one of three readings |
| **Strongest alternative (4): capacity (+13%)** | Open → B1 (T_global_PM) |
| **Strongest alternative (5): single seed / generated sample** | Open → fresh-data evaluation, then B2 |
| **Survives?** | **Yes: survives A**, with an aliasing caveat |
| **Classification** | **REASONING_NICHE_CANDIDATE (far-evidence, narrow)**: survives hostile review A; capacity, seed and fresh-data checks pending; attribution to B×C is not separable from E×G / A×D |
| **Remaining claim** | "When the decisive evidence or its redaction is ≥ 1000 positions back, SF2 recognises whether that evidence is complete better than full attention does (threshold-free ΔAUC +0.06 over all far cells, +0.18 in the B1C0 quadrant), and in two R2 cells this yields higher accuracy." This is the narrow selective-retrieval hypothesis, not general reasoning superiority |

## 7. Verdict of review A

- Near candidates (ANC-DISTRACT, N1-01): eliminated as SF2-specific claims.
  - ANC-DISTRACT is a LOCAL_FILTERING_ADVANTAGE / T_GLOBAL abstention failure.
  - N1-01 is CONFOUNDED.
- far × density (B1A0): CONFOUNDED.
- N1-07 and ANC-FAR: UNRESOLVED, weak.
- **far × no contradiction (B1C0), with the far-region threshold-free detection advantage: survives A.**

**At least one far-evidence candidate survives → B is authorised in the order B1 (T_global_PM) → fresh-data evaluation → B2 (one paired seed).**

Survival criteria for B, fixed now, before any B result. They follow the owner instruction §12–§13 and are applied to the surviving candidate:
1. On the primary metric, Δ(SF2 − T_global_PM) > 0 in the informative B1C0 cells (N1-06, N1-14).
2. The far-region threshold-free ΔAUC(SF2 − T_global_PM) has a 95% CI lower bound > 0.
3. The same two quantities keep their direction on a fresh-seed corpus, for both the original SF2 and the original T_GLOBAL / T_global_PM checkpoints.
4. Under the additional paired seed (SF2, T_GLOBAL), the direction is the same.

A reversal or collapse under (1)/(2) is reported as `PARAMETER_MATCH_CONFOUNDED`; under (3) or (4) as `NICHE_NOT_SUPPORTED`. All four holding, with T_LOCAL failing, gives `DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE`. Either outcome stops for the owner.

**Recorded for DOE-N2 / future confirmatory design (not added to N1):**
- a cell with *far relevant evidence + far hard distractors*, where T_LOCAL cannot succeed;
- a fold-over or Res-V design separating B×C from E×G and A×D;
- a distractor-removal probe for ANC-DISTRACT.
