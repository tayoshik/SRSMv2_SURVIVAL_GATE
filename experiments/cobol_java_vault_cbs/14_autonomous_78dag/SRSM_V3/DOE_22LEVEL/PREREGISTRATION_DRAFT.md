# DOE-22LEVEL — Evidence-distance response curves · Preregistration DRAFT

> **Header status note (appended 2026-10-31; text below kept as written).**
> - The bullets "DRAFT … Not frozen" and "the only computation run is `power_sim.py`" are out of date.
> - **The primary configuration is FROZEN** in §12 (owner approval; reference `87466d7`, frozen in `c1b2f17`): 6 seeds, 224 pairs per level, MES ΔAUC 0.05, ≥ 4 / 6 directions, 22 levels, both comparators.
> - Computation run since: `power_sim_v2.py` (`87466d7`) and `power_sim_v2b_joint.py` (`c1b2f17`, joint power 0.794). Still no generation, training or evaluation.
> - §10 item 2 ("5 paired seeds") is superseded by §12 (6 seeds).
> - The design is otherwise still a draft: the generator is not built, and the entry condition (§7) is not met.
> - Found by the state audit of 2026-10-31 (HEAD `9b1df2a`).

**Status: DRAFT for owner review.**
- Nothing has been generated, trained or evaluated for this DOE.
- The only computation run is the synthetic power simulation (`power_sim.py`, no models).
- Not frozen.

**Entry condition, currently NOT met:**
- The Learnability Gate (§7) requires every primary architecture to be LEARNABLE on the shortcut-free development task.
- DOE-L Stage 1 found T_GLOBAL learnable in 0 of 8 screened regimes (`POST_N2/DOE_L/STAGE1_RESULTS.json`).
- DOE-L Stage 2 is running.

**Current claim (unchanged):** no confirmed SF2 superiority over Transformer. DOE-N1 is CONFOUNDED / SHORTCUT_CONTAMINATED; DOE-N2-A is BLOCKED_INVALID.

## 1. Question

How does each architecture's ability to tell evidence-present from evidence-missing twins change with evidence distance?

The aim is the **shape** of the distance-response curve: degradation point, slope, crossover, distant-region level. A single-distance win is not the aim.

## 2. Architectures

| Role | Architectures |
|---|---|
| Primary | SF2, T_GLOBAL, T_GLOBAL_PM (constructions frozen in DOE-N2-A) |
| Diagnostic control | T_LOCAL: window 16 × 4 layers, receptive field ≈ 61 positions. Its expected breakdown near 61 is a positive control for the whole design. |

**Train once, evaluate many.**
- Each architecture × seed is trained **once** with the DOE-L common protocol.
- The frozen checkpoint is then evaluated on all 22 distance levels.
- No model is retrained per DOE cell.

## 3. Factors (`DESIGN_MATRIX.csv`, 88 cells)

| Factor | Levels | Generator mapping |
|---|---|---|
| Evidence distance | 22 non-uniform levels: 20, 40, 60, 80, 120, 160, 240, 320, 400, 500, 600, 700, 800, 900, 1000, 1050, 1100, 1150, 1200, 1250, 1300, 1400 | position of the decisive line |
| Hard distractor | OFF / ON | N2 factor D: similar-ID distractors (uniform verbs, G6) |
| Evidence density | 5% / ~0.8% | N2 factor A: the 2 relevant lines among 40 / 240 event lines |
| Evidence PRESENT / MISSING | counterfactual twins | N2 G1 / G5 swap construction (identical marks) |

**Distance design.** The spacing is dense around the T_LOCAL receptive-field boundary (≈ 61) and in the far region (≥ 1000, the former far definition).

**Distance realisation.**
- Lines are 6 characters, so the decisive line's distance to the last position is 1442 − 6i.
- Every nominal level is realised by the nearest such value (error ≤ 2; `DESIGN_MATRIX.csv`).
- **The analysis uses the realised token distance of the decisive element as the continuous covariate**: verb element = line distance − 2, actor element = line distance − 1 / line distance.
- The 22 nominal levels stay fixed.

**Nuisance generator factors.** C, E and G are balanced within each cell (7 latents per C × E × G combination). Family FAM3 / FAM4 alternates.

**Not used:** N2's H (far-only distractor block), because "far zone" has no meaning for a continuous distance.

**Placement rules:**
- **Other relevant line:** 1–5 lines away on the side the oracle requires.
  - farther for E = 0, where the decisive line is the later one;
  - nearer for E = 1, truncated at the sequence end.
- **Matched line M:** drawn from the decisive line's own neighbourhood distribution (N2.1 rule). This is verified by the pair-equivalence audit.

## 4. Sample size

- **Per (distance level × cell):** 56 independent latent twin pairs.
- **Per distance level:** 224 pairs (≥ 200 recommended).
- **In total:** 4,928 pairs = 9,856 items per checkpoint.
- **Seeds:** **6 paired seeds per primary architecture** (mechanical selection, `POWER_SIMULATION.md` §6, V2), 3 for T_LOCAL.
- **Pair target:** 200 per level. 224 are realised, so that C × E × G stays balanced (7 per combination); 224 ≥ 200. Seeds and pairs are fixed until the results are seen.
- **Surface renderings never count as independent samples.** The analysis unit is the latent twin pair, clustered by latent.

## 5. Data

