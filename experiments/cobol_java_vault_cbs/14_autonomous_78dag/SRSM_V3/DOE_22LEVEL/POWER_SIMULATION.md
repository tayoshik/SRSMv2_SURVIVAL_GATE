# DOE-22LEVEL — Power simulation (DRAFT)

**Code and output.** `power_sim.py`, results in `POWER_SIMULATION_RESULTS.json`. 400 replicates per scenario, seed 20263300.

**What it is.** Synthetic pair outcomes only. **No model was trained or evaluated.**

## 1. Generative model (assumptions)

**Pair outcome:** w ~ Bernoulli(AUC_m(d) + u_i + e_mk), where:
- u_i ~ N(0, 0.15): latent difficulty, shared by every model and seed (common evaluation set);
- e_mk ~ N(0, σ_seed): the training-seed shift of model m, seed k;
- σ_seed ∈ {0.01, 0.02, 0.04}.

σ_seed is **unknown**. N2-A gives no estimate, because every seed collapsed. It is the dominant uncertainty of this design.

**True curves:**

| Model | Curve |
|---|---|
| T_LOCAL | 0.80 up to 61, linear to 0.50 at 120, then 0.50 (true midpoint 90.5) |
| T_GLOBAL | 0.80 flat, **or** 0.80 → 0.70 linearly from 900 to 1400 |
| SF2 | T_GLOBAL + Δ, with Δ ramping in over 900–1000; Δ ∈ {0, 0.03, 0.05, 0.08, 0.10} |

## 2. Results (T_GLOBAL flat; the degrading scenario gives the same pattern, see the JSON)

**Columns:**
- **P(LB > 0):** probability that the estimand-5 lower bound is above 0 (directional detection).
- **P(confirmed):** probability of LB > 0 **and** point ≥ 0.05, i.e. CONFIRMED_DISTANT_ADVANTAGE vs one comparator.

| pairs / level | seeds | σ_seed | Δ = 0 (type I) | Δ = 0.03 | Δ = 0.05 | Δ = 0.08 | Δ = 0.10 |
|---|---|---|---|---|---|---|---|
| 224 → simulated as 200 | 3 | 0.02 | 0.03 / 0.00 | 0.16 / 0.05 | 0.29 / 0.15 | 0.58 / 0.54 | 0.76 / 0.75 |
| 100 | 3 | 0.02 | 0.03 / 0.00 | 0.17 / 0.05 | 0.29 / 0.16 | 0.57 / 0.54 | 0.71 / 0.70 |
| 100 | 5 | 0.01 | 0.04 / 0.00 | 0.48 / 0.01 | 0.91 / 0.23 | 1.00 / 0.96 | 1.00 / 1.00 |
| 100 | 5 | 0.02 | 0.04 / 0.00 | 0.29 / 0.03 | 0.65 / 0.30 | 0.95 / 0.86 | 0.99 / 0.99 |
| 100 | 5 | 0.04 | 0.02 / 0.01 | 0.15 / 0.09 | 0.30 / 0.24 | 0.61 / 0.58 | 0.79 / 0.77 |
| **200** | **5** | 0.01 | 0.02 / 0.00 | 0.66 / 0.01 | 0.98 / 0.24 | 1.00 / 0.99 | 1.00 / 1.00 |
| **200** | **5** | 0.02 | 0.03 / 0.00 | 0.38 / 0.03 | 0.78 / 0.29 | 0.98 / 0.90 | 1.00 / 1.00 |
| **200** | **5** | 0.04 | 0.01 / 0.01 | 0.18 / 0.10 | 0.28 / 0.20 | 0.62 / 0.58 | 0.77 / 0.75 |

Each cell gives P(LB > 0) / P(confirmed). The **bold rows are the recommended design** (224 pairs / level ≈ 200, 5 seeds).

**T_GLOBAL degradation point** (degrading scenario, true onset 900; 200 pairs, 5 seeds, σ_seed 0.02): median 900, 90% range 680–1,101.

**Other estimands (all scenarios):**
- **T_LOCAL breakdown** (two-breakpoint midpoint): median 91–92 vs true 90.5. Unbiased in every scenario.
- **D\* gating:** under Δ = 0, D\* is reported in ≤ 3% of replicates.

## 3. Conclusions for the design

