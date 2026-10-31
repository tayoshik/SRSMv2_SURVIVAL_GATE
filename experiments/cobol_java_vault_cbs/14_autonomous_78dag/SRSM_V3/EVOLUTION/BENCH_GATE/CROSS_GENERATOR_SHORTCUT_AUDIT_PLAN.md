# Cross-generator shortcut audit — DOE-L / N2 / 22-level (A5-07; FROZEN before execution)

**Owner instruction:** 2026-10-31 §6–§8. The question is whether the MT-SUBJ-v1 shortcut (W25: a label-correlated global verb count) is specific to MT-SUBJ.

**Constraints:**
- The audit is **data only**: input texts and generator labels.
- It does not open, read or compute any model output, loss, accuracy, AUC or score file, and no Stage 1 or Stage 2 result file.
- **DOE-L Stage 2 keeps running.**
- **FAM5 is not read and is not generated:** no `fam5` file and no FAM5 family.
- **N2 TEST is not read:** the N2 generator is audited by regenerating with fresh audit seeds.
- The frozen generators are imported and never modified: `DOE_N2/doe_n2_generator.py` and `POST_N2/DOE_L/doe_l_generator.py`.

## 1. Why the existing DOE-L / N2 audits do not settle the question

The frozen N2 / DOE-L generator audits (`POST_N2/DOE_L/GENERATOR_AUDIT.json`, `DOE_N2/GENERATOR_AUDIT.json`) tested nuisance probes for **present vs missing within twin pairs** only.

They did **not** test the **YES vs NO** (underlying) label:
- Distractor verbs are uniform over `sckrpnw` (N2 rule G6).
- The relevant lines carry s / c in a label-dependent way: E0G0 has R1 = R2 = s (YES) or c (NO); E0G1 has R2 = s / c; E1G0 has R1 = s / c.
- This is the **same construction as W25**, so a global s − c count may predict YES vs NO on the training distribution.

**Expected exposure** (a design argument, to be measured):
- The primary DOE-L response, L1, is a **within-twin pair-AUC**. Twins have identical character multisets, so any multiset statistic gives tied scores and pair-AUC exactly 0.5.
- A YES / NO count shortcut would therefore affect the **training signal** (W16 / learnability interpretation), not L1 directly.
- Only features that differ between twins can reach L1: the moved mark's position and its local character context.

## 2. Targets and data

| Target | Item-level label probes (training distribution) | Pair-level probes (evaluation distribution) |
|---|---|---|
| **DOE-L** (`doe_l_generator.py`, N2.1 lineage) | the actual `POST_N2/DOE_L/DATA/DEV_TRAIN_32K.jsonl`: fit on items 0–16,383 and eval on 16,384–32,767 (the file order is already a seeded shuffle) | fit on fresh twin pairs from `doe_l_generator` (seed `XGEN-AUDIT-DOEL-pairfit`: far cells B = 1 MF + FFD, FAM3 / FAM4, test pool, 120 latent pairs per cell, labels balanced as in `doe_l_data.py`). Eval on the actual `DEV_VAL.jsonl` far pairs (1,920) and, as a diagnostic, its near pairs (320) |
| **N2** corrected generator (`doe_n2_generator.py`) | fresh training distribution (full factorial A–H, FAM1 / FAM2, train pool, as in `build()`): 16,384 fit (`XGEN-AUDIT-N2-trainfit`) + 16,384 eval (`XGEN-AUDIT-N2-traineval`). The actual `N2_train.jsonl` (8,192) is also evaluated with the fit-split probes | fresh twin pairs, far cells, FAM3 / FAM4, test pool: fit 120 pairs per cell (`XGEN-AUDIT-N2-pairfit`), eval 40 pairs per cell (`XGEN-AUDIT-N2-paireval`) |
| **22-level** | **design audit only.** The generator is not built (`DOE_22LEVEL/PREREGISTRATION_DRAFT.md` and `GENERATOR_AUDIT_PLAN.md`). The checklist is in §6 | — |

## 3. Feature families (text only; the subject x is used only where stated)

| Family | Contents | Taxonomy |
|---|---|---|
| VERBCOUNT | counts of the 7 verbs and of the verb-mark `?` over event lines | global-count, class-frequency |
| ZONEVERB | VERBCOUNT separately for the near zone, the middle lines and the far zone | positional + count |
| UNIGRAM | counts of every character | token frequency |
| BIGRAM | adjacent-character counts (the alphabet observed in the fit split) | local, formatting |
| STRUCT | length; counts of `;`, `?` and `??` (actor marks); padding-line count; event-line count; index of the final `?` | length, formatting, metadata |
| MARKPOS | one-hot of the line index of every verb mark (240) and actor mark (240); min / mean / max line distance of the marks | position |
| IDFREQ | query-free: letter frequencies, first / second position × actor / target (26 × 4); their maxima; distinct actor / target counts | ID, family / template (hubs, chains, bursts) |
| QUERYID | uses x, no verbs and no marks: the number of lines with target x and with actor x; near-miss target count; the counts of x-target lines in the near / middle / far zones; the line distance of the last x-target line | ID-position, evidence-position |

QUERYID is never combined with VERBCOUNT, ZONEVERB, UNIGRAM, BIGRAM or MARKPOS. Their interaction ("a mark on a subject line", "the verb on a subject line") is the retrieval task itself, not a shortcut.

