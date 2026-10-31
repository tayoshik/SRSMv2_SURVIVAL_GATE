# MT-SUBJ-v3-LADDER — audit freeze (PCL-05)

**Date:** 2026-10-31.

**Gate:** `mt_gate_v3.py` was run once, as specified in amendment §3 (`425a117`).

**Output:** `MT_SUBJ_V3_GATE_RESULTS.json`.

**Run log:** `mt_gate_v3_run.log`.

## Verdict: **ALL_PASS** (14 / 14 configs; 0 blocked)

| Config | PASS | max macro AUC (far / all, any probe) | argmax probe | oracle acc |
|---|---|---|---|---|
| L04C | ✓ | 0.5084 | LR_UNIGRAM | 1.0 |
| L04A | ✓ | 0.5094 | LR_IDFREQ | 1.0 |
| L06C | ✓ | 0.5071 | LR_QUERYID | 1.0 |
| L06A | ✓ | 0.5127 | LR_NGRAM | 1.0 |
| L08C | ✓ | 0.5060 | LR_QUERYID | 1.0 |
| L08A | ✓ | 0.5054 | LR_QUERYID | 1.0 |
| L12C | ✓ | 0.5027 | TREE5_Q | 1.0 |
| L12A | ✓ | 0.5077 | LR_POSVERB | 1.0 |
| L16C | ✓ | 0.5091 | LR_NGRAM | 1.0 |
| L16A | ✓ | 0.5037 | LR_BIGRAM | 1.0 |
| L23C | ✓ | 0.5069 | LR_ALL | 1.0 |
| L23A | ✓ | 0.5061 | LR_BIGRAM | 1.0 |
| L30C | ✓ | 0.5117 | LR_UNIGRAM | 1.0 |
| L30A | ✓ | 0.5050 | LR_POSVERB | 1.0 |

**Threshold:** 0.52. The largest observed value is 0.5127 (L06A).

**Margin:**
- to the MARGINAL bar 0.60: ≥ 0.087;
- to the LEARNABLE bar 0.65: ≥ 0.137.

## Controls (all as required)

**v1 positive control: BLOCK.** Values below are AUC.

| Probe | far | all |
|---|---|---|
| R_COUNT | 0.659 | 0.661 |
| R_QFREE_MODE | 0.844 | 0.845 |
| LR_VERBCOUNT | 0.662 | 0.665 |

- `POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT` = true.

**NULL_LABEL (L30C, permuted eval labels): PASS.** Max AUC 0.503.

**Oracle accuracy:** 1.0 on every config and on v1.

## Frozen hashes (sha256)

| File | sha256 |
|---|---|
| `mt_subj_v3.py` | `667ff1724ada691ded38d7f6bfb56e2f8400254a32e708e51522d1ae67508ba2` |
| `test_mt_subj_v3_invariants.py` | `176aaa8f63b1a22c5bae02b6bcde2676636643800854a38670b7e8113c663447` |
| `mt_gate_v3.py` | `8000697a56876765fc86b4fee1c29113e118b44801955460414f7477493f05d7` |
| `BENCH_GATE/gate_core.py` | `e4a2235ef8f65eaf3da98e64cac0024bbb4a5167ed3c62a9b463823225ec0f3d` (unchanged) |
| `GEN3/mt_subj.py` (v1) | `c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9` (unchanged) |

- Eval-split fingerprints are recorded per config in the results JSON.
- `ld_ladder.py` refuses to train if the generator hash differs from the gated hash, or if the cell is not gate-PASS.

## Disclosures (pre-gate; already recorded in commit `2f9fdc9`)

1. **Render fix.** The first `render` permuted the centre verbs with y. That made the verb sequence label-dependent within one latent and failed the frozen exact invariant.
   - The test caught it before any gate run.
   - It was fixed to label-by-placement, as in v2 G2.
   - No gate or training output exists from the buggy version.
2. **Test fix.** CHAR letters c / k / n / p collide with verb characters. The test now compares tokens by position, not by character class.
3. **Gate run count.** The gate was run once. No threshold, family or probe was changed after the output.

## Consequence

- PCL-05 is complete.
- All 8 design cells and all 6 midpoint configs are gate-PASS and may train.
- PCL-06 (8 cells, T_GLOBAL, seed 1, fixed recipe) starts now.
