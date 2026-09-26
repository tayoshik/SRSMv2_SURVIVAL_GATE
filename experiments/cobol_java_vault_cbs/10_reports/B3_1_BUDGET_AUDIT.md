# B3.1 Budget Audit — Target-Token Reconstruction/Measurement

**Method: measured, not reconstructed.** `bootstrap_step_b2_train.py` tracked
cumulative `target_tokens_seen` during Step B2's actual training runs and
persisted it in both the checkpoint and result JSON at the time those runs
executed. This audit reads those already-recorded values directly — it does
not re-derive, estimate, or guess Step B2's historical token exposure.

Script: `11_tools/b3_1_budget_audit.py`. Outputs: `b3_1_b2_budget_reconstruction.json`,
`b3_1_target_length_comparison.csv`, `bootstrap_step_b3_1_token_budget.json`.

## 1. BUDGET_1X

| Architecture | seed1 `target_tokens_seen` | seed1 `training_steps` |
|---|---:|---:|
| SRSM Softmax | 335319 | 1000 |
| SRSM Softmax-free | 335319 | 1000 |
| Transformer | 335319 | 1000 |

All three architectures' seed1 runs recorded the **identical** value
(335319). This confirms the per-step example draw order in Step B2 is
seed-determined, not architecture-determined — there was only one real
number to measure, not three, and no discrepancy to reconcile.

**BUDGET_1X = 335319 supervised target tokens.**

## 2. Java (B2) vs CMIR (B3.1) target-length comparison

Per-pair lengths measured directly via `len(text)` (valid because
`SimpleTokenizer` is char-level — 1 character = 1 token, verified against
`bootstrap_step_b2_train.py` / `bootstrap_step_b3_train.py`'s own
`target_token_count` computation, not assumed).

| | mean | median | min | max |
|---|---:|---:|---:|---:|
| Java target length (B2) | 338.47 | 307 | 167 | 616 |
| CMIR target length (B3) | 390.56 | 366 | 137 | 760 |

Ratio (CMIR/Java) per pair: mean 1.237, median 1.058, max 3.372. **CMIR
targets are ~24% longer than Java targets on average** — the exact premise
B3.1 was designed to test: did B3-SCREEN's 0/10 result reflect this length
gap eating into a fixed 1000-step budget, or something else?

## 3. Effective target-epoch comparison

| | target tokens / full 80-pair epoch | effective epochs at their respective budget |
|---|---:|---:|
| B2 (Java, 1000 raw steps) | 26,890 | 12.467 |
| B3.1 (CMIR, BUDGET_1X=335319) | 30,020 | 11.169 |

B3.1's CMIR training sees **slightly fewer** effective passes over the
80-pair train set (11.169 vs. B2's 12.467) despite consuming the identical
raw token budget — a direct, measured consequence of CMIR's longer average
target length. This is the correct like-for-like comparison instructions
§4 required: not matching step count (which favors the shorter
representation), but matching supervised token exposure.

## 4. B3.1 stopping criterion

Train until `cumulative_target_tokens >= BUDGET_1X (335319)`, checkpointing
at 0.25×/0.50×/0.75×/1.00× fractions. All three seed1 runs stopped at
**step 894**, `cumulative_target_tokens=335669` (overshoot 350 tokens over
BUDGET_1X — the last training step's target-token count could not be split
mid-example, so the loop's final step always overshoots by at most one
example's worth of tokens; 350/335319 = 0.10% overshoot, immaterial).

This means B3.1 used **894 steps**, materially *fewer* raw optimizer steps
than B3-SCREEN's flat 1000 — because CMIR's longer targets deliver more
supervised tokens per step, the token-normalized budget was exhausted
before 1000 steps were reached. This is the central methodological
correction B3.1 makes over B3-SCREEN: B3-SCREEN's 1000 raw steps *delivered
more total target tokens* to whichever architecture/seed happened to draw
shorter examples more often by chance, without controlling for it; B3.1
fixes the token total instead and lets step count float.