1. **Seeds, not pairs, limit power.** At 3 seeds, doubling pairs per level from 100 to 200 leaves P(LB > 0) at Δ = 0.05 unchanged (0.29 → 0.29). Going from 3 to 5 seeds roughly doubles it (0.29 → 0.65 at σ_seed = 0.02).
2. **Recommendation: 5 paired seeds per primary architecture**, 224 pairs per level (the owner's 200 recommendation).
   - Expected power: P(LB > 0) ≥ 0.95 at Δ = 0.08 if σ_seed ≤ 0.02.
   - At Δ = 0.05 the design is underpowered (0.65), and at σ_seed = 0.04 it is weak throughout.
   - 8 seeds would be needed for 0.8 power at Δ = 0.05 with σ_seed = 0.02. Not simulated here; extrapolated, so only a pointer.
3. **The MES rule** (point ≥ 0.05) has at most about 50% power when the true Δ equals 0.05. That is a property of a point-estimate threshold, not of the sample size. "CONFIRMED" therefore effectively needs a true Δ of about 0.08 or more. Anything less lands in DIRECTIONAL_BUT_SMALL at best. The owner should know this before freezing.
4. **σ_seed must be measured.** The DOE-L Stage 2 / rescue seeds give the first estimate on the learnable regime, if any is found. The seed count should be confirmed then, before the 22-level freeze.

## 4. Simulation run 1 (kept as a record; it changed the analysis plan before any data existed)

Run 1 used the first draft estimators, 1,000 replicates, and was stopped after 9 scenarios. It showed three defects:

| Defect | Cause | Change (SAP v0.2) |
|---|---|---|
| Type I error 0.13–0.14 at Δ = 0 for the distant ΔAUC | a pair-level CI ignores training-seed variance | t interval over per-seed paired estimates (df = S − 1) |
| T_LOCAL breakdown estimated at 135 vs true onset 61 / midpoint 90.5 | a single-breakpoint fit to a plateau → decline → plateau curve | two-breakpoint fit, midpoint crossing |
| "Crossover" found in 38% of null replicates | an ungated sign change of fitted curves | D\* reported only when the distant ΔAUC LB > 0 |

Run 2 (this document) uses the revised estimators: type I error 0.01–0.04, T_LOCAL breakdown unbiased, D\* under null ≤ 3%.

## 5. Not yet covered

- Degradation-point precision for other scenarios: in the JSON.
- Spline / GAM sensitivity: these are the same data, with no extra power question.
- Per-cell power: the 4 cells are descriptive only.

## 6. Simulation V2 and the final seed / pair choice (owner policy after `2892d67`; run once)

**Record.** Code `power_sim_v2.py`, committed with SAP v0.3 and the selection rule **before** it ran (`e7b6dcc`). Results frozen as `POWER_SIMULATION_RESULTS_V2.json`.

**Setup:**
- 2,000 replicates, rng seed 20263301;
- distant region only (the confirmatory estimand), one comparator;
- classification as SAP v0.3, with the seed-direction criterion ⌈2S / 3⌉;
- Δ = 0 was **added** to the owner's grid to check the type I error.

**P(DIRECTIONAL_CONFIRMED)** at Δ = 0.05, between-seed SD 0.02 (the design target):

| seeds \ pairs per level | 100 | 200 | 400 |
|---|---|---|---|
| 5 | 0.69 | 0.76 | 0.79 |
| **6** | 0.80 | **0.87** | 0.90 |
| 8 | 0.94 | 0.97 | 0.98 |
| 10 | 0.98 | 0.99 | 1.00 |

**Type I error** (Δ = 0): 0.019–0.030 in every configuration.

**Mechanical selection** (rule frozen in `power_sim_v2.py`):
- The rule takes the smallest seed count reaching 0.80 at 200 pairs. That is **6 seeds × 200 pairs (power 0.866)**.
- 400 pairs is not chosen: at 200 pairs a seed count already reaches 0.80, and going from 200 to 400 pairs gains less (+0.04 at 5–6 seeds) than adding seeds (5 → 6: +0.11).
- **8 seeds** was the owner's first preference. It was **not** selected, because the rule takes the minimal configuration.

**Final design: 6 paired training seeds per primary architecture, 200 independent latent twin pairs per distance level.** It is fixed from this commit until the DOE's results are seen.

**Other classes and conditions** (200 pairs):

| seeds | true Δ | between-seed SD | DIRECTIONAL_CONFIRMED | PRACTICALLY_RELEVANT | STRONG_PRACTICAL |
|---|---|---|---|---|---|
| 6 | 0.05 | 0.02 | 0.87 | 0.28 | 0.01 |
| 6 | 0.05 | 0.04 | 0.39 | 0.27 | 0.01 |
| 6 | 0.08 | 0.02 | 1.00 | 0.95 | 0.24 |
| 6 | 0.08 | 0.04 | 0.76 | 0.71 | 0.11 |
| 8 | 0.05 | 0.04 | 0.57 | 0.32 | 0.01 |
| 6 | 0.03 | 0.02 | 0.44 | 0.02 | 0.00 |

## 7. Caveats (not silently omitted)

1. **Both comparators.** The power above is for **one** comparator.
   - SAP v0.3 requires the class vs **both** T_GLOBAL and T_GLOBAL_PM.
   - With independent comparisons, joint power would be about 0.87² ≈ 0.75. The two comparisons share the SF2 seeds, so the true joint power lies between 0.75 and 0.87.
   - The frozen selection rule is one-comparator, as the owner specified. This is reported, not used to change the choice.
2. **Between-seed SD 0.04.** At SD ≥ 0.04, 6 seeds give only 0.39 at Δ = 0.05. Per the owner's policy, an observed SD ≥ 0.04 is recorded as **TRAINING_INSTABILITY_SIGNAL** (see `PREREGISTRATION_DRAFT.md` §11), not treated only as a power problem.
3. **Pairs.** Pairs are independent latents. Surface renderings are never added to raise power.

## 8. Joint power vs both comparators (V2b, reporting only; owner after `87466d7`)

**Record.** `power_sim_v2b_joint.py` → `POWER_SIMULATION_RESULTS_V2B_JOINT.json` (2,000 replicates, rng 20263302).

**Model.** SF2's seeds are shared by both comparisons, and T_GLOBAL and T_GLOBAL_PM have equal true AUC.

**Status.** This does **not** revisit the frozen configuration. The 200-pair V2 run stays the design-selection simulation.

DIRECTIONAL_CONFIRMED probability, 6 seeds:

| pairs | true Δ | SD | vs T_GLOBAL | vs T_GLOBAL_PM | joint (both) | PRACTICALLY_RELEVANT joint |
|---|---|---|---|---|---|---|
| 224 | 0 | 0.02 | 0.027 | 0.022 | 0.003 | 0.000 |
| 224 | 0.05 | 0.01 | 0.997 | 1.000 | 0.996 | 0.056 |
| **224** | **0.05** | **0.02** | **0.884** | **0.872** | **0.794** | 0.129 |
| 224 | 0.05 | 0.04 | 0.395 | 0.416 | 0.236 | 0.145 |
| 224 | 0.08 | 0.02 | 0.999 | 1.000 | 0.998 | 0.904 |
| 224 | 0.08 | 0.04 | 0.762 | 0.763 | 0.629 | 0.545 |
| 200 | 0.05 | 0.02 | 0.863 | 0.872 | 0.775 | 0.119 |

**Reading.**
- At the design target, joint power is **0.79**, just below 0.80. This is reported, and neither comparator nor configuration is changed for it.
- Both comparators remain required, and no comparator may be dropped after results.

**Correlation assumption of V2b** (made explicit at the owner's request):
- **Seeds.** Both comparisons use the **same 6 SF2 seeds**, the same SF2 seed shifts e_SF2,k and the same latent difficulties u_i. T_GLOBAL and T_GLOBAL_PM have **independent** seed shifts of equal SD, and equal true AUC.
- **Implied correlation.** Write the per-seed differences as d_TG,k = s_k − t_k and d_PM,k = s_k − p_k. With independent, equal-variance t and p, their correlation is ρ = Var(s) / (Var(s) + Var(t)) ≈ **0.5**. Bernoulli / clipping noise moves this only slightly.
- **Consistency check.** At the design target, the simulated joint power is 0.794. That lies between the independence product 0.884 × 0.872 = 0.771 and the perfect-correlation bound min = 0.872. This is what a moderate positive correlation gives.
- **Real correlation is unknown.** If T_GLOBAL and T_GLOBAL_PM outcomes are positively correlated across seeds (e.g. a common training-order effect), ρ > 0.5 and joint power rises toward 0.87. If PM differs systematically from T_GLOBAL (unequal true AUC), joint power is governed by the weaker comparison.
- **Effect on the design.** None. The frozen configuration is not changed by this.
