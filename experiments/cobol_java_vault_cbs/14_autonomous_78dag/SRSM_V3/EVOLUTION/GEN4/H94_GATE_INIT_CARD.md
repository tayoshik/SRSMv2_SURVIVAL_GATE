# H94 SF2 with far_gate initialised at 0 on MT-SUBJ-v3-DIST-2L D3: card (FROZEN before any H94 training)

**Type.** A training comparison.
- One factor changes: the initial value of `far_gate`. It is a mechanism-setting change of frozen SF2, registered under a new number.
- The result is a screen of the **total effect** of starting training with the far gate open.

**Authority.**
- Claude recommended this run (proposal 1) after H91.
- The owner forwarded a review of it (ChatGPT and Claude, 2026-11-09) and replied "続き".
- The review's integrated conclusion sets the conditions used here:
  - the implementation audit is a precondition: done in H92 (§1 of `H92_GATE_AUDIT_CARD.md`; it found no defect);
  - all 4 seeds run to 24,000, with no futility stop;
  - comparison is paired with H88 by seed and item;
  - pre-fixed branches;
  - a smoke test;
  - claims limited to the total effect.
- Claude reads this as approval of one run of up to 7 hours. **The series' total budget remains the owner's decision.** No further training follows H94 without the owner.

## 1. Design

| Item | Value |
|---|---|
| Arm | frozen SF2 via `ld_h88.py`, unchanged. `ld_h94.py` fills `far_gate` with **0.0** in both layers right after construction (sigmoid 0.5). Nothing else changes. The fill consumes no RNG, so all other initial weights, the data order and the evaluation are identical to H88 |
| Cell, seeds, budget | D3, seeds 6–9, 24,000 updates, H60 λ 1.0, AdamW (lr 3e-4, wd 0), 2 threads, one lane, RSS guard 1,800 MB, `ulimit -v` 6 GB |
| Logging | as H88, plus the far-gate values at each dev evaluation (every 500 updates) |
| Stops | **all 4 seeds run to 24,000**. Only safety stops are allowed: RSS guard, NaN loss, or the 420-min cap. A seed stopped for safety counts as failure in the primary, and as missing in the mechanism summaries |
| Cap | 420 min from the smoke test start, analysis included. Estimate: 4 × 85–96 min training plus about 15 min analysis |

**Smoke test** (inside the cap, about 3 min):
- run `ld_h94.py` with `H94_GATE_INIT=-4`, 500 updates, seed 6, into `RESULTS_H94_SMOKE`;
- the step-500 curve entry must equal H88 s6 step 500 in every logged metric, except wall time and the added gate field;
- if not, stop and report. The smoke outputs are not results and are not reused.

## 2. Measures (`h94_analysis.py`; forward only)

**Items.** Fresh D3 items from `random.Random("MTv3d2l-H94-D3")`: 1,000 far and 500 near. The **same items** are used for H94 and for H88 of the same seed.

**Primary, per seed.** The far pair rate:
- the mean over contexts of (L1-pair success + L2-pair success) / 2, using valid queries H, P1 and P2 (H90 definition);
- one-letter models score about 0 on the pair whose letter they ignore.

The effect is the paired difference **H94 − H88**, with a context-level bootstrap 95 % interval (2,000 resamples).
- **Seed success:** lower bound > δ = 0.05. δ is a convention for the smallest relevant gain, as in H90; it is not derived from past effects.
- **Label `FAR_PAIR_IMPROVED`** if at least 3 of the 4 seeds succeed. Otherwise **`IMPROVEMENT_NOT_DETECTED`**.
- "No effect" is written only for a seed whose whole interval lies inside ± δ (equivalence). Otherwise it is "not detected".

**Secondary** (paired H94 − H88 unless stated; descriptive):
- **far** role-balanced accuracy;
- **near** role-balanced accuracy. Non-inferiority margin 0.05: a seed is non-inferior if the lower bound is > −0.05. Failing non-inferiority is reported as a local–far trade-off. It does **not** void the far observations.
- **far-zero margin**: the mean correct-label margin with the actual gates, and with the far gates forced shut (logit −30), for H94 and for H88. This is the far path's immediate contribution.
- **gate trajectory** from the training log; final gate values;
- **selection and far weight** at the decision position (H91 measures), for H94 at 24,000 and for the seed-rebuilt initial model. The selection does not depend on the gate.

  Band-share change is labelled rise / no change / fall **against the same seed's initial model**. 0.18 is shown for reference only.
- **frozen H85-style far AUC and class** from the training log, H94 versus H88. Descriptive.

## 3. Pre-fixed branches from the audits

| Audit result (known before training) | Use |
|---|---|
| TWO_LETTER = LEARNABLE and acc_H ≥ 0.80 contains no role-sum condition, so a letter-2 model biased toward H can reach acc_H ≥ 0.80 (H + P2 ≤ 1 still holds) | TWO_LETTER and LEARNABLE counts are **descriptive only**, never success criteria |
| H90 established `SF2_NEAR_BOTH_LETTERS` (4 / 4) | the interpretation may include "the local two-letter use is connected to the far path" |

## 4. Pre-registered interpretations (each reads "consistent with")

| Trajectory | Reading |
|---|---|
| Far contribution (far-zero margin gap) grows, the primary improves, near is non-inferior | Starting with the gate open improved far-path use and far two-letter dependence versus H88. The mechanism is not identified; it is not "the closed gate was the cause" |
| The gate closes again before the far contribution grows, and stays closed | Opening the initial gate alone did not keep the far path learnable. Consistent with gate–path co-adaptation; the gate hypothesis is **not** rejected |
| The gate closes and reopens, or the far contribution grows late | Consistent with slow co-adaptation. A longer run would be a new number |
| The gate stays open but selection and far contribution do not change | Opening did not produce learning on the far path. With hard top-k (W30) the selector gets gradient only through selected keys. Fixed-band selection (proposal 2) becomes the candidate |
| The far contribution grows but the primary does not | Far information enters but is not used for two-letter matching |
| Band share falls against init | Read with the absolute-position audit (h_j carries absolute position) |
| Near is inferior | Initial interference or a trade-off, recorded; the far observations are reported separately |

**Claims.**
- Not allowed:
  - "the closed gate was the cause";
  - TWO_LETTER claims;
  - generalization to D5 or to other budgets;
  - any SF2 public-claim, S\*, SF3 or SF4 change.
- Four training seeds make this a screen.
