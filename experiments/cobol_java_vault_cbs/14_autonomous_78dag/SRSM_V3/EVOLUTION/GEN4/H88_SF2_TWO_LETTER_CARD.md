# H88 frozen SF2 on MT-SUBJ-v3-DIST-2L, two-letter retrieval at 24,000 updates: card (FROZEN before any H88 code or run)

**Trigger.**
- H85 / H86: T_GLOBAL (TG) with H60 ON reaches 0 / 10 TWO_LETTER runs at 24,000 and at 48,000; every learner matches query letter 2 only.
- H87: the one-letter limit matches a near collision of letter 1 in the TG state z.

**Owner decision (2026-11-08).** The owner approved this design, labelled in the conversation "H52 entry", with the card content below (design drafted with ChatGPT, revised with Claude's points 1–4). The owner also allowed proceeding to the main runs without further approval if the speed trial meets the budget rule.

**ID note.** In this repository, H52 is STATE-READOUT (`HYPOTHESIS_BACKLOG.md`: parent SF2 plus a decision-position associative-state read). The approved experiment tests the **frozen SF2 arm without modification**, so it is registered as **H88**. H52 (STATE-READOUT) is not run and stays as it was. Calling this experiment "H52 entry" was Claude's mislabel; it is disclosed to the owner.

**Objective.** An exploratory experiment: does frozen SF2, with H60 ON (λ = 1.0) and 24,000 updates, reach the operational TWO_LETTER criterion on MT-SUBJ-v3-DIST-2L D3?

**Freeze.** Committed before any H88 code or run. Not edited after results; dated addenda only.

## 1. Design

| Item | Value |
|---|---|
| Arm | **SF2 only**, `mt_subj.Net("SF2")`: frozen `SF2Attention` (window 16, top-k 16, query-independent salience ⟨a, h_j⟩·laminar_j, shifted-L1, peak cap η 0.05, signed channel, state channel). d 64, 2 layers, 4 heads. No change to any SF2 setting |
| Seeds | **6, 7, 8, 9**. No reselection, addition or replacement based on results |
| Cell | **D3 only** (primary). Models are trained per cell (D3 training data), so there is no existing procedure to evaluate them on D5. D5 is therefore not run (the owner's condition "only if the same models can be evaluated by the existing procedure" is not met) |
| Everything else | As H85: generator MT-SUBJ-v3-DIST-2L (gate `844e415`); the same training items (`MTv3d2l-train-D3-d<seed>`), order RNG (`MTv3d-order-D3-<seed>`), dev / test / DIAG items; AdamW BASE, batch 16, clip 1.0; H60 aux CE λ = 1.0 (linear head from the final-LayerNorm last-position z to the 30 evidence slots; it does not use attention weights); 24,000 updates; checkpoints every 500 |
| Trainer | `ld_h68.py`, `ld_h85.py` and `mt_subj.py` unchanged. `ld_h88.py` imports `ld_h85` and sets `STEPS` 24,000 and `RESULTS_H88`. It replaces `mt_subj.Net` in memory with a function that builds the `"SF2"` arm when `"TG"` is requested, and asserts that the requested arm is `"TG"`. The same replacement is applied in the analysis |
| Execution | All runs serial, 1 lane (SF2-family memory rule). 2 torch threads, as `ld_h68.py` |
| Control | **H85 TG D3 seeds 6–9** at 24,000 (`RESULTS_H85`), a known existing control paired by seed. Seed 10 is supplementary information only. Not pooled with the earlier 0 / 10 for any test. Not a concurrent randomized comparison |

## 2. Speed trial and budget (frozen rule)

**Compatibility and speed trial (cap 20 min).** Seed 10, D3, 1,000 updates, into a scratch folder. The model is discarded and never analysed for accuracy. It checks:
- the arm built is `SF2Attention` in both blocks;
- the z hook fires with shape [16, 64];
- the main and aux losses are finite;
- gradients are nonzero for the SF2 salience weight and the aux head.

It measures:
- data build time;
- the slower of the two 500-update segments (each includes one dev evaluation);
- checkpoint save time;
- analysis time per run (frozen per-run analysis plus role and ablation measures on the trial model; timing only, values discarded);
- maximum RSS.

**Per-run estimate** = data build + 48 × (slower 500-update segment) + save + analysis per run. This counts the slower segment for every segment.

| Rule | Value |
|---|---|
| Start condition | per-run estimate ≤ **80 min** and max RSS ≤ 1,400 MB |
| If not met | the main runs do not start. No switch to 3 seeds or fewer updates; any change is a new registration |
| Total cap | 20 (trial) + 4 × 80 + 20 (reserve) = **360 min**, counted from the trial start |
| Overrun | the driver stops at 360 min. If any of the 4 runs is incomplete, the branch is **not** determined from the completed runs; it is reported as `INCOMPLETE` |

## 3. Measures

Per run, at 24,000, with the H85 definitions unchanged (`h74_analysis`, `h85_analysis` functions; DIAG, bootstrap and evaluation sets as H85):
- far AUC and LEARNABLE (far AUC ≥ 0.65, bootstrap lower bound > 0.55, max prediction share < 0.90);
- near AUC; localization class and query switch;
- acc_H, acc_P1, acc_P2;
- `KEEP_1`, `KEEP_2`, `NONE` (`random.Random("H85-qablate")`).

**TWO_LETTER** = LEARNABLE and acc_H ≥ 0.80.

**Secondary, only if the per-run estimate leaves room inside 80 min:** the H87 measures (probe acc_q1 / acc_q2, ρ, det Gram, cos, n_exact) on the four SF2 checkpoints. Secondary measures never change the branch.

**Control audit:**
- the H88 training-fingerprint sidecars must equal the H85 sidecars for D3 seeds 6–9;
- dev, test and DIAG item names are as H85;
- environment recorded (Python, torch, threads);
- recorded differences from TG: attention module, parameter count, and the aux-head initialization (the head is created after the model under the same `torch.manual_seed`, so its initial weights differ between arms).

## 4. Branch rules (frozen)

Primary: **K = number of TWO_LETTER runs among the 4 SF2 runs (D3, 24,000).**

| Branch | Rule | Label | Next |
|---|---|---|---|
| S1 | K = 3–4 | `MULTI_SEED_BREAKTHROUGH_OBSERVED` | a confirmation (more seeds, 48,000) is registered separately, settings unchanged |
| S2 | K = 1–2 | `PARTIAL_BREAKTHROUGH_OBSERVED` | compare secondary diagnostics of successes and failures; check reproducibility of the same configuration |
| S3 | K = 0 | `NO_BREAKTHROUGH_AT_24000` | 48,000 updates first; a QSAL comparison registered separately if needed |
| INVALID | `NONE` ≥ 0.40 in any run | `INVALID_ROUTE` | **integrity: stop, audit and return to the owner.** Not counted as failures; any fix is a new registration |
| INCOMPLETE | any run not completed within 360 min | `INCOMPLETE` | report; no branch |

**Claims not allowed:**
- "Breakthrough" refers only to this operational criterion. Even K = 4 is not a statistical superiority over TG: with 4 pairs where only SF2 succeeds, the one-sided sign test gives p = 0.0625.
- K = 0 is "not at 24,000", not "SF2 cannot".
- No attribution to shifted-L1, top-k selection or the state channel.
- No generalization to D5, to 48,000, or to real data.
- No claim that SRSM in general beats Transformers. No S\* claim, no SF2 public-claim change, no SF3 / SF4 promotion.

## 5. Next

Report. A follow-up within the branch table is chosen on the recommendation under the standing permission. A new arm (QSAL, H52 STATE-READOUT) or a budget above about 6 h goes to the owner.
