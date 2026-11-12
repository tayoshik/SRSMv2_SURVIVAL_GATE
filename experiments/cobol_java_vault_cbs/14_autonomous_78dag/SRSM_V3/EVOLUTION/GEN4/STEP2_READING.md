# Step 2 reading (owner 2026-11-12): four items

## 0. Fixed before tabulation (written before `step2_tables.py` was run)

**Disclosure.** Near H/P point values were already seen before this table was fixed:
- in `L1_CONFIRM_RESULT.md` (s32 near disc ≥ 0.97; TG near disc H/P2 0.500);
- in `RL051_AUDIT.md` §6.

The interval bounds and denominators had not been tabulated.

**Threshold.** The far registered value is reused, not a new one: disc LB ≥ 0.90 (addendum A §A1). Bounds are context-bootstrap 95 % bounds, 2,000 resamples, as stored in `L1_CONFIRM_EVAL_A.json`.

**Interpretation table (near; descriptive labels):**

| disc_H_P1 LB | disc_H_P2 LB | Label |
|---|---|---|
| ≥ 0.90 | ≥ 0.90 | `NEAR_BOTH_LETTERS` |
| ≥ 0.90 | < 0.90 | `NEAR_LETTER1_WEAK`; additionally `NEAR_LETTER1_IGNORED` if disc_H_P2 point ∈ [0.49, 0.51] and the H/P2 identical-prediction rate is ≥ 0.95 |
| < 0.90 | ≥ 0.90 | `NEAR_LETTER2_WEAK` |
| < 0.90 | < 0.90 | `NEAR_BOTH_WEAK` |

## 1–4. Results

See §§1–4 below; they are written after the tabulation.
