# SF2 C1 closing audit: result

**Card.** `SF2_C1_CLOSE_AUDIT_CARD.md` (frozen `b1e42f8`, RL-063).

**Output.** `RESULTS_SF2C1_CONF/SF2C1_CLOSE_AUDIT.json` and `close_audit.log`. Time 1,929 s (cap 4 h). torch 2.14.0+cpu, 2 threads.

**Deviation (disclosed).** Attempt 1 stopped before any computation and wrote no output. The cause was a wrong relative path to `SF2/srsm_sf2_c1.py` in the sha256 record. The path was fixed in `00df4d2`, a one-line change, and the audit was rerun. The attempt-1 log is kept as `close_audit_attempt1_pathfail.log`.

**Status of what was found.**
- **RL-062 is unchanged** (`NOT_CONFIRMED`) and the line stays closed.
- **The reopen criterion is not met.** No defect common to s50–53 that deviates from the frozen specification was found.
- **Wording for s40 is kept** (s40 passes E0).

## A1. Re-evaluation and environment

- The confirmation far primary re-evaluated for s50–53 is **identical** to `SF2C1_CONFIRM_EVAL.json`, compared as the full far block. Evaluation is deterministic.
- sha256 of the frozen code and of all 6 models are recorded in the JSON.

## A2. Metric definitions (code reading: `l1_confirm_eval_a.py`, `l1_harness.py`, `h98_metrics.py`)

- **Bootstrap unit:** the context.
  - Each resample draws contexts with replacement.
  - The 3 queries × 6 verb permutations of a context stay together, so correlated permutations are not counted as independent.
  - min_q is taken inside each resample.
- **C_m (per context, query):** cnt_q / 6 − max over the other roles of cnt_o / 6.
  - **min_q:** the minimum over queries of the mean C_m.
- **Triple:** a context counts only if all 3 queries × 6 permutations are answered with the queried row's verb (18 / 18).
- **disc H/P:** cnt_q / (cnt_q + cnt_o), pooled. It comes from the same predictions as C_m.
- **The s51 gap (C_m 0.83 vs triple 0.57) follows from these definitions.** About 92 % of single cases are correct, but only 57 % of contexts get all 18 right.

## A3. Generator placement and E0 on development models

**Placement (1,000 far items each, confirmation and dev).**
- H, P1 and P2 are always all inside the D3 band (slots 10–14): 1,000 / 1,000 in both sets.
- Each role's rank within the band is uniform. Confirmation counts: H 328 / 338 / 334, P1 345 / 335 / 320, P2 327 / 327 / 346.
- **Position alone therefore cannot tell H from P1 / P2.** The "H fixed in the centre" shortcut raised in the external discussion does not exist in this generator.

**E0 (frozen `E.TH`).**

| Model | Far | Near |
|---|---|---|
| s40 | **E0_PASS** (T1–T5 all pass) | E0_PASS |
| s41 | fail: T4a and T4b (one-letter decoys) | E0_PASS |

**Wording consequence (card §1).** 「開発 seed 40 で遠方照合に到達し得た」 is **kept**. It is still a development result and says nothing about reproducibility.

## A4. Far correctness breakdown (share of single cases correct; own primary far set)

| Model | by query H / P1 / P2 | by permutation (range) | by slot 10 / 11 / 12 / 13 / 14 | All 18 correct |
|---|---|---|---|---|
| s40 | 0.996 / 0.996 / 0.998 | 0.995–0.997 | 0.996 / 0.999 / 0.997 / 0.992 / 0.999 | 0.961 |
| s41 | 0.854 / 0.859 / 0.848 | 0.846–0.856 | **0.62** / 0.97 / 0.98 / 0.94 / **0.73** | 0.471 |
| s50 | 0.70 / 0.78 / 0.67 | 0.70–0.73 | 0.84 / **0.49** / 0.69 / 0.91 / 0.64 | 0.192 |
| s51 | 0.904 / 0.930 / 0.935 | 0.918–0.927 | 0.98 / 0.98 / 0.94 / 0.90 / **0.81** | 0.565 |
| s52 | 0.48 / 0.47 / 0.73 | 0.55–0.57 | 0.34 / 0.45 / 0.87 / 0.32 / 0.80 | 0.000 |
| s53 | 0.334 / 0.331 / 0.331 | 0.32–0.34 | 0.32–0.35 | 0.000 |

**Reading (descriptive).**
- **No order dependence.** In every model, accuracy is flat across the 6 permutations. The external hypothesis "s51 depends on the order of the verbs" is not supported.
- **The partial runs depend on slot position.**
  - s41 drops at the band edges (slots 10 and 14).
  - s51 drops toward slot 14.
  - s50 and s52 have uneven, run-specific slot profiles.
- These profiles are consistent with a shared, query-independent top-16 that covers only part of the 30-token band. That is an inference from the profiles; selection per slot was not measured.
- **s53 sits at chance (1/3) everywhere.** It never learned the far route.

## A5. Selection and mass at 182 (diagnostic items; sel_any / mass on the queried row, per layer)

