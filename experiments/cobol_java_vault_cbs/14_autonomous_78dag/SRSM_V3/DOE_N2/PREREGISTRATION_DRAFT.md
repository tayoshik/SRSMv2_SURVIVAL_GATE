# DOE-N2 — Confirmatory Far-Evidence Sufficiency Experiment · Preregistration (FINALIZED, pre-training)

**Status:**
- Finalised 2026-10-20 under the owner instruction of that date (items 1–12); N2-A is authorised by the owner.
- **No model has been trained or evaluated on N2 data.**
- The generator, the data (hash-committed, regenerable bit-identically) and the generator / shortcut / alias audit exist. The audit is **READY**: `GENERATOR_AUDIT.json`.
- Training starts only after this commit and the owner's go (item 11).
- **Owner go given 2026-10-20.** The same-family HOLDOUT is not reinstated; FAM5 is the only sealed external family holdout. PRE-RUN FREEZE: `RUN_MANIFEST.json` and `RUN_ENV_AND_CONFIG.json`.

**Companion documents:**
- `DESIGN_MATRIX_DRAFT.csv`
- `ALIAS_AUDIT.md`
- `GENERATOR_AUDIT_PLAN.md`
- `STATISTICAL_ANALYSIS_PLAN.md` (SAP)
- `COMPUTE_BUDGET.md`

**Code and outputs:**
- generator: `doe_n2_generator.py`
- audits: `doe_n2_audit.py`, `alias_audit_n2.py`
- outputs: `GENERATOR_CONFIG.json`, `GENERATOR_AUDIT.json`, `ALIAS_AUDIT_RESULT.json`

## 1. Relation to DOE-N1

**Kept as history (unchanged):** the frozen DOE-N1 results (`127fdee`), hostile review A (`4f86567`), and hostile review B with its frozen verdict `DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE` (`cd06918`).

