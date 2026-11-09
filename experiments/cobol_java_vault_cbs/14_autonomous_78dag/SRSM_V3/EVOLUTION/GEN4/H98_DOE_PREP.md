# H98 DOE preparation after H97 (drafts and forward-only checks; nothing approved or started)

**Source.** The owner forwarded the integrated conclusion of the DOE review round (`H97_DOE_design_discussion.md`, 2026-11-09). This file covers its "autonomous" list. Code: `h98_metrics.py`; results: `RESULTS_H98/H98_ANALYSIS.json`; 11 min (23:39–23:50), no training.

**Disclosure.** The review asks that S0 (the branch table) be frozen **before H97 is opened**. That is no longer possible: H97 was opened at 23:20, before the review reached me. Everything below is written knowing H97, H95 and H96, and is labelled **post hoc**. S0 can no longer serve as a blind branch rule for H97. Its use now is only to record which branch the evidence points to.

## 1. Mechanism measures, validated on synthetic models (150 far contexts × 3 queries × 6 verb permutations)

**Definitions.**
- C = consistent match and W = consistent misattribution, as in H97.
- F = (C + W) / n.
- Q = C / (C + W); it is not evaluated if C + W < 10.
- F_r = share of the 6 permutations in which the prediction for query q follows row r.
- Matching contrast **C_m = F_q − max_{r≠q} F_r**. There is also a probability version.
- S_query = log p(label of q's row | q) − mean over q' ≠ q of log p(same label | q'). Its null comes from 5 context shuffles.

| Synthetic model (noise ε = 0 / 0.1 / 0.3) | F | Q | C_m | S_query (ε = 0) |
|---|---|---|---|---|
| ignores verbs | 0 / 0 / 0 | — | 0 / −0.03 / −0.09 | 0.0 |
| correct matcher | 1.00 / 0.66 / 0.28 | 1.00 | 1.00 / 0.87 / 0.66 | 5.0 |
| always reads the H row | 1.00 / 0.62 / 0.22 | 0.33 | −0.33 / −0.31 / −0.26 | 0.0 |
| mixed (matches in 2/3 of contexts, else reads H) | 1.00 / 0.64 / 0.26 | 0.78 | 0.56 / 0.47 / 0.34 | 3.3 |
| context shortcut (reads the lowest centre row) | 1.00 / 0.67 / 0.23 | 0.33 | −0.33 / −0.30 / −0.26 | 0.0 |

**Findings.**
- **C_m separates the classes and is robust to noise.** It is the best primary mechanism response, as the review concluded.
- **F is fragile.** It requires 6 / 6 consistency, so with 30 % prediction noise a perfect matcher falls to F = 0.28, close to the draft threshold F_min = 0.20. **The draft S0 threshold on F would misclassify noisy matchers;** C_m does not have this problem.
- Q is stable under noise. The mixed reader sits at Q = 0.78, just below the draft Q_hi = 0.80.
- **S_query was not challenged here.** The synthetic shortcut used is query-insensitive, so it gives S_query = 0. A query-dependent context shortcut, the review's concern, was not built. S_query stays secondary.

## 2. Existing models (post hoc)

| | far F / C_m / S_query | far with oracle F / C_m | near F / Q / C_m / S_query |
|---|---|---|---|
| SF2 H88 s6–9 | 0 / −0.001 to 0.000 / 0.00 | 0 / −0.013 to −0.004 | 0.52–0.54 / 1.00 / **0.53–0.55** / 2.8–3.5 |
| SF2 H94 s6–9 | 0 / −0.029 to −0.001 / 0.00 | ≤ 0.002 / −0.030 to −0.007 | 0.00–0.50 / — to 1.00 / 0.05–0.53 / 0.03–2.6 |
| TG s6, 8, 9 | 0.30–0.42 / 0.11–0.32 / 0.45–3.9 | — | 0.31–0.46 / 0.67–0.99 / 0.19–0.32 / 0.6–4.1 |
| TG s7 | 0.58 / 0.53 / 5.4 | — | 0.38 / 0.90 / 0.32 / 4.0 |
| TG s10 | 0 / −0.016 / 0.00 | — | 0 / −0.006 / 0.00 |

- **S0 row** (draft thresholds, applied post hoc): row 1 in 8 / 8 SF2 models. That row reads "the oracle does not raise F; unstable dominates" and points to **Oq vs sham₃**, which is also the default branch. The near positive control (H88) passes in 4 / 4.
- **δ_F proposal** (post hoc, from existing controls only):
  - null conditions (SF2 far, 16 model-conditions): |C_m| ≤ 0.03;
  - positive control (H88 near): C_m 0.53–0.55;
  - proposed **δ_F = 0.10**, which is ≥ 3 × the largest null value and about 1/5 of the positive control. It is a convention for the owner to accept or replace.

## 3. Generator and sham audit (20,000 fresh far items)

- Role-wise label marginals are uniform: H 0.335 / 0.334 / 0.331; P1 0.332 / 0.331 / 0.337; P2 0.333 / 0.335 / 0.332; χ² (df 2) ≤ 1.0. The S_query null of 0 for context-free maps therefore holds.
- Sham rows are **not** distance-matched. Their distance from the decision position is 26–182 (mean 103), against 98–122 (mean 110) for centre rows. A matched sham for the next arm must draw from the band slots 10–14 and their neighbours.

## 4. Operating characteristics (analytic)

| p (per-seed success) | ≥ 1 success with 2 / 4 / 6 seeds | 3-of-4 rule passes | all 5 pairs positive | all 6 pairs positive |
|---|---|---|---|---|
| 0.1 | 0.19 / 0.34 / 0.47 | 0.004 | 0.00001 | 0.000001 |
| 0.2 | 0.36 / 0.59 / 0.74 | 0.027 | 0.0003 | 0.00006 |
| 0.3 | 0.51 / 0.76 / 0.88 | 0.084 | 0.002 | 0.0007 |
| 0.5 | 0.75 / 0.94 / 0.98 | 0.31 | 0.031 | 0.016 |
| 0.7 | 0.91 / 0.99 / 1.00 | 0.65 | 0.17 | 0.12 |
| 0.9 | 0.99 / 1.00 / 1.00 | 0.95 | 0.59 | 0.53 |

**95 % upper bound on p after 0 / n successes:** 0.776 for n = 2, 0.527 for n = 4, 0.393 for n = 6.

**Exact one-sided sign-flip test:**
- with 5 pairs the minimum p is 1/32, so H0 is rejected only if all 5 pairs are positive;
- with 6 pairs the minimum p is 1/64, and 2/64 = 0.031 when the single negative pair has the smallest |difference|.

## 5. Records and timing

- **H94 vs H88 pairing.**
  - Same seeds 6–9.
  - Same data order: `random.Random("MTv3d-order-D3-{seed}")` in `ld_h68.py`.
  - The only difference is the gate init, −4 vs 0, via the `ld_h94.py` wrapper (`e631202`) over the frozen `ld_h88.py`.
  - The smoke test reproduced H88 s6 at step 500 exactly.
- **RNG separation for added parameters** (needed by structural arms): not implemented yet. Requirement for any A2 / B2 card:
  - draw the new parameters from a third generator;
  - prove bit-identity of the shared parameters' initial values and of a 500-step run against H88.
- **Measured time per run (H94).**
  - Training alone took 95, 96, 109 and 103 min.
  - Forward analysis took about 3.5 min per seed.
  - 1R therefore spans **1.6–1.9 h**, slightly above the reviews' 1.52–1.80 h. Budget tables should use 1.9 h as the upper bound.
  - On that basis the 7 h plan (4R) has an upper bound of 7.6 h.

## 6. Stage card drafts (outline; owner approval needed for every arm)

**Stage 1, 7-h class: Oq vs sham₃, 2 seeds each.**
- Oq: during training, the **queried** row's verb and target positions (3) are forced into the far top-k within k = 16.
- sham₃: 3 positions of one distance-matched non-centre row in slots 9–15.
- Fixed: gate init −4 (the H88 line); λ 1.0; 24k; checkpoints with optimizer state at 6k, 12k, 18k and 24k.
- Evaluation with and without the oracle.
- **Primary mechanism response:** C_m at far.
- **Existence criterion:** at least one seed meets R2 (far triple LB > T_abs ≥ 1/6), or every seed's paired C_m difference exceeds δ_F with LB > 0.
- **Upper bound:** 4R × 1.9 h = 7.6 h.
- **Assumption to state:** H97 used H94 models (gate init 0); applying its branch to a −4 line is an assumption.

**Stage 2:** one configuration on new seeds with a concurrent sham. The scheme ((i) 4 pairs reproducibility / (ii) 5 pairs / (iii) 6 pairs) and its endpoints (R1, R2, near non-inferiority) are owner choices. Use the section 4 tables.

**All-fail rule:** if Stage 1 meets neither criterion, no further stage runs and the remaining budget is returned.

## 7. Owner decisions

- Total budget and multi-day runs. The 7-h plan's upper bound is 7.6 h.
- Approval of the Oq / sham₃ arms, the forced-position specification, and the sham band.
- Base gate init (−4) and the H97-transfer assumption.
- δ_F (0.10 proposed), T_abs, δ₃, the near margin, the Stage-2 scheme, and 24k vs 48k.
- Replacing F with C_m in S0, given the F fragility in section 1.
- Whether D1 / D5 evaluation items count as a task change.
