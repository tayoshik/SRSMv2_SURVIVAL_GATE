# Cross-generator shortcut audit — report (A5-07)

**Inputs.**
- Plan `CROSS_GENERATOR_SHORTCUT_AUDIT_PLAN.md` (`f57f8f4`), code `bc54ac7`, one run.
- Results `CROSS_GENERATOR_SHORTCUT_AUDIT_RESULTS.json` (`49a8787`). They were committed **before any DOE-L Stage 2 metric was opened**.
- No model output, score or Stage 1 / Stage 2 result file was read. FAM5 was neither read nor generated. N2 TEST was not read.

**Sanity:**
- the oracle reproduces every label (DOE-L and N2);
- **PAIR_TIE sanity PASS:** the multiset families give a pair-AUC of exactly 0.5 on the twins.

## 1. Classification (frozen rules)

| Target | PAIR_SHORTCUT (far pair-AUC, LB > 0.52) | TRAINING_LABEL_SHORTCUT | Consequence (frozen) |
|---|---|---|---|
| **DOE-L** | **yes.** BIN_LR_BIGRAM 0.590 [0.568, 0.611]; BIN_LR_ALL 0.609 [0.587, 0.631]; L1-form LR_BIGRAM 0.607; L1-form LR_ALL 0.615 [0.594, 0.635] | **SERIOUS.** YES vs NO: ZONEVERB 0.712 (near 0.827); TREE5 0.758 (near 0.882); R_SC (s − c count) 0.593 (A0 0.648) | **DOE_L_GENERATOR_CONTAMINATED** → owner |
| **N2** | **yes.** BIN_LR_BIGRAM 0.612 [0.591, 0.633]; BIN_LR_ALL 0.621 | **SERIOUS.** YES vs NO: ZONEVERB 0.716; TREE5 0.746; R_SC 0.593. On the actual `N2_train.jsonl`: TREE5 0.748 | **BLOCKED_INVALID + GENERATOR_SHORTCUT_CONTAMINATION** (additional interpretation; the historical verdict is unchanged) |
| **22-level** | inherited by design (§4) | inherited | report to the owner; any generator change needs the owner |

## 2. Mechanism of the pair shortcut

This is a **post-hoc descriptive diagnostic**: data only, no fitting. It is reported to explain the frozen result, not to replace it.

**Mean bigram difference, present − missing, per DEV_VAL far twin pair, grouped by (E, G):**
- E0G0, E0G1, E1G0 (verb-decisive): every |Δ| ≤ 0.04. Nothing systematic.
- **E1G1 (actor-decisive): Δ(`?s`) = −0.83.** Other `?`+verb bigrams are +0.10 to +0.16.

**Cause** (`doe_n2_generator.latent`, kept in N2.1):
- In E1G1, the decisive element is R1's **actor**, and R1's verb is always `s`.
- The missing twin therefore contains `??s` + x.
- The matched line M carries the actor a1 with a **uniformly random verb** (`rng.choice(DVERBS)`). So in the present twin the actor mark sits before a random verb.
- The character multisets are identical, but the **bigram after the actor mark** reveals which twin is which.

**One-feature rule:** score = −count(`?s`), DEV_VAL far pairs.

| Pairs | Pair-AUC |
|---|---|
| E1G1 (12 of 48 far cells, 480 pairs) | **0.916** |
| other (E, G) | exactly 0.500 |
| all far | **0.604** |

**Exposure of the DOE-L classes:**
- MARGINALLY_LEARNABLE needs L1 ≥ 0.60 and LB > 0.52. **A model using only this bigram can reach MARGINALLY_LEARNABLE.**
- LEARNABLE needs L1 ≥ 0.65. The shortcut gives up to +0.104 over chance, so a model with partial genuine learning plus the shortcut could cross 0.65.
- **Taxonomy:** local / formatting shortcut (mark context). The frozen DOE-L audit missed it: its "chars" and "local" probes were multiset-based (tied), and it had no bigram-at-mark probe.

## 3. Mechanism of the training-label shortcut (YES vs NO)

- The W25 analogue. The relevant lines carry s / c in a label-dependent way, and distractor verbs are uniform over 7 letters (G6).
- **The global count** (R_SC) gives AUC 0.59.
- **The zone-restricted count** (ZONEVERB) gives 0.71 overall and 0.83 in near items. The relevant pair always lies in one zone (near for B0, far for B1), and the near zone holds few other lines. So counting s − c inside the zone predicts YES / NO **without matching the subject**.
- **Effect on the primary metric:** L1 compares twins with identical verb multisets and zones, so this shortcut cannot raise L1 directly.
- **Effect on training:** it is a strong competing solution for the 3-class loss on YES / NO. This bears on W16: the models may lower their loss without retrieval.

## 4. 22-level design audit (document-level; `DOE_22LEVEL/PREREGISTRATION_DRAFT.md`, `GENERATOR_AUDIT_PLAN.md`)

1. **Lineage:** DOE-L (N2 + N2.1) plus continuous decisive-line placement. **Both shortcuts are inherited** unless the generator is changed:
   - the E1G1 `??s` mark-context leak;
   - the YES / NO zone-count leak.
2. **Audit A3 probes present / missing with "line-level character histograms"** and similar multiset features. As in DOE-L, this **would not catch** the bigram-at-mark leak. **No YES / NO training-label probe is planned.**
3. **Taxonomy coverage** (Constitution §38):
   - missing: local / mark-context (bigram), global-count and zone-count on the underlying label, family / template;
   - present: positional (A4) and length / formatting.
4. **Continuous placement:** distance–nuisance coupling is covered by A4.
5. **Recommendation** (for the owner; not implemented):
   - Generator: in E1G1, M's verb should equal R1's verb (`s`), so the mark context is identical in both twins. Underlying-label verbs should be balanced so that the s − c counts (global and per zone) do not depend on YES / NO.
   - Audits: add the GENERATOR_SHORTCUT_GATE families, i.e. bigram / mark-context, ZONEVERB and the YES / NO probes, to A3.
   - These are scientific design changes to the 22-level DOE and **need owner approval**.

## 5. Actions taken under the frozen plan

**DOE-L:**
- Recorded as **DOE_L_GENERATOR_CONTAMINATED** (`POST_N2/DOE_L/GENERATOR_CONTAMINATION_RECORD.md`).
- The contamination covers the 12 E1G1 far cells, not every far cell. So, per the frozen rule, **Stage 2 continues** and no output is deleted.
- Its preregistered analysis will carry the contamination caveat. Whether an E1G1-excluded L1 should be reported is an analysis change: **owner decision**.

**N2:** the additional interpretation is recorded. The historical BLOCKED_INVALID verdict is unchanged.

**Owner stop list:** "DOE-L generatorに重大shortcutが発見された" and "N2 generatorに重大shortcutが発見された". **Reported to the owner.**

**Related:** Stage 1's T_GLOBAL far pair-AUC was 0.49–0.52 in all 8 cells (recorded earlier, `STAGE1_RESULTS.json`). So the Stage 1 sentinel did **not** exploit this shortcut. This is stated from the already-recorded W16 row; no new Stage 1 / 2 file was opened.
