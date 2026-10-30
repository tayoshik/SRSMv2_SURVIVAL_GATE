# DOE-22LEVEL — Statistical analysis plan (DRAFT v0.3)

v0.2 revised the estimators after simulation run 1 (`POWER_SIMULATION.md` §4), before any data existed. v0.3 adds the owner's classification policy (statistical confirmation separated from practical relevance).

## 1. Unit, score and response

- **Score per item:** s = 1 − (1 − p_yes) · p_open|not-yes (DOE-L / N2 definition).
- **Pair outcome:** for each latent twin pair i, model m and seed k, w_imk = 1[s(present) > s(missing)] + ½ · 1[tie].
- **Pair-AUC:** the mean of w over pairs.
- **Covariate:** x = the realised token distance of the decisive element. The 22 nominal levels are used only for the design and for plots.
- **Independent unit:** the latent twin pair. Renderings never count as samples. The same latents are evaluated by every model and seed (paired design).

## 2. Pre-analysis integrity (blocking)

1. The audits A–C are READY (`GENERATOR_AUDIT_PLAN.md`).
2. **Learnability Gate** (`PREREGISTRATION_DRAFT.md` §7) for every primary architecture × seed.
3. **Constant-output check:** no primary checkpoint has ≥ 90% of TEST predictions in one class. Otherwise **BLOCKED_INVALID**, with no capability analysis (as N2 C-S0).
4. Every planned checkpoint is present. A failed seed is reported, never dropped.

## 3. Primary analysis — Model × distance-response curve (segmented regression)

**Fitting:**
- Curves are fitted per model, on seed-averaged pair outcomes.
- The method is least squares on pair outcomes with continuous piecewise-linear terms in x.
- Breakpoints are found by grid search over x ∈ [30, 1390] in steps of 10.

| # | Estimand | Definition |
|---|---|---|
| 1 | **T_LOCAL breakdown distance** | two-breakpoint fit (plateau → decline → plateau); the distance at which the fitted curve crosses the midpoint between the fitted value at x = 20 and the fitted value at x = 1400 |
| 2 | **T_GLOBAL degradation point** | breakpoint ψ of a one-breakpoint fit, reported as a degradation point only if the slope change is negative with its bootstrap 95% CI below 0; otherwise **NO_DEGRADATION_DETECTED within [20, 1400]** |
| 3 | **SF2 degradation slope** | slope after ψ of SF2's one-breakpoint fit, per 100 positions; the whole-range linear slope is reported alongside |
| 4 | **Crossover D\*** | the smallest x from which fitted AUC_SF2(x) − AUC_T_GLOBAL(x) > 0 for every larger x up to 1400; **reported only if estimand 5 has LB > 0**; otherwise NO_CROSSOVER_SUPPORTED; never extrapolated beyond 1400 |
| 5 | **Distant-region average ΔAUC** | mean over the 9 levels with nominal d ≥ 1000 of AUC_SF2 − AUC_comparator, for comparator = T_GLOBAL and T_GLOBAL_PM separately |

**Inference for estimands 1–4:**
- hierarchical bootstrap: 2,000 resamples, seed 20263400;
- each resample draws seeds with replacement within each model, then latent pairs with replacement;
- the **same latent indices are drawn for every model**, to keep the pairing;
- 95% percentile CI.

**Inference for estimand 5:**
- one paired estimate per seed index k: SF2 seed k vs comparator seed k (common seed values);
- 95% t interval over the S seeds (df = S − 1);
- this carries the training-seed variance, which simulation run 1 showed a pair-level CI omits.

**Decision for estimand 5** (v0.3, owner policy after `2892d67`):
- Statistical confirmation and practical relevance are separated.
- The MES stays at ΔAUC = 0.05 and is not lowered for power.
- This is the only confirmatory claim. Each class must hold vs **both** T_GLOBAL and T_GLOBAL_PM (intersection-union, no alpha split).

**Seed-direction consistency criterion** (defined here, frozen before the V2 simulation): at least ⌈2S / 3⌉ of the S per-seed paired estimates d_k are > 0. That is 4 / 5, 4 / 6, 6 / 8 and 7 / 10.

| Class | Requires |
|---|---|
| **DIRECTIONAL_CONFIRMED** | hierarchical (per-seed t interval, df = S − 1) 95% CI LB > 0 **and** the seed-direction consistency criterion |
| **DIRECTIONAL_BELOW_MES** | DIRECTIONAL_CONFIRMED **and** pooled point estimate < 0.05 |
| **PRACTICALLY_RELEVANT** | DIRECTIONAL_CONFIRMED **and** pooled point estimate ≥ 0.05 |
| **STRONG_PRACTICAL_CONFIRMATION** | pooled CI LB > 0.05 (and the seed-direction consistency criterion) |
| **COMPARATOR_ADVANTAGE** | UB < 0 vs either comparator (reported as such) |
| **NOT_CONFIRMED** | otherwise |

**Estimand 2 wording.** It is **D_T**, the T_GLOBAL degradation / change-point distance, always reported with its 95% interval. It is never stated as "Transformer fails at X". In simulation run 2, the 90% range was 680–1,101 for a true onset of 900.

## 4. Sensitivity analyses (reported next to the primary, never replacing it)

1. **Restricted cubic spline:**
   - 5 knots fixed now at x = 40, 240, 700, 1100, 1300;
   - estimands 1–5 re-derived from the spline curves with the same bootstrap.
2. **GAM:**
   - penalised cubic B-spline, 20 basis functions, second-difference penalty;
   - the smoothing parameter is chosen by GCV;
   - implemented in numpy and frozen with the analysis code.
3. **Nominal-level covariate:** the nominal level in place of the realised token distance.
4. **Per-cell curves** (hard distractor × density): estimand 5 and the curves are reported within each of the 4 cells. These are descriptive, with no claim.

**Disagreement.** If a sensitivity analysis disagrees with the primary on the class of estimand 5 or on the existence of D*, the disagreement is reported. The primary class stands, flagged **MODEL_DEPENDENT**.

## 5. What is not done

- No per-level significance tests across the 22 levels.
- No level added, dropped or merged.
- No knot or grid change after data.
- No TEST-based protocol choice.
- No FAM5.

## 6. Outputs

- `PRIMARY_RESULTS.json`, written once after the analysis freeze: curves, estimands 1–5 with CIs, classes;
- `SENSITIVITY_RESULTS.json`;
- figures of the curves with bootstrap bands per model.
