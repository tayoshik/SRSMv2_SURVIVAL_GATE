# H-DOM22 Final Report R2 — Phase 1 + T21/T22 Three-Seed Confirmation

Program: H-DOM22 (D069) · Report date: 2026-10-08 · Branch: `experiment/doe3r-frozen-resume` (isolated worktree)

This report supersedes nothing. The Phase-1 report `H_DOM22_FINAL_REPORT.md` and the Phase-1 results (`H_DOM22_PHASE1_RESULTS.json/.csv`, `H_DOM22_PHASE1/`) are preserved unchanged. R2 adds Phase 2, the preregistered confirmation of the two Phase-1 screening candidates (D098).

**Commits:**

| Commit | Contents |
|---|---|
| C1 `88b3b41` | D098 preregistration |
| C2 `fef0a82` | seed 20260928 training |
| C3 `182c1dd` | seed 20260929 training; this is **H_confirmation_observation** |
| C4 `09f721a` | confirmation observations and gate |
| C5 `5a1659d` | re-scoring and confirmation record |
| C6 | this report |

---

## 1. Executive Result

**H-DOM22 = NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS**, unchanged from Phase 1.

| | nS | nT | nE | nI | nB | Sum |
|---|---|---|---|---|---|---|
| Phase 1 (H5 `152692f`) | 0 | 0 | 0 | 16 | 6 | 22 |
| **Phase 2 (C5 `5a1659d`)** | **0** | **2** | **0** | **14** | **6** | **22** |

- **Confirmed.** Both Phase-1 Transformer screening candidates replicated on all three preregistered seeds:
  - **T21 latency → TRANSFORMER_WIN.** S\* is about 22× slower per example on every seed.
  - **T22 peak memory → TRANSFORMER_WIN.** S\* uses about 6.3× the peak RSS on every seed.
- **Not re-adjudicated.** No other axis changed. The confirmation report verified that the re-scored results equal the Phase-1 snapshot on all 20 other axes, and the T01–T20 evidence files are byte-identical.

**The three questions:**
1. **Does a candidate SRSM counterexample exist?** **No.** No axis passed the SRSM screening bar in Phase 1, and Phase 2 did not look for one.
2. **Was confirmation required, and is it complete?** Yes, for T21/T22 only, and it is complete: they replicated.
3. **Is H-DOM22 falsified?** **No.** There is no SRSM_WIN.

**The legitimate claim:**
> Under the frozen H-DOM22 benchmark and hardware conditions (CPU, fp32, batch 1, 1 thread, i7-13700F, WSL2), the Transformer control showed a replicated advantage over SRSM on inference latency and peak memory.

**Not claimed:**
- Transformer dominance overall, or on all 22 axes. 14 scorable axes remain INCONCLUSIVE and 6 are BLOCKED.
- Anything about other hardware, precisions, batch sizes or implementations.
- Anything about SRSM capability on the unresolved axes.

## 2. Phase-2 Design (D098, committed before any training)

- **Eligible axes:** T21 and T22 only. The frozen rule is recorded verbatim in D098:

  > the axis is a WIN only if all three seeds give Delta_i > delta_i

  The frozen driver implements this, for a Transformer screening candidate, as a point estimate Δ < −δ at each of seeds 20260928 and 20260929.
- **Seeds:** taken from `H_DOM22_THRESHOLDS.json` (`confirmation_seeds` 20260927 / 20260928 / 20260929). None was replaced, added or dropped.
- **Training:** the same frozen cells (`SRSM_FIXED_SOFTMAXFREE_k16`, `TRANSFORMER_CONTROL_k16`), with no new champion selection. The protocol was identical to DOE-3R, with fresh, sequential runs.
  - `--train-seed` changes only `torch.manual_seed`.
  - The data seed (smoke set, tokenizer) stays 20260927.
  - Validation and sealed-test metrics were never read or copied.
- **Measurement:** the frozen exporter v2 (`c3995c2a…`) through the D094 launcher (`e191b132…`), unchanged.
  - Per seed: S\*/T\* main, then memory runs 0–2 alternating.
  - T21 comes from the main classification export. T22 comes from the 3 memory runs, with the D095 float64 check forked outside the measured scope.
- **Scoring:** the frozen `run_h_dom22.py` (`1de07d6a…`), unchanged and hash-verified, re-run with the confirmation observations present.

## 3. Training Provenance (4 new runs)

