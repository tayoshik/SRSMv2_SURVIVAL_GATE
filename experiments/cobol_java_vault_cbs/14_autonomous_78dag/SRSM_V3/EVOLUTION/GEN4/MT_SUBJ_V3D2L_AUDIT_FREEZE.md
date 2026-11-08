# MT-SUBJ-v3-DIST-2L — audit freeze (H85 card §2)

**Date:** 2026-11-08.

**Invariant tests:** `test_mt_subj_v3d2l_invariants.py`, 6 / 6 pass (before each gate attempt). The tests cover:
- the v3-DIST invariants;
- the hub triple;
- queried-role frequencies of 1/3;
- one-letter ceilings of 2/3 overall and 1/2 on H items;
- P(hub verb = label) of 1/3;
- pre-centre draws equal to v3-DIST;
- mutation detection.

**Gate:** `mt_gate_v3d2l.py` ran in attempt 2, from about 08:51 to 10:47 JST, one lane, config by config. No config was rerun after producing output. Outputs: `MT_SUBJ_V3D2L_GATE_RESULTS.json`, per-config files in `GATE_V3D2L/`, and the run log `mt_gate_v3d2l_run.log`.

## Verdict: **ALL_PASS** (D3, D5; 0 blocked)

| Config | PASS | max macro AUC (any probe, far / all) | argmax probe | oracle acc |
|---|---|---|---|---|
| D3 | ✓ | 0.5119 | LR_IDFREQ (far) | 1.0 |
| D5 | ✓ | 0.5087 | LR_TRIGRAM_SEL (far) | 1.0 |

**Threshold:** 0.52. The largest observed value is 0.5119 (D3), which leaves a margin of 0.088 to the MARGINAL bar 0.60.

## Controls (all as required)

**v1 positive control: BLOCK** via R_COUNT. Values below are AUC.

| Probe | far | all |
|---|---|---|
| R_COUNT | 0.659 | 0.661 |
| R_QFREE_MODE | 0.844 | 0.845 |

These are the same values as in the v3d gate (`MT_SUBJ_V3D_AUDIT_FREEZE.md`). The v1 control does not depend on the generator.

**NULL_LABEL (D5, permuted eval labels): PASS.** Max AUC 0.5021 (LR_QUERYID, far).

**Oracle accuracy:** 1.0 on both configs and on v1.

## Frozen hashes (sha256)

| File | sha256 |
|---|---|
| `mt_subj_v3.py` | `667ff172…08ba2` (unchanged) |
| `mt_subj_v3d.py` | `2ecff5ab…2fe47` (unchanged) |
| `mt_subj_v3d2l.py` | `6bd6734ee0644a381af79f6cca4265eeea7022a65802a039b511f6a2116e6070` |
| `test_mt_subj_v3d2l_invariants.py` | `e72185f5bcf8c7fd2db85b5ce1262ff4e4a1bb2ef9908504c0ebcfddce60ebc1` |
| `mt_gate_v3.py` | `80006974…5d7` (unchanged) |
| `mt_gate_v3d2l.py` | `867a1c180d85da9bf33de0b92e254f0a286c07b6d031fed8ea8470bfe1e30df4` |
| `BENCH_GATE/gate_core.py` | `e4a2235e…0f3d` (unchanged) |

## Disclosures

1. **Attempt 1 produced no gate output.** It ran `run_gate_v3d2l.sh`: 2 lanes under `ulimit -v 3000000`. Every config (D3, D5, v1, null) stopped with numpy `_ArrayMemoryError` in `gate_core.fit_logreg` (a 20,000 × 4,662 matrix), before writing a result. No AUC was produced or seen.
   - The stderr files are kept as `mt_gate_v3d2l_<cfg>_attempt1.out`.
   - Attempt 2 (`run_gate_v3d2l_r2.sh`) used the same code and configs, 1 lane, `ulimit -v 6000000`. The limit is an environment setting, not a gate parameter.
2. **Identical fingerprint for D5 and NULL_LABEL** (`1d5e92dc…`). This is expected, as in the v3d gate: the null control uses the D5 eval split.
3. **No new probe was added for the hub structure.** Its query-free uninformativeness rests on the invariant test: P(hub verb = label) is 1/3. The H85 analysis also checks it behaviourally (`QUERY_FREE_ROUTE`).

## Consequence

D3 and D5 are gate-PASS on MT-SUBJ-v3-DIST-2L. H85 training proceeds after the RSS smoke run (card §3).