**Scientific interpretation of N1 after the `?`-count discovery: CONFOUNDED / SHORTCUT_CONTAMINATED** (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`):
- a count-only classifier reaches AUC 0.90 on N1 far items;
- with the shortcut neutralised, SF2's advantage is seed-unstable (+0.14 vs −0.09).

**N2 is not a replication of N1.** It is a **fresh decisive experiment with a corrected generator**.

**Not reused:**
- N1 data, checkpoints and selected cells;
- N1 observed effect sizes, for any threshold.

**N1 informs only:**
- the design (factors, the shortcut fixes, N_TRAIN 8192);
- power planning.

## 2. Hypotheses

**H-N2 (primary).** On a far-evidence sufficiency task, SF2 discriminates **evidence-present from evidence-missing counterfactual twins** better than full-attention Transformers, including a parameter-matched one. In this task:
- the decisive evidence, or its redaction, lies ≥ 1000 positions before the decision;
- all nuisance variables are matched between twins.

**Measure:** the cell-stratified within-cell AUC over the preregistered far region R_far (all 32 B = 1 main-factorial cells).

**H-N2-FFD (key secondary).** The same holds when the hard distractors are also far and only far (FFD block). There:
- T_LOCAL cannot solve the task in principle;
- T_GLOBAL sees everything;
- SF2 must select (at least 102 candidate far positions per item vs a top-k of 16, audited).

**H-N2-B (conditional).** The advantage is carried by the transferable M1 semantic-salience mechanism rather than by the SF2 architecture as a whole.

## 3. Arms and seeds

| Arm | Definition | Seeds |
|---|---|---|
| SF2 | frozen SF2 v1 (`SF2/srsm_sf2_attention.py`; dense reference implementation, unchanged) | 3 paired |
| T_GLOBAL | NICHE construction, full causal attention (window MAX_LEN + 1 = 1501 ≥ 1443, audited) | 3 paired |
| T_GLOBAL_PM | `n2_arms.make_pm` (frozen `f06eadb`), FFN widened to SF2's parameter count | 3 paired |
| T_LOCAL | window 16 × 4 layers → receptive field 61 positions (audited); **diagnostic control only** | **1** (seed 20262001) |
| TG+M1 (N2-B only) | T_GLOBAL with every block attention replaced by `MechAttention(M1=1, M2=M3=M4=0)` loaded from T_GLOBAL (strict=False), so it equals T_GLOBAL at initialisation. Not in the frozen 2^(4−1) list; added and micro-tested before N2-B | 3 paired |

- **Training seeds:** 20262001, 20262002, 20262003 (new; not the N1 seeds).
- **Protocol:** exactly N1's (NICHE-D2 optimiser, lr 1e-4, 10% hash validation, best-epoch weights, patience 3, cap 12, CPU fp32).

## 4. Data (`doe_n2_generator.py`; `GENERATOR_AUDIT_PLAN.md` §1)

**Base:** N1 rules plus corrections G1–G6.

- **G1 Counterfactual twins.** Every test latent scenario yields an evidence-present and an evidence-missing item.
- **G5 Swap construction.** The twins differ only by one swap of a redaction mark: the decisive element vs a matched distractor line carrying the same value. This makes the following identical within every pair: character multiset, length, separator count, event count, distractor count and types, query position, relevant-line positions, number and form of redaction marks (6 `?` characters, one `??` actor mark, in every item).
- **G6 D redefined (N2 only).** D manipulates ID similarity only; distractor verbs are uniform over all 7 verbs at both levels. In E1G1 the setter shares no letter with the subject. Both changes are needed for G5.
- **G2 FFD.** Far-only hard distractors.
- **G3 Fresh seeds.**
- **G4 Training.** Full factorial over A–H, 8192 independent latents, FAM1 / FAM2. The same construction makes the training data nuisance-free as well.

**Test design:**
- 64-cell full 2^6 over A B C D E G, plus the 16-cell FFD block (`DESIGN_MATRIX_DRAFT.csv`; aliasing in `ALIAS_AUDIT.md`).
- **TEST (FAM3 / FAM4):** 240 independent latent twin pairs per cell = 38,400 items. Surface variants are never counted as independent samples: the unit of inference is the latent pair.
- **FAM5 (ring topology), sealed external family holdout:** 120 latent twin pairs per cell = 19,200 items. Model outputs on FAM5 are hashed and **not opened until the primary TEST analysis is committed**.
- The same-family fresh HOLDOUT of the earlier draft is replaced by FAM5. The owner may reinstate it; that adds about 1.6 days of SF2 evaluation.

**Audit: READY.** Highlights (full results in `GENERATOR_AUDIT.json`):
- every nuisance-only probe (count, character histogram, subject-mention counts, T_LOCAL-receptive-field local probe) has F0 vs F1 AUC **exactly 0.500** on TEST far / FFD and FAM5;
- mark-position probe: maximum CI lower bound 0.513 (near region; far region 0.495). All are under the frozen block line, CI LB ≤ 0.52;
- the intended far-evidence oracle is 100% correct, and the local oracle gives no information on far items;
- the independent solver agrees 100%;
- there are 0 duplicates, including against every N1 split.

## 5. Endpoints and decisions (full specification: SAP)

**Primary:** Δ_TG,s and Δ_PM,s in AUC_far (cell-stratified, within-cell present-vs-missing), per seed and pooled.

**Scientific confirmation (tiered):**

| Verdict | Requires |
|---|---|
| **CONFIRMED_STRONG_NICHE** | Δ_TG > 0 in **3 / 3** seeds; pooled Δ̄_TG cluster-aware 95% CI LB > 0; pooled Δ̄_TG > 0 on the **sealed FAM5** holdout; pooled Δ̄_PM > 0; integrity gates (C-S0). Effect size is reported separately by the practical flag |
| **CONFIRMED_DIRECTIONAL_NICHE** | as STRONG but **≥ 2 of 3** seeds (not 3 / 3), **and** C-P1 met (Δ̄_TG ≥ 0.05 and Δ̄_PM ≥ 0.05) |
| **CONFIRMED_DIRECTIONAL_BUT_SMALL** | as DIRECTIONAL (≥ 2 / 3 seeds, CI LB > 0, FAM5 > 0, PM > 0), but C-P1 not met: scientifically present, practically small |
| **NOT_CONFIRMED** | the scientific criteria fail, with reason codes |
| **BLOCKED_INVALID** | an integrity gate (C-S0) fails |

**Practical significance (separate from scientific):**
- C-P1: Δ̄ ≥ **0.05 ΔAUC** against both T_GLOBAL and T_GLOBAL_PM. This is the program MES fixed before N1 (`6fc91ac`), kept on the AUC scale (owner, item 3).
- C-P2: SF2 latency ≤ 3 × T_GLOBAL (fixed before N1 in `56062b0`).
- Neither threshold is derived from N1 observations.

**Secondary (Holm):** FFD Δ; FFD − matched B1D1 Δ; B×C, E×G, A×D and B effects on Δ.
**Additionally reported:** paired twin-ordering accuracy and the accuracy decomposition.

**N2-B** runs **only if** the final state is CONFIRMED_STRONG_NICHE or CONFIRMED_DIRECTIONAL_NICHE (item 12; BUT_SMALL does not qualify), after owner acknowledgement.

## 6. Hostile review, stops and immutability

- Hostile review and integrity stops as in SAP §7.
- Training must not start unless the generator audit, alias audit, shortcut audit and this preregistration are all PASS and committed (item 11).
- **Execution order** (owner): (A) train SF2 / T_GLOBAL / T_GLOBAL_PM × 3 paired seeds (+ T_LOCAL 1 seed) → (B) evaluate TEST → (C) mechanical primary analysis → (D) hash and commit the primary artifacts (`PRIMARY_RESULTS.json`; then `PRIMARY_FREEZE.json` with that commit and hash) → (E) only then unseal FAM5 → (F) FAM5 evaluation → (G) states by the preregistered rules only → (H) hostile review → (I) N2-A final freeze.
- **FAM5 exposure.** No FAM5 prediction, score or aggregate exists before step D: the runner and the analysis refuse FAM5 without a matching `PRIMARY_FREEZE.json`.
- **Bug policy.** A scientific-impacting bug found during the run → **ABORT_N2_A**: no fix-and-continue; cause and scope recorded; re-preregistration. Logging, monitoring or crash-recovery fixes that touch no model semantics, data, metric or threshold are allowed, and each is recorded.

**Frozen once training starts:** arms, seeds, endpoints, region, tiers, thresholds, secondary family, decision rules, design, generator and data. An SF3 or an efficient SF2 kernel cannot enter N2.

## 7. Deviations from the pre-N1 DOE-N2 framework (`56062b0`)

| Framework item | Final | Reason |
|---|---|---|
| Niche from N1 `niche_primary` (ANC-DISTRACT) | far-evidence sufficiency over R_far | ANC-DISTRACT eliminated in N1 review A; owner instruction |
| Primary = cell accuracy | threshold-free cell-stratified twin AUC | N1 abstention confound |
| 8-arm M1–M4 DOE | conditional N2-B with TG+M1 only | owner instruction; budget |
| Seeds 20261008–10 | 20262001–03 | independence from N1 |
| FAM5, 400 per niche cell | FAM5 as sealed external family holdout, 120 latent pairs per cell × 80 cells | owner item 9; full coverage |
| Hierarchical bootstrap over seeds | latent-pair cluster bootstrap with seeds as blocks, plus seed-count criteria (tiered) | 3 seeds make seed resampling degenerate; owner item 2 |
| CONFIRMED needs 3 / 3 seeds | tiers: DIRECTIONAL (≥ 2 / 3), STRONG (3 / 3) | owner item 2 |
| N1 factor D (neutral `w` verbs at D = 0) | D = ID similarity only, uniform verbs (G6) | required for the nuisance-matched twin swap (G5) |

## 8. Risks (stated before data)

- **Power** (SAP §9): about 0.5–0.65 for DIRECTIONAL and about 0.2–0.25 for STRONG, if the shortcut-free N1 seed spread holds. The effect may be smaller (winner's curse, corrected generator). NOT_CONFIRMED remains plausible and informative.
- **The corrected generator changes the task for every arm.** No arm-specific adjustment is allowed afterwards.
- **C-P2 is expected to fail** with the dense SF2 implementation.
- **Residual near-region mark-position signal** (AUC 0.514, LB 0.513). It is under the block rule, and the primary far region is unaffected (0.495). It is reported in the hostile review.
- **The legitimate partial cue** "any redaction on a subject line" reaches AUC 0.873. Using it requires finding the subject's far lines, which is the intended retrieval. Distinguishing decisive from non-decisive redaction is needed in about 1/4 of present items.

## 9. Resolved owner decisions (2026-10-20)

1. N2-A authorised.
2. Tiers for C-S1 (item 2).
3. C-P1: MES 0.05 ΔAUC (item 3).
4. T_LOCAL: 1 seed (item 4).
5. Twins with matched nuisances (item 5).
6. Nuisance-only probes with a BLOCK rule (item 6).
7. 64 + 16 cells (item 7).
8. 240 latent twin pairs per cell (item 8).
9. FAM5 sealed (item 9).
10. Oracle checks (item 10).
11. Gating (item 11).
12. N2-B condition (item 12).

**Still open for the owner:** reinstate the same-family HOLDOUT (yes / no; default no); final go to start training.