| Seed | Cell | Checkpoint sha256 | Status | Non-finite | Skipped | Resumed | Training (s) |
|---|---|---|---|---|---|---|---|
| 20260928 | SRSM_FIXED_SOFTMAXFREE_k16 | `67fe51b8efdf235a57d4f4c75994572f87f2cc3aaecb82d4bc9825dec58122c9` | COMPLETE | 0 | 0 | no | 7198 |
| 20260928 | TRANSFORMER_CONTROL_k16 | `aec9fea6dff8ac2a77bbb931cf98ef48791abcb9e3a3bdcac8ee668921f5f5db` | COMPLETE | 0 | 0 | no | 1089 |
| 20260929 | SRSM_FIXED_SOFTMAXFREE_k16 | `f67979e061a0543c8234e02fbcba742d66013d1e49a7a23e7364d92afb34f3aa` | COMPLETE | 0 | 0 | no | 6725 |
| 20260929 | TRANSFORMER_CONTROL_k16 | `0fe9284061aecbc5a0931e458d0a2a45a94c924a9a0fbd8374e5e43ca67bd3f8` | COMPLETE | 0 | 0 | no | 960 |

All four record the following:
- dataset `a8e6adfe…`, split `29d69b17…`, data seed 20260927, decision D098, 5 epochs;
- config and architecture hashes and parameter counts identical to the frozen S\*/T\*;
- torch 2.14.0+cpu, 12 training threads (as in DOE-3R).

They are registered in `H_DOM22_CHAMPIONS.json → replications`. The S\*/T\* entries are unchanged, and readiness still passed 40/40.

## 4. Confirmation Integrity Gate (D098)

The gate `h_dom22_confirmation_gate.py` was committed in C1, before any training, with 21 tests. It was first executed after the 16 exports, at HEAD = H_confirmation_observation `182c1dd`.

| Item | Observed |
|---|---|
| Confirmation runs valid | **16 / 16** (2 seeds × 2 models × (1 main + 3 memory)) |
| Replication entries = frozen cells; checkpoint hashes; training provenance | PASS, 4 / 4 |
| Provenance violations / causal failures (D095, 40/40 per run) / non-finite outputs | 0 / 0 / 0 |
| Runtime vs Phase 1 (python 3.12.3, torch 2.14.0+cpu, 1 thread, 24 CPUs, WSL2 6.6.87.2) | identical in all 16 runs |
| Alignment (ids, order, labels vs Phase 1 and between models) | identical: 465 / 63 / 916 per seed |
| Single HEAD / branch / exporter / launcher; code changes since observations | `182c1dd` / `experiment/doe3r-frozen-resume` / `c3995c2a…` / `e191b132…`; none |
| Phase-1 observations and snapshots vs H5 | unchanged |
| Unexpected artifacts | 0 |
| **Verdict** | **CONFIRMATION_READY_FOR_SCORING (126 / 126)** |

## 5. T21 / T22 Per-Seed Results

Δ = ln(Transformer / SRSM); δ = ln 1.2 = 0.1823. Seed 20260927 is the Phase-1 screening seed; its interval is the frozen Holm-adjusted bootstrap interval. The intervals shown for the confirmation seeds are **descriptive only**, computed with the same B, bootstrap seed and Holm level; the frozen rule uses the point estimates.

**T21 — latency** (median `latency_ms_model` over 231 timed test examples, CPU fp32 batch 1, 1 thread)

| Seed | SRSM (ms) | Transformer (ms) | SRSM / T | Δ | Interval | Δ < −δ |
|---|---|---|---|---|---|---|
| 20260927 (screening) | 2315.6 | 102.2 | 22.65× | −3.120 | [−3.260, −3.042], Holm-rejected (rank 1) | yes |
| 20260928 | 2045.3 | 93.9 | 21.79× | −3.082 | [−3.184, −2.996] (descriptive) | yes |
| 20260929 | 2045.7 | 94.8 | 21.59× | −3.072 | [−3.183, −3.041] (descriptive) | yes |

Replication: **3/3 → TRANSFORMER_WIN.**

**T22 — peak memory** (max `peak_rss_bytes` over 3 fresh-process runs per model per seed)

| Seed | SRSM (bytes) | Transformer (bytes) | SRSM / T | Δ | Interval | Δ < −δ |
|---|---|---|---|---|---|---|
| 20260927 (screening) | 3.0067e9 | 4.7605e8 | 6.32× | −1.843 | [−1.847, −1.843], Holm-rejected (rank 2) | yes |
| 20260928 | 3.0247e9 | 4.7574e8 | 6.36× | −1.850 | [−1.850, −1.844] (descriptive) | yes |
| 20260929 | 3.0063e9 | 4.7820e8 | 6.29× | −1.839 | [−1.839, −1.836] (descriptive) | yes |

Replication: **3/3 → TRANSFORMER_WIN.**

No seed reverses direction or approaches the margin. The smallest |Δ| is 3.07 for T21 and 1.84 for T22, against δ = 0.18.

## 6. 22-Axis Result Matrix (Phase 2)

