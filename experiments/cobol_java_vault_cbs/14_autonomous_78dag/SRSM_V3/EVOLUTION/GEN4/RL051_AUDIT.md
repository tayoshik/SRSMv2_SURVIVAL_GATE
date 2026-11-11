# RL-051 audit (owner 2026-11-12, step 1)

**Status of RL-051.** The verdict 「L1 確認基準達成」 (A_MET, 3 / 4) is **confirmed** by the owner. Nothing below changes it. The audit only fixes the scope and the record.

**Code and records:**
- code `rl051_audit.py` (forward only; 814 s), `resume_check.sh`, `rl051_tables.py` (no forward);
- outputs in `RESULTS_RL051/`.

## 1. Reload reproducibility: PASS

All 6 confirmation models were reloaded from `.pt`. The card statistics (`l1_harness.evaluate`) and the addendum-A statistics were recomputed with the frozen functions. The JSON is **identical** to `L1_CONFIRM_EVAL.json` and `L1_CONFIRM_EVAL_A.json` in 6 / 6 runs.

`.pt` sha256 (first 16 hex digits):

| Run | sha256 |
|---|---|
| shiftqkv s30 | e192852aa01e475c |
| shiftqkv s31 | dbbe39bd06180121 |
| shiftqkv s32 | 778788548241a6ad |
| shiftqkv s33 | aeb7489fbe2c5227 |
| tg s30 | 0787b784154eebc3 |
| tg s31 | 670acfeaaa1d22d7 |

## 2. Addendum-A freeze time

- `0459130` was committed at **2026-11-11 18:30:00 +0900**.
- At that time s32 was still training (it ended at 18:36:33). tg s31 and s33 had not started.
- The first opening of a confirmation evaluation was after 19:59:51 (s33 end; `EVAL rc=0` at 20:05:52). The addendum therefore preceded it by about 1.5 h.
- **Erratum:** `L1_CONFIRM_ADDENDUM_A.md` says "about 18:45". The commit time, 18:30:00, is the record. The frozen file is not edited.

## 3. Independence of the confirmation set: PASS

- 1,500 confirmation contexts, all unique, both as full inputs and as contexts without the query.
- Overlap with the development evaluation set (`MTv3d2l-L1-dev-eval`): 0 full, 0 contexts.
- Overlap with the training sets of seeds 30–33 (131,072 each): 0 full, 0 contexts. All 27,000 evaluated variants (6 permutations × 3 queries) also have 0 overlap.

## 4. What runs with the same seed number share (code reading + check)

Runs with the same seed number (tg s30 and shiftqkv s30; tg s31 and shiftqkv s31) share:
- the **same training list** (`MTv3d2l-train-D3-d<seed>`);
- the **same order RNG** (`MTv3d-order-D3-<seed>`);
- **identical initial backbone and aux-head weights**, checked by `torch.equal` for s30–s33.

The only differences:
- shiftqkv adds `blocks.{0,1}.attn.shift.weight`, all zero at init;
- the forward differs.

There is no dropout (0 modules with p > 0).

**Consequences:**
- The TG vs shiftqkv contrast on seeds 30–31 is **path-paired**: same data, same order, same init. The difference is the architecture alone.
- The 4 shiftqkv seeds differ in data, order and init together. s32's failure cannot be attributed to any one of them.
- Development seeds 20 and 21 use different data names; no data is shared with confirmation.

## 5. Resume test: design fixed and verified

**Design flaw (dev and confirm chains):** `--stop-at` acts only at a checkpoint (every 1,000), so `--steps 1000 --stop-at 500` never resumed mid-run.

**New check (`resume_check.sh`, seed 99, shiftqkv):**
- 2 uninterrupted runs of 2,000 updates;
- 1 run stopped at 1,000 and resumed to 2,000.

| | c1 | c2 | resumed r |
|---|---|---|---|
| final state hash | d64c65c18ee39c30 | d64c65c18ee39c30 | d64c65c18ee39c30 |
| ckpt at 1,000 | 7684dbc5b3d5a85d | — | 7684dbc5b3d5a85d |

**Resume is bit-exact.** The confirmation chain's FAIL was intermittent float nondeterminism between two uninterrupted runs (≈ 1e-7 in loss). This is consistent with RL-030 (H86: "not bit-deterministic in every run"). Its cause is not identified and it has not been removed.

**Rule for cards with budgets beyond 48k (proposal):**
- use the `resume_check.sh` design (stop at a real checkpoint before the end);
- judge resume by r vs c1;
- report the c1 vs c2 determinism pair separately. A mismatch there is recorded as nondeterminism, not as a resume failure.

## 6. Step-2 material (descriptive; `RESULTS_RL051/TABLES.json`, per-context dumps `dump_<run>.json.gz`)

**Near H/P exists for every run** (it was already in both JSONs). No further forward evaluation was needed.

**Why TG disc H/P2 is exactly 0.500:**
- The H and P2 queries give identical predictions on all 6 permutations in 98.8–99.6 % of contexts, far and near, in both TG seeds.
- Letter 1 is ignored, so each context contributes a/(a+b) and b/(a+b), whose mean is exactly 0.5.
- **This is structural, not a tie rule.** Predictions are argmax over float logits, with first-index tie-breaking. Exact ties did not drive the value.
- TG s30 far is in a near-tie regime: margin median −0.10, 5–95 % range [−0.71, 0.36], and 65.5 % negative margins. TG s30 far is therefore practically uninformed.

**s32 far:**
- C_m by query: H 0.46, P1 0.65, P2 0.48.
- Accuracy by distance of the queried row (non-monotone):

| Distance | 96–103 | 104–111 | 112–119 | 120–127 |
|---|---|---|---|---|
| Accuracy | 0.64 | 0.81 | 0.66 | 0.77 |

- Accuracy by permutation is flat: 0.73–0.75.
- Margins: median 1.35; 25.9 % negative.
- The H and P2 queries give identical predictions on all 6 permutations in 17.6 % of contexts (passing seeds: ≤ 0.1 %).
- Errors go mostly to the role that shares letter 2: H→P2 1,196 and P2→H 1,191, against H→P1 553 and P2→P1 479.

**s32 near:**
- disc 0.98 / 0.98; margin median 7.5.
- Accuracy is lowest at distance 24–31 (0.91).

**Passing seeds (s30, s31, s33):** margin medians 22.6 / 26.9 / 14.7 far and 22.3 / 24.4 / 14.0 near; no distance or permutation structure.
