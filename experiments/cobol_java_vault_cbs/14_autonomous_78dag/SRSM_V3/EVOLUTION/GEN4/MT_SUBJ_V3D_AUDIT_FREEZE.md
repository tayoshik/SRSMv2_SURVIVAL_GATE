# MT-SUBJ-v3-DIST — audit freeze (H68 card §3)

**Date:** 2026-11-01.

**Gate:** `mt_gate_v3d.py` ran once, config by config, in one lane, from about 20:15 to 23:38 JST, as changed by the card addendum (wall time only). No config was rerun.

**Output:** `MT_SUBJ_V3D_GATE_RESULTS.json`, with the per-config files in `GATE_V3D/`.

**Run log:** `mt_gate_v3d_run.log`.

## Verdict: **ALL_PASS** (5 / 5 configs; 0 blocked)

| Config | PASS | max macro AUC (far / all, any probe) | argmax probe | oracle acc |
|---|---|---|---|---|
| D1 | ✓ | 0.5053 | LR_UNIGRAM (far) | 1.0 |
| D2 | ✓ | 0.5103 | LR_ALL (far) | 1.0 |
| D3 | ✓ | 0.5087 | LR_BIGRAM (far) | 1.0 |
| D4 | ✓ | 0.5038 | LR_IDFREQ (far) | 1.0 |
| D5 | ✓ | 0.5083 | LR_TRIGRAM_SEL (far) | 1.0 |

**Threshold:** 0.52. The largest observed value is 0.5103 (D2).

**Margin:**
- to the MARGINAL bar 0.60: ≥ 0.089;
- to the LEARNABLE bar 0.65: ≥ 0.139.

## Controls (all as required)

**v1 positive control: BLOCK.** Values below are AUC.

| Probe | far | all |
|---|---|---|
| R_COUNT | 0.659 | 0.661 |
| R_QFREE_MODE | 0.844 | 0.845 |
| LR_VERBCOUNT | 0.662 | 0.665 |

- `POSITIVE_CONTROL_BLOCKS_VIA_R_COUNT` = true.

**NULL_LABEL (D5, permuted eval labels): PASS.** Max AUC 0.5072 (LR_BIGRAM, far).

**Oracle accuracy:** 1.0 on every config and on v1.

## Frozen hashes (sha256)

| File | sha256 |
|---|---|
| `mt_subj_v3.py` | `667ff1724ada691ded38d7f6bfb56e2f8400254a32e708e51522d1ae67508ba2` (unchanged) |
| `mt_subj_v3d.py` | `2ecff5ab42ecc25c226c93fb54c7f47624cd7646320e03764dd7926fe522fe47` |
| `test_mt_subj_v3d_invariants.py` | `9d1d6f1719031fd156f9a094e7b9868fdd07fa6eacbfab352614e139a916bee8` |
| `mt_gate_v3.py` | `8000697a56876765fc86b4fee1c29113e118b44801955460414f7477493f05d7` (unchanged) |
| `mt_gate_v3d.py` | `b65fa811d9ae17a683b92e44a20604cf1c3d8f2b91a66c5b93e5e493235d26b0` |
| `BENCH_GATE/gate_core.py` | `e4a2235ef8f65eaf3da98e64cac0024bbb4a5167ed3c62a9b463823225ec0f3d` (unchanged) |

## Disclosures

1. **Identical fingerprint for D5 and NULL_LABEL.** Both show `9bc61315…`. This is expected: the null control uses the D5 eval split, and the fingerprint is computed from the tokens and the unpermuted labels. It is not a data mix-up.
2. **Earlier failed launches.** The 7-lane launch and three later launches left no gate output (card addenda). The owner approved `wsl --shutdown`; this run started after it and ran without interruption. No new OOM was logged in this boot. The cause of the three silent session endings stays UNKNOWN.
3. **Gate run count.** One completed run. No threshold, family or probe changed after the output.

## Consequence

- All 5 cells are gate-PASS and may train.
- H68 training (5 cells, seed 1, 2 lanes) starts now.
