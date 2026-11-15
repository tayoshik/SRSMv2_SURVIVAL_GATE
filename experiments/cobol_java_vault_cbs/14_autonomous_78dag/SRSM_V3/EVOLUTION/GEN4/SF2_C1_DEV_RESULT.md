# SF2 C1, development result

**Records:**
- card `SF2_C1_CARD.md` and diagnosis card `SF2_C1_DIAG_CARD.md`, frozen in `4879a6c` (RL-059);
- `RESULTS_SF2C1/SF2C1_DEV_EVAL.json`, `eval.log`, `chain.log` and `run.log`.

## Outcome: `PASS_TO_CONFIRM` (k = 1 / 2)

s40 passes `FAR_PASS` and s41 fails it. By the card (§4), the line goes to a confirmation stage on a new card: seeds 50–53 and the unopened confirmation set. The 2 development runs do not count toward confirmation.

## Validity and operations

- Both runs completed 48,000 updates with rc 0 and a `done` line: s40 in 7,465 s (max RSS 900 MB), s41 in 7,322 s (916 MB). No crash and no resume occurred.
- The fail-closed gate passed: the marker was present, the manifest was complete and there was no name collision.
- Manifest sha256:
  - s40 `9278de86…c9bf3b`
  - s41 `e373c529…582474`
- **Resume test PASS:** c1 = r = `7155828a6126ecab`.
- **Determinism DIFF (disclosed):** c1 = `7155828a…` but c2 = `f9cc6de6…`. Two uninterrupted runs with the same seed did not end bit-identical, whereas SF2P had SAME.
  - The card reports this; it does not gate on it.
  - The C1 runs may therefore not be bit-reproducible by retraining.
  - The evaluation itself is deterministic (forward only).
  - Cause not yet identified. Candidates are thread-order effects in the softmax or top-k paths. To be checked before the confirmation card.
- **Time:** chain 08:30 → 13:07, about 4.6 h, inside the 10 h cap. No extension.

## Primary results (`MTv3d2l-SF2C1-dev-eval`, 1,000 far and 500 near; point [95 % LB])

| Seed | Far min_q C_m | Far C_m H / P1 / P2 | Far triple | Far disc H/P1 | Far disc H/P2 | FAR_PASS |
|---|---|---|---|---|---|---|
| **s40** | **0.992 [0.987]** | 0.992 / 0.993 / 0.996 | **0.961 [0.949]** | 0.996 [0.995] | 0.999 [0.998] | **yes** |
| s41 | 0.710 [0.676] | 0.721 / 0.733 / 0.710 | 0.471 [0.441] | 0.927 [0.916] | 0.911 [0.900] | no (min_q and triple fail; disc passes) |

| Seed | Near min_q C_m | Near triple | Near disc | NEAR_COLLAPSE |
|---|---|---|---|---|
| s40 | 0.990 [0.978] | 0.972 | 0.997 / 0.998 | no |
| s41 | 0.980 [0.966] | 0.952 | 0.995 / 0.996 | no |

For comparison: in the SF2 port (RL-057), far min_q was −0.018 to −0.002 in all 6 runs, and the best near min_q was 0.82 ((b)).

**s41 (descriptive).** Two-letter separation exists (both disc ≥ 0.90 at the LB), but C_m is about 0.71 for every query and the triple is 0.47. This is a partial far reader, not a one-letter pattern.

## Diagnostics (descriptive; `SF2_C1_DIAG_CARD.md` §1; cannot change the label)

**Selection and mass at 182** (300 far contexts × 3 queries):

| Seed | Layer | sel_any / sel_both | Mass on queried row | Total far mass |
|---|---|---|---|---|
| s40 | l0 | 0.123 / 0.001 | 0.006 | 0.484 |
| s40 | l1 | 0.627 / 0.410 | **0.394** | 0.911 |
| s41 | l0 | 0.547 / 0.064 | 0.168 | 0.552 |
| s41 | l1 | 0.280 / 0.024 | 0.335 | 0.712 |

- The SF2 port's far mass on the queried row was ≤ 0.025 in all runs. Under C1 it is 0.17–0.39 at the decision layer, and most of the mass at 182 now goes to far keys.
- Selection still counts target tokens only. With the shift, the row's ';' and the target tokens can carry the row, so `sel_both` understates row-level access (token-unit count, as registered).
- The `gate` field in the selection output is the unused far_gate (0.018) and has no meaning under C1.

**Forced selection** (300 far items, own query):

| Seed | Actual | Oracle (9 centre positions) | Sham |
|---|---|---|---|
| s40 | 0.993 | 0.943 | 0.937 |
| s41 | 0.870 | 0.863 | 0.637 |

Forcing 9 positions displaces part of the model's own top-16, and in s40 both forced settings fall below actual. No inference is drawn (registered as descriptive; a negative or null gap says nothing on its own).

**Sealed main loss** (single-batch values, mean of 4 checkpoints):

| Seed | 21–24k | 37–40k | 45–48k |
|---|---|---|---|
| s40 | 0.797 | 0.096 | 0.093 |
| s41 | 0.127 | 0.157 | 0.293 |

- s40 had its onset between 24k and 37k.
- s41 was already low at 24k and is higher at 45–48k. That fits instability or drift after an early partial solution, but single-batch noise is large. Descriptive only.

## Reading and scope

**Reading.** Removing the far gate and the shifted-L1 normalisation (C1), while keeping the (b) shift and the frozen query-independent selector, gave one development seed that meets every far criterion. The other seed reached partial two-letter far reading. This is consistent with the mass limit (§1 of `SF2_STRUCT_AUDIT.md`) having been the binding constraint in the SF2 port.

**Not claimed:**
- confirmation (2 development seeds, k = 1; the confirmation stage decides);
- any mechanism;
- that query-independent selection is solved in general;
- any public SF2 claim (owner-reserved);
- E0-type shortcut audit for C1 (not run; candidate for the confirmation card).

**Next (owner).**
- The confirmation card: seeds 50–53, the unopened set, a pass rule, a budget of 12–16 h, and whether to add the E0 battery.
- A cheap determinism check beforehand.