| Model | Outcome | Step 0 l0, l1 | 48k far l0, l1 | Total far mass l1 (far ctx / near ctx) |
|---|---|---|---|---|
| s40 | pass | 0.22, 0.06 | 0.12 / 0.006, **0.63 / 0.39** | 0.91 / 0.64 |
| s41 | partial | 0.17, 0.07 | 0.55 / 0.17, 0.28 / 0.34 | 0.71 / 0.52 |
| s50 | partial | 0.13, 0.22 | 0.35 / 0.14, 0.66 / 0.15 | 0.62 / 0.28 |
| s51 | partial | 0.14, 0.14 | 0.78 / 0.13, 0.65 / 0.33 | 0.59 / 0.47 |
| s52 | none | 0.15, 0.14 | 0.52 / 0.09, 0.15 / 0.02 | 0.76 / 0.47 |
| s53 | none (+ near collapse) | **0.28, 0.27** | 0.16 / 0.05, **0.06 / 0.00** | 0.37 / 0.39 |

**Reading (descriptive, n = 6).**
- **Step-0 inclusion does not predict the outcome.**
  - s53 had the highest step-0 inclusion and failed.
  - s40 had the lowest at layer 1 (0.06) and passed.
  - The external "initial-inclusion lottery" account is **not supported** in this simple form. Order and trajectory effects remain possible, but they cannot be separated without training.
- **In the failed runs, layer 1 shows no selection or mass on the queried row** (s52 0.15 / 0.02, s53 0.06 / 0.00).
- **s53 near collapse:** far mass in near contexts is 0.39 at layer 1. That is within the range of the passing and partial runs (0.28–0.64). So "far keys steal local mass" is **not supported** as the s53-specific cause. s53 rather did not learn either route (see A7).

## A6. Main vs λ·aux gradient (aux / main norm ratio, cosine)

| Model | Step 0 (salience ratio, cos; layer 1) | 48k |
|---|---|---|
| s40 | 2.6, −0.55 | ratios ≈ 0.8–3.5; cos +0.22 to +0.81 |
| s41 | 1.0, +0.36 | ratios ≈ 0.5–0.8; cos +0.75 to +0.92 |
| s50 | **11.6**, +0.14 | ratios ≈ 0.8–1.1; cos +0.65 to +0.83 |
| s51 | 1.5, +0.17 | ratios ≈ 0.7–1.1; cos +0.5 to +0.96 |
| s52 | 1.9, −0.31 | ratios 1.3–3.0; cos +0.14 to +0.45 |
| s53 | 2.5, +0.42 | ratios 1.0–4.8; cos **−0.30** (l0 salience) to +0.47 |

**Reading (descriptive).**
- **At step 0:** aux is 1–12 × main, and the two are near-orthogonal or opposed in every run, including s40.
- **At 48k:** the passing and partial runs are aligned (cos ≈ +0.5 to +0.96, ratios ≈ 1). The two non-learning runs stay aux-dominant with weak or negative alignment.
- **This is consistent with "main and aux align once the far route forms".** It does not show that aux caused the failure.

## A7. Sealed loss (main; window means)

| Model | 1–5k | 9–12k | 21–24k | 37–40k | 45–48k |
|---|---|---|---|---|---|
| s40 | 1.11 | 1.09 | 0.80 | 0.10 | 0.09 |
| s41 | 1.10 | 0.39 | 0.13 | 0.16 | 0.29 |
| s50 | 1.12 | 1.06 | 0.53 | 0.65 | 0.41 |
| s51 | 1.09 | 1.10 | 0.72 | 0.04 | 0.12 |
| s52 | 1.09 | 1.08 | 0.51 | 0.49 | 0.62 |
| s53 | 1.10 | 1.10 | 1.05 | 0.69 | 0.79 |

**Reading.**
- **Loss drop times.** Passing and partial runs drop their loss between 21k and 40k. s53 drops late and only partly.
- **s50** is the only run whose loss is still clearly lower at the end than at 37–40k.
- **Whether longer training would help is not decided here** (card: no move to training). The losses are noisy single-batch means.
- **Inclusion over training is unknown.** There are no intermediate checkpoints.

## Effect on the record

1. **RL-062 and the closed line are unchanged.** The reopen criterion is not met: evaluation is deterministic (A1), the metrics are as specified (A2), and no common defect was found.
2. **The s40 wording is kept.** In the position statement, the bracket becomes: 「成功した開発 run（s40）は E0 近道監査（行移動・問い入れ替え・行並べ替え・片文字デコイ・証拠除去）に合格した」.
3. **External hypotheses, after the audit:**

| Hypothesis | Outcome |
|---|---|
| Position shortcut (H fixed in the centre) | Absent by construction |
| s51 order dependence | Not supported (slot-position dependence instead) |
| Initial-inclusion lottery (simple form) | Not supported |
| s53 local-mass theft | Not supported |
| Aux misalignment early, alignment after route formation | Consistent |

4. **Still open (owner-reserved, needs training):** determinism of retraining, the effect of training length, and the cause of the run-to-run divergence.
