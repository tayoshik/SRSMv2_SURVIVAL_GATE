# Experiment B pre-registration DRAFT: (a+b) as a successor line to SF2/D3

**Status: DRAFT, not frozen, not approved. Not recommended now** (see `OWNER_DECISION_MEMO_JA.md`).

**Scope rules:**
- SF2 lines are owner-reserved.
- SF2/D3 is closed. Under `SF2_D3_CLOSURE_RECORD.md` §9, no result of this experiment reopens it or changes RL-057/060/062/064.
- If approved, this is a **new successor line** with its own stage 0.

## B0: stage 0 (no training; needed before any B card can be frozen)

**1. Code.** A new file defines `SF2QSelShift`, combining `SF2QSel` (a) and `SF2Shift` (b) by class reassignment. `srsm_sf2_attention.py`, `srsm_sf2_port.py` and `srsm_sf2_c1.py` are not edited.

The definition is exactly the union of the two frozen definitions:
- q, k and v are computed from h_t + W_prev·h_{t−1};
- salience and the selector key V·h_j read the **unshifted** h (card decision 4, kept);
- the selector query is U·[h_t; h_{t−1}];
- separate normalisation, with ρ = σ(far_gate) and init −4.

**2. Implementation checks:**
- frozen tensors and the head are bit-identical to B at init for the same seed;
- with all switches off, the output and selection equal B;
- with only the shift on, they equal (b);
- with only qsel/sepnorm on, they equal (a);
- the gradient reaches W_prev and U at init;
- causality holds with non-zero added parameters;
- parameter count = 146,929 + 6,144 + 8,192 = 161,265 (to be confirmed by the check).

**3. Timing.** 30 steps at 2 threads gives s/step, a 48k estimate and RSS. No B1 budget can be fixed before this measurement.

## B1: development (training; owner-reserved)

**Question.** Does combining query-conditioned selection (a) with the in-attention shift (b) bring SF2 far two-letter matching on 2L D3 at 48k, where each alone did not?

**Arms and seeds.**
- Only `(a+b)`, on development seeds **40 and 41**.
- Same data, order and frozen-parameter init as the existing B / (a) / (b) runs of RL-057, so those 6 runs serve as the paired references without re-running.
- Caveat: SF2 C1 development showed run-to-run nondeterminism (RL-060). Pairing is therefore by construction, not bit-exact.

**Training.** Exactly the RL-056 recipe: 48,000 updates, λ 1.0, AdamW 3e-4 (0.9, 0.95), wd 0, bs 16, clip 1.0, 2 threads.

**Evaluation set.**
- New RNG `MTv3d2l-ABdev-eval`: 1,000 far, 500 near.
- The RL-057 runs are re-evaluated on the same new set, as reference only.
- Their recorded labels are unchanged.

**Primary metric (one).**
- Far min_q C_m, 95 % bootstrap LB, at 48k.
- `TWO_LETTER_B` iff LB ≥ 0.80.
- FAR_PASS is not used; it is retired by §11 of the closure record.

**Labels (fixed).**

| k of 2 | Label | Next |
|---|---|---|
| 0 | `AB_NONE` | Close the (a+b) successor line, with the sentence: 「(a)+(b) は 48k・開発 seed 40/41 で遠方の 2 文字照合に届かなかった。SF2/D3 の closure は変わらない」 |
| ≥ 1 | `AB_PASS_TO_CONFIRM` | A separate confirmation card: 4 new seeds and an unopened set. Owner budget |

**Mandatory mechanism measures** (secondary; they do not change the label):
- far mass on the queried row at position 182, per layer;
- both-token selection rate;
- gate σ.

Pre-stated prediction from the existing records: far mass on the queried row ≤ 0.025 and both-token selection ≤ 0.02, as in (a). If this prediction holds and the label is `AB_NONE`, the reading is "the mass limit binds regardless of selection". If the label is `AB_PASS_TO_CONFIRM` while far mass is ≤ 0.025, the measure or the reading is inconsistent, and this is reported as such.

**Stop conditions.**
- Resume test on `(a+b)`, seed 99, 2,000 updates (RL-056 corrected design).
- Invalid run: one restart; a second stops the chain.
- RSS guard 1,400 MB. RL-056 measured 1,182 MB per run, close to the guard; if B0 timing shows more than 1,300 MB, stop and report.
- Watcher rule as before.
- No reruns because of a result.

**Budget (1 lane).**
- (a) measured 0.302 s/step, ≈ 4.02 h per 48k run. (a+b) is at least that, but it has not been measured.
- 2 runs ≥ 8.0 h, plus resume ≈ 0.6 h and evaluation ≈ 0.5 h. **That is ≥ 9 h, over the 6 h guide.**
- 2 lanes: ≈ 5 h, but 2 × ≈ 1.2 GB with the docker services on the 7.8 GB WSL; this needs the owner to lift the one-lane rule.

**Claims.**
- `AB_NONE` means "this combination at this budget did not reach". It is not "query-dependent selection cannot".
- Nothing about SF2/D3, which stays closed.
