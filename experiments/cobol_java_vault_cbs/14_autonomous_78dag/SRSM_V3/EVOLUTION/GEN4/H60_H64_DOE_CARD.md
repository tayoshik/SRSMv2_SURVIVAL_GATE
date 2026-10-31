# H60 × H64 diagnostic DOE — card and design (PCL-10; FROZEN before implementation and running)

**Trigger.** The positive-control ladder phase 1 gave REPRESENTATION_SIMPLIFICATION_INSUFFICIENT (`1053a7e`): 0 / 8 cells learnable. This card is owner §8: a separate small DOE.

**Freeze.** This card is committed before any H60 / H64 code or run. It is not edited after results; dated addenda only.

**Run authorisation.** The owner's autonomous sequence ends at PCL-10, "design". **This DOE is not run until the owner approves.**

## 1. Hypothesis cards

| Field | H60, auxiliary row-matching supervision | H64, improved optimisation protocol |
|---|---|---|
| Observed weakness | W16: ln 3 plateau in every LD-MT and ladder cell, even N = 4 ATOM | same |
| Causal hypothesis | One 3-class end label gives almost no gradient toward the x ↔ target match. Direct supervision of *which row* holds the evidence bootstraps the matching circuit; the verb read follows. | lr 3e-4, batch 16, no warmup leaves the model on the uniform-predictor plateau. A larger batch with warmup and a higher peak lr escapes it within the same number of updates. |
| Manipulation | **OFF:** main loss only (= phase 1). **ON:** main loss + λ · CE(aux head(z), evidence slot), λ = 1.0. z is the final-position state after the final LayerNorm. The aux head is a separate `Linear(64, 30)`, used in training only, discarded at evaluation. | **BASE** (= phase 1): AdamW 3e-4, betas (0.9, 0.95), batch 16, constant lr. **IMP:** AdamW peak 1e-3, betas (0.9, 0.98), batch 64, linear warmup 500 steps, then cosine decay to 1e-4 at step 12,000. Both: wd 0, clip 1.0. |
| Held fixed | T_GLOBAL (d 64, 2 layers, 4 heads); 12,000 updates; the 131,072-item training set; data seeds; label; oracle; dev-eval; metric; seed 1 | same |
| Expected signature | ON leaves ln 3, and far AUC reaches LEARNABLE at least in L04A | IMP leaves ln 3 at least in L04A |
| Falsifier | ON is NOT_LEARNABLE in both base cells under both optimisation levels | IMP is NOT_LEARNABLE in both base cells under both supervision levels |
| Strongest confound | Aux loss adds gradient magnitude, which acts partly as an lr change. Reported, not controlled. | IMP sees 4× more examples (batch 64) at the same update count. This is part of the protocol by definition, disclosed. |
| Classification | improvement = **SUPERVISION_STRUCTURE_SIGNAL**; never architecture superiority | improvement = **OPTIMIZATION_SIGNAL**; never architecture superiority |

## 2. Design matrix (2 × 2 × 2 base cells; seed 1)

| Base cell | Why chosen | H60 | H64 | Run |
|---|---|---|---|---|
| L04A | the simplest clean cell | OFF | BASE | **reused** phase 1 `LADDER_TG_L04A_s1` (identical recipe, data, seed) |
| L04A | | ON | BASE | new |
| L04A | | OFF | IMP | new |
| L04A | | ON | IMP | new |
| L30C | the original difficulty (v2-like geometry, gate-PASS) | OFF | BASE | **reused** phase 1 `LADDER_TG_L30C_s1` |
| L30C | | ON | BASE | new |
| L30C | | OFF | IMP | new |
| L30C | | ON | IMP | new |

- 6 new runs. Both base cells are already gate-PASS (`9e5572a`); the data is unchanged, so no new gate is needed.
- The aux target is the evidence slot index, which the generator already returns (`rel`).

## 3. Primary and classification (unchanged)

- **Primary:** the same as the ladder. Far AUC of the **main head** on dev-eval at the final checkpoint, with a bootstrap CI (2,000 resamples, seed 20263601).
- **Classes:** LEARNABLE / MARGINAL / NOT_LEARNABLE, with the existing bars (0.65 / LB > 0.55 / share < 0.90; 0.60 / LB > 0.52).
- **Also reported:**
  - near AUC;
  - dev loss;
  - for ON cells, aux evidence-slot accuracy on dev (chance = 1/30 overall).

## 4. Outcomes (mechanical)

**Labels:**

| Label | Rule |
|---|---|
| **SUPERVISION_STRUCTURE_SIGNAL** | some ON cell is LEARNABLE and its matched OFF cell (same base cell and optimisation level) is not |
| **OPTIMIZATION_SIGNAL** | some IMP cell is LEARNABLE and its matched BASE cell (same base cell and supervision level) is not |

- Both labels can apply together.
- If only ON × IMP is LEARNABLE in a base cell, both are recorded with the note **INTERACTION**.
- **POSITIVE_CONTROL_REGIME_FOUND** if any cell is LEARNABLE. Then PCL-09 replication (seeds 2 and 3) runs in the hardest LEARNABLE cell, with this priority:
  1. L30C over L04A;
  2. then BASE over IMP;
  3. then OFF over ON.
- **H60_H64_ALL_UNLEARNABLE** if no cell is LEARNABLE → owner (stop condition). H65 / H66 / H67 / H62 are proposed then, H62 last.

## 5. Implementation plan (after the freeze)

- New file `GEN4/ld_h6064.py`, derived from `ld_ladder.py`.
- It asserts gate PASS and the unchanged generator hash.
- The aux head reads z through a forward hook on `Net.nf`. **`GEN3/mt_subj.py` is not modified** (sha256 `c5e17555…` checked at start).
- Refuses to overwrite.
- Outputs: `GEN4/RESULTS_H6064/H6064_<cell>_<ON|OFF>_<BASE|IMP>_s1.json` (+ `.pt` sha256, dev logits).

## 6. Compute

| Runs | Estimated time |
|---|---|
| BASE runs | ≈ 10 min each |
| IMP runs (batch 64) | ≈ 25–30 min each (estimate) |
| total | ≈ 2–2.5 h; one lane; < 1.5 GB |

This is of the same order as ladder phase 1. It is not a large compute expansion.
