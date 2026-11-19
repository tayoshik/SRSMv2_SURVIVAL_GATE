# Addendum to the SF2 / D3 closure: the peak-cap bound did not hold (2026-11-19)

**Trigger.** The owner reported that `cap()` in the published `sf2/attention.py` can exceed its bound: `eta = 0.05`, normalised row `[0, 1]` → 0.975 against a cap of 0.95. The owner approved this addendum on 2026-11-19.
- Nothing in the frozen code, the logs or the verdicts is changed.
- `srsm_sf2_attention.py` remains as frozen.

## 1. The defect (reproduced)

**Same code.** The frozen `SF2/srsm_sf2_attention.py` L113–119 and the published 1.0.0 `sf2/attention.py` have identical `cap()` code.

**Behaviour.**
- It clips the row maximum to `1 − eta`.
- It then spreads the excess over **all** allowed keys, including the clipped key.
- The peak after the cap is therefore `1 − eta + excess / cnt` ≤ `1 − eta + eta / cnt`.

**Measured in WSL PyTorch (`eta = 0.05`):**

| Allowed keys `cnt` | Peak after the cap |
|---|---|
| 1 | 1.0 (no-op) |
| 2 | 0.975 |
| 4 | 0.9625 |
| 16 | 0.9531 |
| 64 | 0.9508 |

All equal the formula.

**Signed rows** with tied or negative peaks also change their row sum. Example: [0.98, −0.98, 0.04] → sum 0.07.

**The spec text that is not met:**
- docstring L11, "no single key receives more than (1 − eta) of a row's mass";
- `docs/DESIGN.md` in the published package.

## 2. Where it was active in the research

- `peak_cap = True` is the default.
- The SF2 port (`srsm_sf2_port.py` L46) calls `self.cap(...)`, and C1 inherits it (`srsm_sf2_c1.py` L4: "peak_cap … as frozen SF2").
- So all SF2 runs used the defective cap: H88, the port, C1 development, and C1 confirmation s50–s53.

## 3. Against the closure condition and the reopen criterion (`SF2_D3_CLOSURE_RECORD.md` §1, §9)

The condition is: a defect that is common to the 4 confirmation runs, deviates from the frozen specification, and **directly explains the failure metric**. For the reopen criterion, the fix must also be a faithful restoration.

| Element | Assessment |
|---|---|
| Common to the 4 runs | **Yes.** It is the same frozen code |
| Deviates from the frozen spec | **Yes.** The docstring's bound is not met |
| Directly explains the failure metric (far `min_q` C_m, triple, disc) | **No.** See the reasons below |

**Reasons for "No".**
1. **Size at the answer position.** At position 182, the allowed set is the local window (16) plus the top-16 far keys, so `cnt` = 32. The overshoot is at most 0.05 / 32 ≈ 0.0016 of row mass. It occurs only in rows whose peak already exceeds 0.95.
2. **Direction of the effect.** The defect makes the cap **looser**: peaks may be slightly higher than specified. The far failures (s52 and s53 query-insensitive, s50 at 0.378, s51 failing the triple) are failures to put mass on the right far key. A looser cap does not hinder that. The faithful restoration (a stricter cap) cannot help, because it only removes peak mass.
3. **Where the overshoot is large.** Large overshoot (`cnt` < 16) occurs only at positions t < 15. Those positions are never the answer position.

**Conclusion.**
- The defect does not meet the third element.
- The SF2 / D3 closure stands. **No reopening.**
- This is an analytic assessment and was not re-run. Re-running would change frozen code, which is not done.

## 4. Records corrected by this addendum (descriptions only)

Wherever SF2 is described as guaranteeing "no key above 1 − eta", read instead: **"no key above 1 − eta + eta / cnt, and no cap for single-key rows"**. This applies to the SF2 descriptions in GEN4 and to the `srsm_sf2_attention.py` docstring as quoted in records.

**Published package.** Fixed in `sf2-attention` 1.0.1: redistribution only to keys with room, repeated until feasible, row sum preserved, with tests. See its `CHANGELOG.md`. The research runs stay on the 1.0.0 behaviour.

**Self-review.** Prepared by the implementing agent. No independent check.
