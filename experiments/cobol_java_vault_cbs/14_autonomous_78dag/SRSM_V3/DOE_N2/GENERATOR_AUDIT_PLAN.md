# DOE-N2 — Generator and Audit Plan (IMPLEMENTED; audit READY — see §5)

**Status:** plan only. No N2 generator code or data exist yet.
- The N2 generator is written after this draft is approved.
- It must pass every check below (overall **READY**) before any N2 model is trained.
- The audit result is committed before training.

## 1. Generator: N1 rules plus five changes

**Base:** `DOE_N1/doe_n1_generator.py` (sha256 `622f55ce…`). Unchanged:
- line format, 240 lines, 1443 positions;
- factor definitions A–G, oracle, families, identity pools (train A–M / test N–Z), twin rule.

| # | Change | Reason |
|---|---|---|
| G1 | **Counterfactual twins (owner item 5).** Every test latent scenario yields an evidence-present item (F = 0, YES / NO by its underlying label) and an evidence-missing item (F = 1, INSUFFICIENT_EVIDENCE). 240 independent latent pairs per cell (TEST; owner item 8), 120 per cell (FAM5). The latent pair is the unit of inference | the primary endpoint is a within-cell present-vs-missing AUC; nuisance matching by construction |
| G2 | **H = far-only hard distractors** (FFD block, B = D = 1). Similar-ID (D-type) distractor lines appear only in the **far zone** (lines starting ≥ 1000 positions before the last position). At A = 0 every event line is placed in the far zone and the rest is padding. At A = 1, lines outside the far zone carry dissimilar-ID events (uniform verbs, G6). Relevant lines stay in the far zone; report lines (C) follow the eligible-line placement | creates the condition "far relevant evidence + far hard distractors"; with no information inside T_LOCAL's reach and selection required of SF2 (N13, N15) |
| G3 | **Fresh seeds:** `DOE-N2-train`, `DOE-N2-train-order`, `DOE-N2-test`, `DOE-N2-test-twins`, `DOE-N2-holdout`, `DOE-N2-holdout-twins` | independence from N1 |
| G5 | **Redaction marks identical across F (shortcut fix).** Every scenario (train, TEST and HOLDOUT) carries exactly the same multiset of redaction marks: 4 verb redactions (`?` in the verb slot) and 1 actor redaction (`??` in the actor slot), i.e. 6 `?` characters outside the query. F only decides whether the decisive relation is among the redacted lines. The remaining marks go on distractor lines, or on non-decisive relevant elements where N1 already redacted them. Placement follows the zone rule of the item (H = 1: far zone) | N1 addendum (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`): a `?`-count classifier reached AUC 0.90 on N1 far items, and the SF2 advantage was seed-unstable once it was neutralised |
| G6 | **D = ID similarity only; distractor verbs uniform over `sckrpnw` at both D levels; in E1G1 the setter a1 shares no letter with the subject** | required by the G5 swap: the matched line M must be able to carry the decisive verb (or a1) without being anomalous among its neighbours |
| G4 | **Training mixture:** full factorial over A, B, C, D, E, F, G, H (256 combinations) × 32 = **8192** scenarios, FAM1 / FAM2. H is a no-op when D = 0 or B = 0 | N_TRAIN as in N1 Amendment 2 (learnability established at 8192); H is in training so that FFD is not out of distribution |

**G5 as implemented (swap).** The present twin shows the decisive element and redacts the matched line M (the distractor line nearest the decisive line, set to carry the decisive verb or actor). The missing twin redacts the decisive element and shows M. All other characters are identical. Hence the character multiset, length, separators, event count, distractor count and types, query position and relevant positions are equal within every pair. Only the location of one mark differs.

**Capacity note for H = 1 at A = 1.** The far zone holds about 74 lines, so at most about 72 hard-distractor lines (against up to 238 under H = 0). The audit reports realised counts per cell.

**Test corpora:** TEST (`DOE-N2-test*`) and HOLDOUT (`DOE-N2-holdout*`). Each has the 80 cells of `DESIGN_MATRIX_DRAFT.csv` × 120 items, plus twins for E = 1, F = 0 items (2,400 per corpus).

## 2. Checks carried over from the N1 audit (must pass)

| ID | Check | Pass rule |
|---|---|---|
| A01 | no exact duplicate `rendered_input` within or across train / TEST / HOLDOUT, **and vs every DOE-N1 split** (train, test, twins, FRESH1) | 0 duplicates |
| A01b | identity pools disjoint (train A–M, tests N–Z) | pass |
| A02 | independent solver agrees with the oracle | 100% |
| A03 | every input is 1443 positions | pass |
| A04 | label balance per cell × family × F | exact |
| A04b | training full factorial balanced over the 256 combinations | exact |
| A05 | position-gap lookup classifier | ≤ majority + 0.02 |
| A05b | factor / family lookup | ≤ majority + 0.02 |
| A06 | majority vote over subject report lines (C = 1) | ≤ 0.60 |
| A06b | report lines alone | ≤ majority + 0.02 |
| A07 | lexical classifier on the last 60 positions, B = 1 items | ≤ majority + 0.02 |
| A08 | subject-line redaction presence (legitimate partial cue) | reported; must not be perfect |
| A09 | distance levels realised (B = 0: both relevant lines ≤ 60 positions back; B = 1: both ≥ 1000) | 100% |
| A10 | Factor A not aliased (input length, query position and relevant count constant; correlations reported) | as N1 |

## 3. New checks for N2

| ID | Check | Pass rule |
|---|---|---|
| N11 | **F within-cell balance:** per cell, F0 = F1 = 60; per F0 half, YES = NO; FAM3 = FAM4 | exact |
| N12 | **FFD placement:** in H = 1 items, the number of D-type distractor lines outside the far zone | 0 in every item |
| N13 | **T_LOCAL cannot solve far items in principle.** (a) Analytic: T_LOCAL receptive field = n_layers × (window − 1) + 1, read from the built model (expected 4 × 15 + 1 = 61 positions); every B = 1 relevant line starts ≥ 1000 positions back, beyond it. (b) Empirical: the best lookup classifier on the last 61 positions, over all B = 1 items (main factorial and FFD), F0-vs-F1 AUC and 3-way accuracy | (a) 100% of B = 1 items; (b) AUC ≤ 0.52 and accuracy ≤ majority + 0.02 |
| N14 | **T_GLOBAL sees the whole input:** attention window = MAX_LEN + 1 ≥ 1443 in the built model, no truncation | pass |
| N15 | **SF2 must select (selective-retrieval necessity):** in every FFD item, (a) both relevant lines lie outside SF2's local window (16) for the query position; (b) the far-zone positions in subject-related hard-distractor lines (subject as actor, or near-miss target) number ≥ 4 × topk = 64, so the top-16 far-key budget cannot cover all candidates | (a) 100%; (b) minimum over items ≥ 64; distribution reported |
| N16 | **No redaction-count or redaction-form shortcut (G5):** (a) the number of `?` characters and the number of `??` actor marks outside the query are identical in every item; (b) count-only and form-only classifiers, F0 vs F1 AUC; (c) a classifier on the positions of redaction marks (zone histogram) | (a) 100%; (b) exactly 0.50; (c) ≤ 0.55 within every cell |
| N16b | **Legitimate cue still required:** the oracle F0/F1 decision is recoverable only from the subject's relevant lines (independent solver restricted to subject lines = 100%; restricted to non-subject lines ≤ 0.52 AUC) | pass |
| N17 | **Nuisance-only probes (owner item 6):** logistic probes trained on N2_train (F0 vs F1) and scored on TEST all / far / FFD / near and FAM5 all / far. Feature sets: counts (`?`, `??`, separators, events, padding), mark-position histogram, character histogram plus verb-slot counts, subject-mention counts, and a local probe on the T_LOCAL receptive field (far items only). Cluster bootstrap over latent pairs | **BLOCK_N2 if any 95% CI LB > 0.52** (rule frozen in `doe_n2_audit.py` before its first run) |
| N18 | **Intended far oracle vs local oracle (owner item 10):** the independent solver restricted to far-zone lines must equal the label on every B = 1 item; the solver restricted to the last 11 lines must be uninformative on B = 1 items | 100%; all outputs INSUFFICIENT_EVIDENCE |
| N19 | **FAM5 sealed (owner item 9):** data hash committed; model scores hashed and unread until the TEST primary analysis is committed | procedural (SAP §6) |
| N20 | **Alias check on the realised cells and design-matrix equality** | full factorial; matches `DESIGN_MATRIX_DRAFT.csv` |

## 4. Procedure

1. Implement the generator (`doe_n2_generator.py`) and the audit (`doe_n2_audit.py`). Unit-test them on 20 items.
2. Generate train / TEST / HOLDOUT and run the audit.
   - **Not READY →** fix the generator and regenerate everything (no partial reuse). Record each iteration.
   - The audit never looks at model outputs.
3. Commit the generator, audit result and data hashes. Then the final preregistration with the data hashes. Only then train.

## 5. Audit result (2026-10-20, `doe_n2_audit.py` → `GENERATOR_AUDIT.json`): **READY**

- **Data:** train 8,192; TEST 38,400 (19,200 twin pairs); FAM5 sealed 19,200 (9,600 pairs). Bit-identical on regeneration. sha256 values are in `GENERATOR_CONFIG.json`.
- **A01–A09:** pass. Includes 0 duplicates within, across and against every N1 split, and 100% agreement with the independent solver.
- **N11 twins:** every pair is complete, has an identical character multiset, and differs only on the decisive and matched lines.
- **N12:** 0 FFD placement violations.
- **N13a:** T_LOCAL receptive field = 4 × 15 + 1 = 61 positions; every far evidence item lies beyond it.
- **N14:** T_GLOBAL window 1501 ≥ 1443.
- **N15:** FFD candidate positions: minimum 102, median 234 (≥ 64 required).
- **N16a:** 6 `?` characters and 1 `??` in every item.
- **N17 nuisance-only probes:** count, character histogram, subject mentions and local probe each give AUC = **0.500** in every region (features identical within twins). The mark-position probe gives:

  | Region | AUC [95% CI] |
  |---|---|
  | TEST all | 0.504 [0.503, 0.504] |
  | TEST far (primary) | 0.495 [0.493, 0.497] |
  | TEST FFD | 0.500 |
  | TEST near | **0.514 [0.513, 0.515]** |
  | FAM5 all | 0.503 |
  | FAM5 far | 0.497 |

  Maximum CI LB = 0.513 ≤ 0.52, so this is PASS.
- **N18:** intended far oracle 100%; local oracle on far items: all INSUFFICIENT_EVIDENCE.
- **Alias / design:** full factorial, all required 2FIs clear; the design matrix matches.
- **Reported:** the legitimate partial cue "any redaction on a subject-target line" has AUC 0.873. It requires locating the subject's lines (far, for B = 1); a quarter of present items need the decisive-vs-non-decisive distinction.
