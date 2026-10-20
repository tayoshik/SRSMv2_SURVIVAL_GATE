# DOE-N2 — Confirmatory Far-Evidence Sufficiency Experiment · Preregistration DRAFT

**Status:** DRAFT for owner review (2026-10-20).
- No N2 generator, data or model exists.
- No training has been started.
- After owner approval and resolution of §9, the final preregistration is committed with the generator audit and data hashes, and only then does training start.

**Companion documents:**
- `DESIGN_MATRIX_DRAFT.csv`
- `ALIAS_AUDIT.md` (+ `alias_audit_n2.py`, `ALIAS_AUDIT_RESULT.json`)
- `GENERATOR_AUDIT_PLAN.md`
- `STATISTICAL_ANALYSIS_PLAN.md` (SAP)
- `COMPUTE_BUDGET.md`

## 1. Background and independence from DOE-N1

**DOE-N1 (exploratory, `127fdee`).** Hostile reviews A (`4f86567`) and B (`cd06918`) left one candidate: better far-evidence completeness recognition by SF2. B's frozen verdict was `DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE`.

**Post-B addendum** (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`):
- the N1 endpoint was reachable by a global redaction-count shortcut (count-only AUC 0.90);
- with that shortcut neutralised, SF2's advantage is seed-unstable (seed 1 +0.14, seed 2 −0.09).

**N2 therefore treats the hypothesis as unconfirmed and possibly shortcut-driven,** and tests it in a design where that shortcut cannot exist.

**Not reused from N1 as confirmation data:**
- N1 data (train, test, twins, FRESH1);
- N1 checkpoints (all seeds, T_GLOBAL_PM);
- N1-selected cells (N1-06, N1-14, ANC-*).

**N1 informs only:**
- the design (factors, the shortcut fix, N_TRAIN 8192);
- power planning.

It never informs thresholds.

## 2. Hypotheses

**H-N2 (primary).** On a far-evidence sufficiency task, SF2 discriminates complete from redacted decisive evidence better than full-attention Transformers, including a parameter-matched one. The decisive evidence, or its absence, lies ≥ 1000 positions before the decision, and redaction marks carry no information about completeness.

**Measure:** cell-stratified within-cell AUC over the preregistered far region R_far (all B = 1 main-factorial cells).

**H-N2-FFD (key secondary).** The advantage persists, and is larger, when hard distractors are also far and only far (FFD block). There, T_LOCAL cannot solve the task in principle, T_GLOBAL sees everything, and SF2 must retrieve selectively.

**H-N2-B (conditional).** The advantage is carried by the transferable M1 semantic-salience mechanism, not by the SF2 architecture as a whole.

## 3. Arms and seeds

| Arm | Definition | Seeds |
|---|---|---|
| SF2 | frozen SF2 v1 (`SF2/srsm_sf2_attention.py`; dense reference implementation, unchanged) | 3 |
| T_GLOBAL | NICHE construction, full causal attention | 3 |
| T_GLOBAL_PM | `DOE_N2/n2_arms.make_pm` (frozen `f06eadb`): FFN widened to SF2's parameter count | 3 |
| T_LOCAL | window 16, receptive field ≈ 61 positions; **diagnostic control only** | 1 |
| TG+M1 (N2-B only) | T_GLOBAL with every block attention replaced by `n2_mech_attention.MechAttention(..., M1=1, M2=0, M3=0, M4=0)`, loaded from T_GLOBAL's weights (strict=False), so it equals T_GLOBAL at initialisation. **Not in the frozen 2^(4−1) arm list** (which has no M1-only arm): it is added to `n2_arms.MECH_ARMS` and micro-tested (initial logit difference vs T_GLOBAL = 0; gradient reaches the M1 parameters) before N2-B | 3 |

- **Training seeds:** 20262001, 20262002, 20262003, paired across arms. They are new, distinct from the N1 seeds 20261008 and 20261018.
- **Protocol:** exactly N1's (NICHE-D2 optimiser, lr 1e-4, 10% hash validation, best-epoch weights, patience 3, cap 12, CPU fp32).

## 4. Data and design

**Generator:** N1 rules plus changes G1–G5 (`GENERATOR_AUDIT_PLAN.md` §1):
- G1: F within-cell;
- G2: H = far-only hard distractors;
- G3: fresh seeds;
- G4: training full factorial over A–H, 8192 items;
- G5: identical redaction marks in every item (shortcut fix).

**Test design** (`ALIAS_AUDIT.md`):
- **main factorial:** full 2^6 over A B C D E G (64 cells; no aliasing at any order; B×C, E×G and A×D mutually clear);
- **FFD block:** B = 1, D = 1, H = 1 × full 2^4 over A C E G (16 cells);
- 120 items per cell, 50% F = 0 / 50% F = 1;
- **two corpora:** TEST and a sealed HOLDOUT, each 9,600 items plus 2,400 twins.

**Generator audit:** every check in `GENERATOR_AUDIT_PLAN.md` must be READY. That includes:
- N13: T_LOCAL cannot solve far items in principle;
- N14: T_GLOBAL sees everything;
- N15: SF2 must select;
- N16: no redaction-count or redaction-form shortcut.

## 5. Endpoints, criteria and decisions

These are fully specified in the SAP. In brief:
- **Primary:** Δ_TG,s and Δ_PM,s in AUC_far (cell-stratified), per seed and pooled.
- **Scientific confirmation (N2-A), all required:**
  - C-S1: 3 / 3 seeds Δ_TG > 0;
  - C-S2: pooled cluster-bootstrap 95% CI LB > 0;
  - C-S3: HOLDOUT sign maintained;
  - C-S4: pooled Δ_PM > 0;
  - C-S0: integrity gates.
- **Practical confirmation (separate):**
  - C-P1: Δ̄ ≥ 0.05 vs both comparators (program MES, fixed before N1);
  - C-P2: latency ≤ 3 × T_GLOBAL (fixed before N1).

  These are not N1-derived.
- **Secondary (Holm):** FFD Δ; FFD − matched B1D1 Δ; B×C, E×G, A×D and B effects on Δ.
- **N2-B** runs only after `N2A_SCIENTIFIC_CONFIRMED` and owner acknowledgement. Verdicts: M1_TRANSFERABLE / PARTIAL_TRANSFER / SF2_ARCHITECTURE_SPECIFIC / INCONCLUSIVE (SAP §8).

## 6. Hostile review, stops and immutability

Hostile review and integrity stops are as in SAP §7.

**After N2 data exist, nothing below may change:**
- arms, seeds, endpoints, region, thresholds;
- secondary family, decision rules, design or generator.

An SF3, or an efficient SF2 kernel, cannot enter N2.

## 7. Deviations from the pre-N1 DOE-N2 framework (`56062b0`)

| Framework item | This draft | Reason |
|---|---|---|
| Niche filled mechanically from N1 `niche_primary` (ANC-DISTRACT) | primary = far-evidence sufficiency over R_far | N1 hostile review A eliminated ANC-DISTRACT (abstention / locality); owner instruction 2026-10-20 |
| Primary = cell accuracy (R1 / R2) | threshold-free cell-stratified AUC | N1 showed accuracy differences driven by abstention tendency |
| 8-arm M1–M4 mechanism DOE | N2-B with TG+M1 only, conditional on N2-A | owner instruction; budget |
| Seeds 20261008–10 | 20262001–03 | independence from N1 checkpoints and seeds |
| FAM5 ring family, 400 items per niche cell | FAM3 / FAM4 only; 120 per cell × 80 cells × 2 corpora | full-factorial coverage; FAM5 deferred (owner may reinstate, §9) |
| Hierarchical bootstrap resampling seeds | item-cluster bootstrap with seeds as blocks + all-seeds criterion; seed-random-effects interval as sensitivity | with 3 seeds, seed resampling is degenerate; owner instruction specifies "3 seeds all positive" separately |
| Practical win: latency ≤ 3 × | kept (C-P2), plus C-P1 (MES on the AUC scale) | practical vs scientific separation (owner) |

## 8. Risks (stated before data)

- **Low power for C-S1:** about 0.2–0.4 (SAP §9). The shortcut-free N1 effect is seed-unstable. A NOT_CONFIRMED outcome is the most likely single result, and it would be informative.
- **The shortcut fix may change difficulty for every arm.** No arm-specific adjustment is allowed afterwards.
- **C-P2 is expected to fail** with the dense SF2 implementation.

## 9. Owner decisions required before the final preregistration

1. **Authorise compute:** about 7 days for N2-A (10 trainings), and about 1.5 days for N2-B if reached. This exceeds the §28 autonomous budget.
2. **C-S1 form:** keep "3 / 3 seeds positive" (power ≈ 0.2–0.4), or choose an alternative now, e.g. "≥ 2 / 3 and pooled CI LB > 0".
3. **Practical threshold C-P1:** confirm MES = 0.05 applied on the AUC scale, or set another value from an external rationale (not from N1 observations).
4. T_LOCAL: 1 seed (diagnostic) or 3.
5. Twins and items per cell: keep 120 per cell with twins, or reduce (`COMPUTE_BUDGET.md` §6).
6. FAM5: reinstate or keep deferred.
7. **Go / no-go given the post-B addendum:** run N2-A as a definitive test, or stop the SF2-niche line and move to the final synthesis or FREEZE path.