**Rule probes:**
- R_SC: score_YES = count(s) − count(c) over visible verbs (the W25 analogue);
- R_SC_ZONE: the same restricted to the zone of the item's relevant lines. The zone is known from the factor B only through position, so this probe is reported, not gated.

**Learned probes:**
- LR_<family> for each family;
- LR_ALL on all families except QUERYID;
- TREE3 / TREE5 on VERBCOUNT + ZONEVERB + UNIGRAM + STRUCT + IDFREQ + MARKPOS summary statistics;
- TREE5_Q on QUERYID + STRUCT.

Implementation: `gate_core` logistic regression and CART with the MT gate settings.

## 4. Responses

**Item level** (eval split):
- **3-class** macro AUC (YES / NO / INSUFFICIENT_EVIDENCE);
- **YES vs NO** AUC among items whose label ≠ INSUFFICIENT_EVIDENCE;
- **OPEN vs not** AUC.

Subsets: all; A0; A1; near (B0); far (B1); and E0G0 (reported only).

**Pair level** (eval twin pairs):
- the share of pairs with score(present) > score(missing), ties ½;
- the score is either P(not OPEN) from a binary present / missing probe, or the L1 form s = 1 − (1 − p_yes) · p_open|not-yes from a 3-class probe fitted on the item-level fit split;
- 95% CI by bootstrap over pairs (2,000 resamples, seed 20263801);
- far (primary) and near (diagnostic).

## 5. Classification rules (frozen)

**PAIR_SHORTCUT (affects the primary L1 of DOE-L, or the N2 twin metric):**
- any probe whose far pair-AUC has a bootstrap 95% LB > 0.52. This is the frozen DOE-L / N2 nuisance rule.
- A point estimate ≥ 0.52 with LB ≤ 0.52 is **WEAK_RESIDUAL**: it is recorded, but it is not contamination.

**TRAINING_LABEL_SHORTCUT:**
- any item-level probe with eval AUC ≥ 0.52 (3-class, YES vs NO, or OPEN vs not) on any subset;
- it is **SERIOUS** if ≥ 0.55.

**Consequences:**

**DOE-L, PAIR_SHORTCUT** → **DOE_L_GENERATOR_CONTAMINATED**.
- The audit result is committed before any Stage 2 metric is opened, and reported to the owner.
- Remaining Stage 2 compute is stopped **only** if the contamination covers every far cell, because L1 then cannot measure learnability. Otherwise Stage 2 continues and the analysis carries the caveat.
- Existing outputs are never deleted.
- A corrected generator is a **new experiment ID** with a new preregistration. It is never a continuation of DOE-L.

**DOE-L, TRAINING_LABEL_SHORTCUT only:**
- It is recorded as a weakness (learnability interpretation: a model can lower the training loss on YES / NO without retrieval).
- Stage 2 **continues**: L1 is invariant to multiset statistics (§1), and the pair probes check this empirically.
- If SERIOUS → reported to the owner as a serious generator shortcut (owner stop list).

**N2:**
- Its historical verdict **BLOCKED_INVALID** is not changed.
- A PAIR_SHORTCUT or a SERIOUS training-label shortcut is recorded as **BLOCKED_INVALID + GENERATOR_SHORTCUT_CONTAMINATION** (an additional interpretation).
- Otherwise the result is saved as negative audit evidence: "the MT-SUBJ shortcut does not recur".

**22-level:** any inherited finding is written into the design audit and reported to the owner. A generator change for the 22-level DOE is a scientific design change and needs the owner. Nothing is implemented here.

**Controls (frozen):**
- **POSITIVE_CONTROL:** the gate code (`gate_core`) is already validated by `test_gate_core.py` and by the MT v1 BLOCK.
- **PAIR_TIE sanity:** VERBCOUNT, UNIGRAM and STRUCT must give a pair-AUC of exactly 0.5 on the twin pairs (identical multisets). If not → twin construction broken = IMPLEMENTATION_BUG or a generator defect; report.
- **ORACLE sanity:** the N1 oracle reproduces every label on all audited items.

## 6. 22-level design-audit checklist (document-level)

Against `DOE_22LEVEL/PREREGISTRATION_DRAFT.md` and `DOE_22LEVEL/GENERATOR_AUDIT_PLAN.md`:

1. Lineage: is it DOE-L (N2 + N2.1) plus continuous decisive-line placement? If so, every DOE-L finding is inherited.
2. Does audit A3 cover only present / missing within pairs? Is a YES / NO training-label probe missing?
3. Are the shortcut-taxonomy items covered: local, global-count, positional, formatting, class-frequency, ID, length, repeated-template, family?
4. Does continuous placement create a new distance–nuisance coupling? (A4 covers distance-label independence.)
5. Recommendations: audit additions only. Any generator change goes to the owner.

## 7. Outputs

- `EVOLUTION/BENCH_GATE/cross_generator_audit.py` writes `CROSS_GENERATOR_SHORTCUT_AUDIT_RESULTS.json` (refuses to overwrite), with input sha256 of the generators and data files.
- `CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md`: tables, classification, consequences, and the 22-level checklist.
- Runtime: WSL venv, single thread, beside Stage 2 (memory checked first; the audit aborts if available memory < 1.0 GB).
