# H89 frozen SF2 on MT-SUBJ-v3-DIST-2L at 48,000 updates: card (FROZEN before any H89 code or run)

**Trigger.** H88 (run as H88b, `GEN4/H88_VERDICT.md`, `17c66c8`) gave S3 `NO_BREAKTHROUGH_AT_24000`:
- K = 0 / 4 TWO_LETTER;
- SF2 also NOT_LEARNABLE 0 / 4;
- the H88 card's S3 next step is "48,000 updates first".

**Owner decision (2026-11-09).** The H88 report recommended running the card's next step (SF2, 48,000 updates, 4 seeds, about 12.5 h, 1 lane). The owner replied: "この程度の判断は、自律的に行ってよい。推奨に従う。"

**Objective.** An exploratory experiment: does frozen SF2 with H60 ON reach TWO_LETTER, or at least LEARNABLE, on 2L D3 when the budget is doubled to 48,000 updates?

**Freeze.** Committed before any H89 code or run. Not edited after results; dated addenda only.

## 1. Design

Everything is as H88 (card `dd44629`, addendum `c9a2f7e`), except the update count and the control:

| Item | Value |
|---|---|
| Arm | frozen SF2, built through the H88 in-memory replacement of `mt_subj.Net` (`ld_h88.py` unchanged). No change to any SF2 setting, initialization included |
| Seeds | 6, 7, 8, 9. No reselection, addition or replacement |
| Cell | D3 only |
| Updates | **48,000**, trained from scratch on the same items and order as H85 / H86 / H88, checkpoints every 500. This matches H86 (TG 48,000 from scratch); the H88 24,000 checkpoints are not resumed |
| Data, recipe | as H85: generator gate `844e415`, training items `MTv3d2l-train-D3-d<seed>`, AdamW BASE, batch 16, clip 1.0, H60 aux CE λ = 1.0, 2 threads |
| Trainer | `ld_h89.py` imports `ld_h88` (asserts 24,000 and SF2), then sets `STEPS` 48,000 and `RESULTS_H89`. No frozen file is modified |
| Execution | serial, 1 lane; `ulimit -v` 6 GB; RSS guard 1,800 MB set in memory (as H88b) |
| Control | **H86 TG D3 seeds 6–9 at 48,000** (`RESULTS_H86`), existing, paired by seed; seed 10 supplementary. Also reported: H88 SF2 at 24,000, same seeds. Not pooled for any test |

## 2. Budget

- Expected: training about 2 × 86 = 172 min per run (H88 range 85–96 min, so up to about 192), plus about 16 min analysis per run. Total about 750 min, worst about 830.
- **Cap 900 min** from the first run start, enforced by the driver. If a run is not complete within the cap: `INCOMPLETE`, no branch.
- No speed trial (H88b measurements are the basis; per-update cost does not depend on the update count).

## 3. Measures (unchanged from H88 §3)

Per run at 48,000, with the H85 definitions unchanged:
- far AUC and LEARNABLE (far AUC ≥ 0.65, bootstrap lower bound > 0.55, max prediction share < 0.90);
- near AUC; localization class;
- acc_H, acc_P1, acc_P2;
- `KEEP_1`, `KEEP_2`, `NONE`.

**TWO_LETTER** = LEARNABLE and acc_H ≥ 0.80.

**Data audit:** the training fingerprints equal the H85 sidecars; 0 overlap with dev, test and DIAG.

**Secondary (descriptive, does not change the branch):**
- the number of LEARNABLE SF2 runs;
- the first checkpoint whose far AUC reaches 0.65;
- the `far_gate` and `mix` parameter values at 48,000 (a read of the checkpoint, as done post hoc in H88 and now registered).

The H87 measures are not run.

## 4. Branch rules (frozen)

Primary: **K = number of TWO_LETTER runs among the 4 SF2 runs (D3, 48,000).**

| Branch | Rule | Label | Next |
|---|---|---|---|
| T1 | K = 3–4 | `MULTI_SEED_BREAKTHROUGH_AT_48000` | report; a confirmation (more seeds) is registered separately, settings unchanged |
| T2 | K = 1–2 | `PARTIAL_BREAKTHROUGH_AT_48000` | report; compare successes and failures with the secondary measures |
| T3 | K = 0 | `NO_BREAKTHROUGH_AT_48000` | report. A further budget or any SF2 change (e.g. far-gate initialization) is a mechanism change; QSAL is a new arm. Both go to the owner |
| INVALID | `NONE` ≥ 0.40 in any run | `INVALID_ROUTE` | **integrity: stop, audit and return to the owner.** Not counted |
| INCOMPLETE | any run not complete within 900 min | `INCOMPLETE` | report; no branch |

The secondary LEARNABLE count is reported alongside the branch label but never changes it.

**Claims not allowed:**
- "Breakthrough" refers only to the operational criterion. Even K = 4 is not statistical superiority over TG (4 pairs, one-sided sign test p = 0.0625).
- K = 0 means "not at 48,000", not "SF2 cannot".
- No attribution to shifted-L1, top-k, the far gate or the state channel; the gate values are descriptive.
- No generalization to D5, to other budgets, or to real data.
- No S\* claim, no SF2 public-claim change, no SF3 / SF4 promotion.