| Corpus | Content |
|---|---|
| Training | new seeds `DOE-22L-train-*`; decisive line uniform over every realisable line (not only the 22 levels); same factor mixture; FAM1 / FAM2; train identity pool |
| TEST | new seeds `DOE-22L-test-*`; FAM3 / FAM4; test identity pool |
| FAM5 | stays **sealed**, unused |

DOE-N2 TEST is not reused.

## 6. Audits before any analysis (`GENERATOR_AUDIT_PLAN.md`)

All three must pass before any model is evaluated:
- the generator shortcut audit;
- the distance realisation audit;
- the pair-equivalence audit.

## 7. Learnability Gate (mandatory)

- **DOE-L:** DOE-L must end with COMMON_PROTOCOL_FOUND and every primary architecture LEARNABLE.
- **New training distribution:** every primary architecture × seed must also pass the frozen DOE-L LEARNABLE criteria on a held-out development split of the new training distribution. The criteria are far pair-AUC ≥ 0.65 (LB > 0.55), max class share < 0.90, and a non-trivial checkpoint.
- **Failure:** a constant predictor, or any primary architecture failing the gate, means **no capability analysis**. The DOE stops as BLOCKED_BY_LEARNABILITY. Comparing against a constant model is not allowed.

## 8. Estimands and analysis (`STATISTICAL_ANALYSIS_PLAN.md`)

**Primary analysis:**
- the Model × distance-response curve;
- segmented regression as the primary analysis;
- restricted cubic spline and GAM as sensitivity analyses;
- the 22 levels are never tested one by one.

**Estimands:**

| # | Estimand |
|---|---|
| 1 | T_LOCAL breakdown distance |
| 2 | T_GLOBAL degradation point |
| 3 | SF2 degradation slope |
| 4 | SF2 vs T_GLOBAL crossover distance D* |
| 5 | distant-region (d ≥ 1000) average ΔAUC, SF2 − T_GLOBAL and SF2 − T_GLOBAL_PM |

**Practical MES:** ΔAUC ≥ 0.05.

## 9. Integrity

- No distance level is added, removed or moved after any result.
- No threshold or MES change after results.
- TEST is never used for protocol selection; FAM5 is not opened.
- No seed is dropped silently.
- No post-hoc budget increase for one architecture.
- BLOCKED is never a win; negative evidence is kept.
- **Monitoring:** progress only. Metrics are quarantined until the preregistered analysis.

## 12. FROZEN PRIMARY DOE CONFIGURATION (owner approval of Power V2; reference commit `87466d7`)

Unchanged until the main results are seen:
- **6 paired training seeds** per primary architecture.
- **224 independent latent twin pairs per distance level.** This is the real design that keeps C / E / G balanced. The 200-pair simulation stays as the design-time simulation. The increase to 224 is not used to change any threshold or seed count.
- **MES** ΔAUC = 0.05.
- **Seed-direction consistency:** at least 4 of 6 paired seed differences > 0.
- **The 22 distance levels**, unchanged.
- **T_GLOBAL and T_GLOBAL_PM both required comparators.**

**Primary confirmation** requires all three of:
- the preregistered hierarchical CI LB > 0;
- ≥ 4 / 6 positive seed differences;
- every other frozen comparator / holdout criterion.

4 / 6 alone is not a confirmation criterion.

**Power reporting.** Power is reported vs T_GLOBAL, vs T_GLOBAL_PM and jointly (`POWER_SIMULATION.md` §8). Low joint power never justifies dropping a comparator.

## 11. Owner policy after `2892d67` (fixed)

- **MES:** ΔAUC = 0.05, not lowered for power.
- **Classification:** DIRECTIONAL_CONFIRMED / DIRECTIONAL_BELOW_MES / PRACTICALLY_RELEVANT / STRONG_PRACTICAL_CONFIRMATION (SAP v0.3).
- **The 22 levels** are not changed after results.
- **D_T:** the T_GLOBAL change point is reported as an interval, never as "fails at X".
- **TRAINING_INSTABILITY_SIGNAL:**
  - **Trigger:** a between-seed SD of the far pair-AUC ≥ 0.04 in the learnability-gate development split, i.e. before any TEST evaluation.
  - **Action:** record it as a signal rather than only a power problem, and add optimisation / salience-routing / memory-selection / initialisation-sensitivity instability to the Weakness Ledger.
  - **Why the check sits here:** DOE-L Stage 2 cannot estimate this SD, because it trains one seed per architecture × protocol.
  - **Not an automatic failure.**
  - **Always reported, per architecture:**
    - the sample SD;
    - a bootstrap 95% interval over seeds (2,000 resamples, seed 20263401);
    - the six individual seed values;
    - single-seed-removal sensitivity (the SD and the mean for each leave-one-out set).

## 10. Open decisions for the owner (items 1–2 resolved by §11 and V2)

1. **Sample-size unit.** "100 minimum / 200 recommended per distance level" is read as **per level, pooled over the 4 hard × density cells** (224 per level, 56 per cell). Per level × cell would be 4× the evaluation cost: about 39,000 items per checkpoint.
2. **Seeds.** The power simulation shows that training-seed variance dominates the distant-region CI. It recommends 5 paired seeds per primary architecture (3 in N2). This costs about 5–7 days of CPU per SF2 seed.
3. **Hard distractor = N2 factor D** (similar IDs everywhere), not N2's H.
4. **Realised token distance** as the analysis covariate, with nominal levels fixed.
5. **Training distribution.** Uniform over all distances (§5). This differs from the DOE-L near / far-zone training data, so §7 adds a learnability check on the new distribution.