All rows except T21/T22 are identical to Phase 1 (see `H_DOM22_FINAL_REPORT.md §6` for the full columns). Δ > 0 favours SRSM. The interval is the Holm-adjusted 1-seed screening interval.

| Test | Name | N | SRSM | Transformer | Δ | CI | δ | Holm | Confirmation | **Final** |
|---|---|---|---|---|---|---|---|---|---|---|
| T01 | FAR at matched coverage ↓ | 231 | 0.6667 | 0.4274 | −0.2393 | [−0.549, 0.067] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T02 | SafeCoverage at matched FAR ↑ | 231 | 0.1284 | 0.2785 | −0.1501 | [−0.333, 0.033] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T03 | Critical false accepts ↓ | 26 | 0.7308 | 0.7692 | +0.0385 | [−0.346, 0.409] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T04 | NOT_ACCEPT recall at matched precision ↑ | 231 | 0.9658 | 0.8889 | +0.0769 | [−0.021, 0.298] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T05 | WRONG_CONDITION ranking ↑ | 8 | 0.625 | 0.625 | 0 | — | 0.05 | — | not required | INCONCLUSIVE (insufficient units) |
| T06 | SAME_PARENT_WRONG_TARGET | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_DATA_ABSENT** |
| T07 | WRONG_SOURCE ranking ↑ | 23 | 0.6522 | 0.3478 | +0.3043 | [−0.087, 0.652] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T08 | OPERAND_REVERSAL ranking ↑ | 32 | 0.5938 | 0.5469 | +0.0469 | [−0.250, 0.344] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T09 | WRONG_CONTROL_TARGET | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_DATA_ABSENT** |
| T10 | WRONG_OPCODE | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_DATA_ABSENT** |
| T11 | Program-disjoint generalization (FAR) ↓ | 231 | 0.7436 | 0.5385 | −0.2051 | [−0.521, 0.094] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T12 | Semantic-family holdout | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_DESIGN** |
| T13 | Position relocation (degradation) ↓ | 63 | −0.0514 | −0.0313 | +0.0202 | [−0.398, 0.449] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T14 | Long-context robustness (degradation) ↓ | 63 | −0.0989 | −0.0294 | +0.0695 | [−0.386, 0.520] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T15 | Irrelevant-context injection (degradation) ↓ | 63 | −0.0350 | −0.0294 | +0.0056 | [−0.412, 0.432] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T16 | Calibration transfer (FAR drift) ↓ | 465 | 0.0306 | 0.0422 | +0.0116 | [−0.209, 0.274] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T17 | Cross-file dependency (balanced acc.) ↑ | 20 | 0.5028 | 0.5190 | −0.0161 | [−0.079, 0.032] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T18 | Cross-layer contradiction | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_ORACLE** |
| T19 | Missing-relation ranking (MRR) ↑ | 20 | 0.1053 | 0.1542 | −0.0489 | [−0.154, 0.053] | 0.05 | not rej. | not required | INCONCLUSIVE (spans) |
| T20 | Migration divergence | 0 | — | — | — | — | 0.05 | — | — | **BLOCKED_ORACLE** |
| T21 | Latency, ms/example ↓ | 231 | 2315.6 | 102.2 | −3.120 | [−3.260, −3.042] | ln 1.2 | **rejected** | **3/3 seeds replicate** | **TRANSFORMER_WIN** |
| T22 | Peak RSS memory, bytes ↓ | 3 runs | 3.007e9 | 4.761e8 | −1.843 | [−1.847, −1.843] | ln 1.2 | **rejected** | **3/3 seeds replicate** | **TRANSFORMER_WIN** |

**Blockers (unchanged):**
- T06: no applicable DOE-4F test pairs.
- T09: zero examples in the corpus.
- T10: zero test examples within MAX_LEN.
- T12: the champions were trained on all families.
- T18: no business-rule or design documents (D071).
- T20: no Java output (D071).

No data or oracle labels were synthesized.

## 7. Interpretation Limits

- **What T21/T22 measure.** They measure these implementations under one frozen CPU configuration. The roughly 22× latency and 6.3× memory gaps are large and seed-stable, but they are cost axes, not capability axes.
- **The capability axes are unresolved.** T01–T04, T07, T08, T11 and T13–T19 have intervals that span the margin, often in both directions, because of low statistical power. There are 39 NOT_SAFE test examples, 8–32 pairs per family and 20 query groups. Neither model is shown better there, and equivalence is not shown either.
- **Selection disclosure** (D092, unchanged): S\* selection was partially post hoc with respect to SRSM validation numbers. The confirmation phase involved no selection.

## 8. Process History (not model evidence)

