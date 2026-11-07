# H83 H60 OFF control on the H81 regime: card (FROZEN before any H83 run)

**Trigger.**
- H81 `85344e8` gave C1 `FRESH_SEED_CONFIRMED_D3`, with H60 ON throughout.
- H82 `ba9e65c` gave T2: D5 s8 was a late transition, and D3 s6 is a stable partial learner, audited separately in H84.
- Owner, 2026-11-07: Claude may choose the recommended step, which is H84 and then H83.

H83 does not depend on the H84 result.

**Objective.** Determine whether the far-learnable result at 24,000 updates on D3 (and D5) needs the H60 auxiliary slot loss, with everything else paired to H81.

**Freeze.** Committed before any H83 run. Not edited after results; dated addenda only.

## 1. Design

| Item | Value |
|---|---|
| Runs | 10: D3, D5 × seeds 6, 7, 8, 9, 10 |
| Only change | **H60 OFF: λ = 0** (H81: λ = 1.0) |
| Budget | 24,000 updates, as H81 |
| Paired with H81 | the same fresh training items (`MTv3d-train-<cell>-H81-d<seed>`), the same `torch.manual_seed(seed)` initialisation, the same batch order; BASE, T_GLOBAL |
| Trainer | `ld_h68.py` code, unchanged, through `ld_h81.py` unchanged; `ld_h83.py` sets only `LAMBDA = 0.0` and the results folder |
| Evaluation | dev, DIAG and query-shuffle seed unchanged |

**How OFF is implemented.** The trainer computes `main + λ · aux`. With λ = 0, the aux term adds exact zeros to every gradient, so the network trains on the main loss only. The aux head stays at its initial weights and is not used for any measurement.

`ld_h68.py` hard-codes `"h60": "ON"` in its result json, and that field is wrong for H83. `ld_h83.py` writes a sidecar `H83_<cell>_s<seed>_h60.json` recording λ = 0, and the analysis asserts it. This is disclosed, not fixed in `ld_h68.py`.

**Run failure rule.** As H81. No budget extension.

## 2. Measurements (per run, at update 24,000)

**Primary (main head only, defined exactly as before):**
- target-band AUC and CI, frozen class, near AUC;
- per cell: `k / 5`, values, mean, SD, median, min, max, seed bootstrap CI.

**Secondary, main head:** query-switch main accuracy on DIAG, as in H81. It does not use the aux head.

**Secondary, probe localization (new definition, frozen here).** The aux head is untrained in OFF runs, so localization is measured with a linear probe on the frozen final-position state z:
- fit items: 20,000 from `MTv3d-probefit-<cell>`, all items; target = evidence slot;
- probe: `Linear(64, 30)` under `torch.manual_seed(0)`, trained by one full-batch L-BFGS call (`lr = 1`, `max_iter = 300`, `history_size = 20`, strong-Wolfe line search) on cross-entropy + 1e-4 · ‖W‖²;
- then a, b, Δ, s and the localization class are computed exactly as in `h74_analysis.analyse`, with the probe in place of the aux head;
- probe top-1 accuracy on its fit items is reported.

**The same probe procedure is applied to the 10 paired H81 ON checkpoints**, so ON and OFF are compared on the same measure. The aux-head localization classes of H81 stay as frozen; the probe classes are a separate measure.

## 3. Branch rules (mechanical; frozen before viewing)

Let k_OFF(c) be the number of LEARNABLE OFF runs of 5 in cell c. **D3 is the primary cell.** H81 ON had k(D3) = 4 and k(D5) = 5.

| Branch | Rule | Label |
|---|---|---|
| P1 | k_OFF(D3) ≥ 4 | `H60_NOT_REQUIRED_SIGNAL_D3` |
| P2 | 2 ≤ k_OFF(D3) ≤ 3 | `H60_PARTIAL_DEPENDENCE_D3` |
| P3 | k_OFF(D3) ≤ 1 | `H60_DEPENDENCE_SIGNAL_D3` |

**Added flags:**

| Flag | Rule | Meaning |
|---|---|---|
| `D5_OFF_MAJORITY` | k_OFF(D5) ≥ 4 | D5 also learns without H60 |
| `D5_OFF_NONE` | k_OFF(D5) = 0 | D5 does not learn without H60 at this budget |
| `UNLOCALIZED_LEARNER` | an OFF LEARNABLE run whose probe localization class is not LOCALIZED, or whose query-switch main accuracy is < 0.80 | possible non-localized route; reported run by run |
| `OFF_ONLY_LEARNER` | an OFF run that is LEARNABLE while its paired ON run is not | reported run by run |

**Paired report (descriptive):** for each seed, the ON class against the OFF class, and the first LEARNABLE checkpoint in each.

**Claims not allowed:**
- **P3** is an H60 dependence signal **at 24,000 updates in this design**. It does not show that H60 is necessary in general: a longer budget might let OFF runs escape, and H66 showed that budget matters.
- **P1** does not show that H60 is irrelevant. It may still change onset time or reliability.
- **None of the following:** a distance effect, a mechanism, an updates-vs-repetition claim, or anything on L30C, L04A or SF2 / SRx.

H52 stays closed.

## 4. Next

Report. The next step is chosen on the recommendation under the owner's standing permission, unless it is H52 entry or another owner-reserved step; those go to the owner. **Not entered by H83:** H52, SFx comparison, H62, FAM5, 22-level, any further budget.

## 5. Compute

| Stage | Estimate |
|---|---|
| Training: 10 runs, 2 lanes, ≈ 32 min per run | ≈ 2.7 h wall |
| Analysis: 10 OFF + 10 ON probe fits and DIAG inference | ≈ 40 min wall |
