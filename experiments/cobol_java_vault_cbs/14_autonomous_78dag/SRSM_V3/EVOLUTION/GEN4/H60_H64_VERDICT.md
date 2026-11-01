# H60 × H64 diagnostic DOE: frozen verdict

**Date:** 2026-11-01.

**Provenance:**
- card `a1c6a46`; owner approval 2026-11-01; trainer `c3d921a`;
- outputs `GEN4/RESULTS_H6064/` (`.pt` sha256 in `PT_SHA256.json`);
- OFF × BASE cells reused from phase 1 (`1053a7e`).

**Runs:** all 6 new runs exited 0. No run was added after results.

## Verdict: **H60_H64_DIAGNOSTICS_INSUFFICIENT** (owner Case F; 0 / 8 LEARNABLE, 0 / 8 MARGINAL on the frozen primary)

| Cell | H60 | H64 | final far AUC [95% CI] | near AUC | dev loss | far share | best far AUC at any checkpoint | dev aux slot acc | Class |
|---|---|---|---|---|---|---|---|---|---|
| L04A | OFF | BASE (phase 1) | 0.472 [0.447, 0.498] | 0.518 | 1.099 | 0.74 | 0.494 | — | NOT_LEARNABLE |
| L04A | ON | BASE | 0.486 [0.460, 0.512] | 0.504 | 1.104 | 0.60 | 0.510 | 0.409 | NOT_LEARNABLE |
| L04A | OFF | IMP | 0.501 [0.475, 0.527] | 0.507 | 1.103 | 0.40 | 0.503 | — | NOT_LEARNABLE |
| L04A | ON | IMP | 0.503 [0.476, 0.528] | 0.522 | 1.099 | 0.39 | 0.518 | 0.676 | NOT_LEARNABLE |
| L30C | OFF | BASE (phase 1) | 0.506 [0.479, 0.532] | 0.517 | 1.098 | 1.00 | 0.525 | — | NOT_LEARNABLE |
| L30C | ON | BASE | 0.526 [0.499, 0.553] | **0.998** | 0.609 | 0.64 | 0.547 | 0.548 | NOT_LEARNABLE |
| L30C | OFF | IMP | 0.505 [0.478, 0.532] | 0.510 | 1.099 | 0.62 | 0.519 | — | NOT_LEARNABLE |
| L30C | ON | IMP | 0.506 [0.480, 0.532] | **1.000** | 0.595 | 0.42 | 0.525 | 0.863 | NOT_LEARNABLE |

**Trajectories:** every run's curve (eval every 500 steps, including train / main / aux loss and lr) is in its JSON. Selected trajectories, every 1,500 steps:
- **L30C ON BASE**, near AUC: 0.52, 0.52, 0.52, 0.52, 0.53, **0.81, 1.00, 1.00**. Dev loss 1.107 → 0.635; the plateau breaks at about 8,000–9,500 steps.
- **L30C ON IMP**, near AUC: 0.52, **0.98, 1.00**, then 1.00. Dev loss 1.104 → 0.720 by step 2,000.
- **Every other run:** near and far stay within 0.47–0.54 throughout, and dev loss stays at ≈ 1.10.

## Mechanical outcome

- No cell is LEARNABLE on the frozen primary (far AUC).
- SUPERVISION_STRUCTURE_SIGNAL / OPTIMIZATION_SIGNAL / INTERACTION are **not** assigned. Those labels require a LEARNABLE cell.
- Case F → **H60_H64_DIAGNOSTICS_INSUFFICIENT** → owner stop.

**H60 falsifier (card):** "ON is NOT_LEARNABLE in both base cells under both optimisation levels" → fires. **H60 is FALSIFIED on the frozen primary.**

**H64 falsifier (card):** "IMP is NOT_LEARNABLE in both base cells under both supervision levels" → fires. **H64 is FALSIFIED on the frozen primary.**

**H64 caveat (owner), recorded as required:** *The IMP condition is a bundled training-protocol intervention and does not isolate optimizer hyperparameters from increased sample exposure.*

## Secondary observation: not a primary result, does not change any class

**Observation NEAR-ONLY (H60 ON, L30C).** With auxiliary evidence-slot supervision, T_GLOBAL leaves the ln 3 plateau on L30C and solves **near** items almost perfectly (near AUC 0.998 under BASE, 1.000 under IMP). **Far** items stay at chance (0.506–0.526).

**Supporting details:**
- **Dev loss ≈ 0.60.** That is consistent with near solved and far at ln 3: (≈ 0 + 1.099) / 2 ≈ 0.55.
- **IMP timing:** IMP brings the break forward, to about step 1,500–2,000 vs about 8,000–9,500 under BASE.
- **L04A:** the same supervision does **not** break the plateau there (near 0.50–0.52), even though aux slot accuracy rises (0.41 / 0.68).
- **Interpretation, bounded (owner §3):** consistent with supervision helping a retrieval path form for short distances (≤ 36 tokens). It does **not** show that an induction-head circuit or a query-matching mechanism formed. Near is not the primary endpoint, and the observation is not used for any class or claim.
- **Not analysed** (post-hoc, so proposed to the owner rather than run):
  - aux accuracy split by band;
  - whether far evidence rows are located but not read.

## Disclosures

**Compute.** The IMP runs took 46–48 min each, against the card's estimate of 25–30 min. The whole DOE took about 3.6 h, against 2–2.5 h. The design was unchanged and no run was added.

**Implementation check (`c3d921a`).** OFF × BASE through the new trainer reproduced the phase-1 L04A curve bit-identically at steps 500 and 1,000.

## Next (owner Case F)

- Freeze, then stop and report to the owner.
- The owner's next-priority diagnostic is **H65 (causal-order / one-hop positive control)**: a new generator version, §38 gate, invariant tests, designed only after the causal information flow is written out.
- H67 and H62 stay deferred.

## Addendum (owner decision 2026-11-01): primary accepted, secondary label assigned

- The primary verdict `H60_H64_DIAGNOSTICS_INSUFFICIENT` and the H60 / H64 primary falsifications are accepted and unchanged.
- The observation above is saved as the secondary exploratory observation **`NEAR_ONLY_LEARNING_SIGNAL`** (L30C × H60 ON: near AUC ≈ 0.998–1.000; far AUC ≈ chance; loss plateau broken; IMP accelerates onset but does not solve far retrieval). It does not change the primary verdict.
- The owner approved H69 next, as EXPLORATORY_POST_HOC_DIAGNOSTIC (`GEN4/H69_ANALYSIS_PLAN.md`).