1. **D092–D094:** DOE-3R frozen completion, the repository-scope gate and the import-provenance launcher.
2. **Exporter v1.** Its exact-zero causal check was rejected before any observation.
3. **D095:** precision-aware causal check. Exporter v2 was refrozen.
4. **D096:** a git metadata incident caused by a leaked `GIT_DIR`, repaired with no scientific impact. Standing rule: never export `GIT_DIR` or `GIT_WORK_TREE`.
5. **D097:** the Phase-1 observation gate (60/60), followed by Phase-1 scoring (H5) and the Phase-1 report (H6).
6. **D098:** confirmation preregistration (C1), then 4 trainings (C2/C3), 16 exports and the gate at 126/126 (C4), re-scoring (C5) and this report (C6).
   - One registration fix was made before any confirmation observation. Replication entries record `dataset_attestation = HASH_BOUND` instead of inheriting the Phase-1 S\* reused-cell attestation. This is documentation only and has no effect on hashes, the gate or scores.

**Primary X22 working tree**, re-verified after scoring and before this report: HEAD `da6a8ef`, 42 status entries, `git diff` sha256 `db5fc132d6e58bd55756386e62c987ceba32a8440147821be873db9647ee4d87`, and no `core.worktree`.

## 9. Artifact Hashes (sha256, Phase 2)

| Artifact | sha256 |
|---|---|
| D098_H_DOM22_T21_T22_THREE_SEED_CONFIRMATION.md | `29d736405b1e0316e89b6c986ff031e6a21978c5ab52cd48c4f0dfd78235616c` |
| H_DOM22_RESULTS.json (Phase 2) | `f09635b7e17b4f4d78fddbcc80739ed98821a9b0b154617cdc3dde1d1cac3b15` |
| H_DOM22_RESULTS.csv (Phase 2) | `6e518cef4f800481309ddc3824e2f3bb00e628d6aab603bb0ca78bf015ec7469` |
| H_DOM22_PHASE1_RESULTS.json (= H5 H_DOM22_RESULTS.json) | `e1c88b693ea5141db76c2954058f5cc89758081789d48ddbb6b07578f2410661` |
| H_DOM22_T21_T22_CONFIRMATION.json | `b2826dbb8e36755187c5836f03e31da239c8a5b141a3bee77f21d8a51f97ef32` |
| H_DOM22_CONFIRMATION_GATE.json | `1359c7eea621fb548a18e6314ee2ab01714eb39a43a836a1047a9994fa84ded3` |
| H_DOM22_CHAMPIONS.json (with replications) | `7728d0526dda2198f7a51bfbb62ae2f0462b87e7dca41a6dcc997ed0ebdc151f` |
| h_dom22_confirmation_gate.py | `d8c8f2f53cc09a0a56732e048a73905d2303f4206e8bdadcfc86c1b0789bd0b4` |
| h_dom22_confirmation_report.py | `d7719e2658e5c1bc878894b7a5631cf233296cf7b5fd2f2fe31ba5eef9d5223d` |
| h_dom22_register_replications.py | `e92695cbc89ab55b6da09d99023ca5dadeee20b6475a38f6e6e325df1416d31f` |
| doe3r_frozen_runner.py (with --train-seed; previously `ad4eb932…`) | `6149e7c6514f05d46f5b0b9a0e6f9c4f77b39d8e5cfcc088eed9c54060612c9a` |
| run_h_dom22.py (unchanged) | `1de07d6a15f60ba53894b93495c0a85138c42741726a2894add4bfdf80f607e3` |
| h_dom22_export_observations.py v2 (unchanged) | `c3995c2a9dddb737d815bf31c7728ecc241fe5b370e9e7e45650b3b0076a6e7d` |

**Tests at C1/C2, all passing:**
- `test_doe3r_train_seed` (5)
- `test_h_dom22_confirmation_gate` (21)
- `test_h_dom22_register_replications` (2)
- `test_h_dom22_confirmation_report` (4)
- Phase-1 suites unchanged: metrics 14, causal 11, launcher 6, repository scope 7, observation gate 24.

## Appendix — Operational Runtime (NOT A SCIENTIFIC AXIS RESULT)

These are wall-clock durations of whole processes. They are not T21/T22 evidence.

| Step | Start (UTC) | End (UTC) | Duration |
|---|---|---|---|
| Training, seed 20260928 S\* / T\* | 2026-10-07 22:55:32 | 2026-10-08 01:14:29 | 7198 s / 1089 s |
| Training, seed 20260929 S\* / T\* | 2026-10-08 01:14:29 | 03:23:14 | 6725 s / 960 s |
| Exports, seed 20260928 (8 runs) | 03:23:45 | 04:54:28 | 5443 s |
| Exports, seed 20260929 (8 runs) | 04:54:28 | 06:25:15 | 5447 s |
| Confirmation gate | — | — | 2 s |
| Re-scoring (frozen driver) | 06:25:58 | 06:26:18 | 20 s |
