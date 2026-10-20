# DOE-N2 — Alias Audit (FINALIZED)

**Computed by:** `alias_audit_n2.py` → `ALIAS_AUDIT_RESULT.json`, plus a resolution check over all words of length ≤ 4. No data or model was involved.

## Requirement (owner instruction 2026-10-20)

The three two-factor interactions below must not be aliased with each other:
- **B×C** — distance × contradiction;
- **E×G** — history dependence × state transition;
- **A×D** — evidence density × hard distractor.

Additional requirements adopted here:
- none of the three may be aliased with a main effect or with any other 2FI;
- main effects must be clear of all 2FIs (Resolution ≥ V).

**N2 change that shapes the design.** F (evidence completeness) is a **within-cell** factor in N2: every cell holds 50% complete and 50% redacted items. This is required by the primary endpoint, a within-cell AUC for complete vs redacted evidence. The between-cell factors are therefore the six factors A B C D E G. H (far-only hard distractors) lives in a separate block (§3).

## 1. Candidate designs

| Design | Between-cell runs | Shortest alias word | B×C | E×G | A×D | Verdict |
|---|---|---|---|---|---|---|
| N1 2^(7−3) Res IV (reference, 7 factors incl. F) | 16 | 4 | = AD = EG | = AD = BC | = BC = EG | **fails**: the three required 2FIs form one alias chain (EG = −BC = −AD, as found in N1 hostile review A) |
| N1 + targeted foldover on B | 32 | 4 | clear | = AD | = EG | **fails**: E×G and A×D stay aliased |
| 2^(6−2), E = AB, G = CD (generators searched to clear the three 2FIs) | 16 | **3** (A = BE, C = DG, …) | clear | clear | clear | **fails**: Resolution III, so main effects are aliased with 2FIs |
| 2^(6−2) standard Res IV (E = ABC, G = BCD) | 16 | 4 | = AE = DG | = AD | = EG | **fails** |
| 2^(6−1) Res VI (I = ABCDEG) | 32 | 6 | clear | clear | clear | passes |
| **Full 2^6** | **64** | none | clear | clear | clear | **passes, no aliasing at any order** |
| D-optimal (main effects + all 2FIs, 22 parameters) | ≥ 22 | depends | — | — | — | not needed: for that model on 64 candidate runs, the full factorial is itself D-optimal (orthogonal) |

## 2. Choice: full 2^6 main factorial (64 cells)

The minimum-compute argument rests on how N2 spends compute.

- **Training is independent of the test design.** Each arm × seed is trained once, on a full-factorial training mixture (as in N1). The number of test cells changes no training cost.
- **Evaluation cost is proportional to the number of test items, not cells.** At a fixed item budget (9,600 items per corpus), the full factorial costs exactly the same as the 32-run Res VI fraction (120 vs 240 items per cell).
- Every preregistered criterion is region-level or a factor contrast, so precision depends on total items, not on items per cell.
- **The full factorial therefore removes all aliasing at zero extra cost.** It also gives the far-far-distractor block (§3) a complete set of 16 matched comparison cells (B = 1, D = 1, H = 0), against 8 under Res VI.

**Rejected:** Res VI. Equal cost; it keeps 3FI aliasing and leaves fewer matched cells for the H contrast.

## 3. Far-far-distractor (FFD) block

- 16 cells: B = 1, D = 1, H = 1, with A, C, E, G full 2^4. F is within-cell.
- H (hard distractors placed only in the far zone; see `GENERATOR_AUDIT_PLAN.md`) is defined only at B = 1, D = 1, so it is a nested block, not a seventh crossed factor.
- **H effect:** estimated by pairing each FFD cell with the main-factorial cell that has the same A, C, E, G (and B = 1, D = 1, H = 0). That is 16 matched pairs, and the contrast is clear of every A/C/E/G effect by construction.

## 4. What remains aliased or confounded

- Nothing within the main factorial.
- H is estimable only at B = 1, D = 1. Its interaction with B or D is not estimable, by design: the condition is meaningful only there.
- **Training seed is a blocking factor.** Arms are paired within seed, so arm contrasts are within-block.

## 5. Realised design check (2026-10-20)

`doe_n2_audit.py` re-derived the 64 main-factorial cells from the generated TEST data. B×C, E×G and A×D are clear of each other, of every main effect and of every other 2FI. The realised cells equal `DESIGN_MATRIX_DRAFT.csv` (check `ALIAS_required_2fi_clear_full_factorial` and `DESIGN_matrix_matches_csv`: PASS).
