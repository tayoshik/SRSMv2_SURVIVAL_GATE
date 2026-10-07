# H-DOM22 Final Report — SRSM vs Transformer, 22-Axis Falsification

Program: H-DOM22 (D069) · Report date: 2026-10-07 · Branch: `experiment/doe3r-frozen-resume` (isolated worktree `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN`)

**Evaluation commits:**
- H1 `a3d1beb`: D094 launcher.
- `a34361c`: D095 exporter v2 and D096.
- `97e7829`: readiness 40/40. This is **H_observation**.
- `5b1c063`: D097 gate. This is **H_gate**.
- H4 `9e8bba8`: observations and gate PASS.
- H5 `152692f`: scoring results.
- H6: this report.

---

## 1. Executive Result

**H-DOM22 = NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS.** The decision is derived mechanically by the frozen `run_h_dom22.py` / `h_dom22_metrics.decide`.

| SRSM wins (nS) | Transformer wins (nT) | No meaningful difference (nE) | Inconclusive (nI) | Blocked (nB) | Sum |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 16 | 6 | **22** |

The 16 executable axes were scored, and all 16 are INCONCLUSIVE:
- **14 axes:** the Holm-adjusted confidence interval spans the margin, so neither model is shown better. Equivalence was not shown either: no interval lies inside ±δ.
- **T05** (8 pairs): insufficient units.
- **T21 latency and T22 peak memory:** both clear the preregistered screening bar **in favour of the Transformer**. Holm rejects at rank 1 and 2, and the whole confidence interval is far beyond −ln 1.2. Under the frozen win rule, a WIN in either direction also requires replication with both champions retrained at seeds 20260928 and 20260929. That confirmation was not run in this pass, so both axes are recorded INCONCLUSIVE, not TRANSFORMER_WIN.

The six preregistered blocked axes stay BLOCKED: T06, T09, T10 (data absent), T12 (design), T18, T20 (oracle absent).

**The three required questions:**
1. **Does a candidate SRSM counterexample exist?** **No.** No axis cleared the SRSM screening bar (Holm-adjusted bound of Δ > δ).
2. **Is confirmation required?** **Yes, but only for two Transformer candidates** (T21, T22). They need the 3-seed protocol before they can become TRANSFORMER_WIN. No SRSM axis requires confirmation.
3. **Was H-DOM22 actually falsified?** **No.** There is no SRSM_WIN.

## 2. Frozen Models

Both champions were selected by the preregistered validation-only rule (`DOE3R_CHAMPION_SELECTION_FREEZE.json`, D092) before any H-DOM22 observation existed.

| Role | Cell | Checkpoint sha256 | Parameters | Training |
|---|---|---|---|---|
| S\* | `SRSM_FIXED_SOFTMAXFREE_k16` | `56a86c27d41659128be97d56624bb288d9a9c27d3857ae583eb498d138f450b3` | 3,914,038 | DOE-3R, 5 epochs × 686 smoke examples, seed 20260927, frozen corpus N28 `a8e6adfe…` |
| T\* | `TRANSFORMER_CONTROL_k16` | `efb9ae28a01abb7d60554211966f601942bc6f4925782f8bfa1ea6ea53e7bf6f` | 3,914,030 | identical protocol |

- **Parameter counts** are recorded in every observation header. They differ by 8 parameters.
- **Selection disclosure** (D092): the selection is PARTIALLY_POST_HOC with respect to SRSM validation numbers, which were visible when the rule was written, and PRE_RESULT with respect to the Transformer.
- **Resume caveat:** DOE-3R checkpoint resumes did not preserve RNG state, so no bitwise-replay claim is made for champion training.

## 3. Fairness Audit

Both models used the same:
- frozen dataset and split, character tokenizer (vocab sha `36b9665b…`) and 1500-character limit (skip, no truncation);
- evaluation examples, order and labels. The D097 gate verified this field by field for classification, pairs and graph;
- score definition s(x) = P(NOT_SAFE) and metric engine;
- runtime: CPU fp32, batch 1, `torch.set_num_threads(1)`, host and runtime (Python 3.12.3, torch 2.14.0+cpu, WSL2 6.6.87.2, 24 logical CPUs);
- sequential execution. No run overlapped another.

Architecture-essential differences (attention module, SRSM renewal machinery) are retained by design, as in the preregistration.

## 4. Dataset/Split Audit

Unchanged from the model-free audit (`H_DOM22_DATA_AUDIT.json`):
- **Corpus provenance:** the corpus is read only from the pinned git blobs (N28 `2141d671…`, N26 `9a96d46a…`), never from the drifted working tree.
- **Leakage:** 0 program, anchor and exact-text overlaps across splits. 10 conflicting-label groups exist, but none in test.
- **Evaluable units within MAX_LEN:**
  - classification: 231 test + 234 validation;
  - critical test families: 26;
  - DOE-4F applicable test pairs: 63 (8 / 23 / 32 / 0 by family);
  - DOE-5G: 916 records in 20 query groups.

## 5. Observation Integrity Gate (D097)

The committed gate (`h_dom22_observation_gate.py` at H_gate `5b1c063`, 24/24 tests) was executed once, after its commit and before scoring. All values below are taken from `H_DOM22_OBSERVATION_GATE.json`.

| Item | Observed |
|---|---|
| Runs complete | **8 / 8** (S\*/T\* main; memory runs 0, 1, 2 per model) |
| Main exports valid | **2 / 2** |
| Memory exports valid | **6 / 6** |
| Provenance violations | **0** (27 project modules per run, all from the isolated worktree) |
| Causal failures (D095) | **0**. Every run passes float64 and float32, 0 failed pairs, 40/40 audit records; header equals audit |
| Non-finite outputs | **0** (`nan_inf_count` 0; all scores finite and in [0, 1]) |
| Main/memory separation | PASS (0 memory rows in main files; exactly 1 memory row per memory file) |
| Alignment failures | **0** (classification 465 = 465, pairs 63 = 63, graph 916 = 916; same ids, order, labels, schema) |
| Single HEAD / branch / exporter / launcher | `97e7829` / `experiment/doe3r-frozen-resume` / `c3995c2a…` / `e191b132…` |
| H_gate descends from H_observation; changed paths | yes; exactly the 4 allowlisted D097 paths |
| Runtime-ledger script hash, during runs = at gate | `d8c32fce…` = `d8c32fce…` |
| Unexpected artifacts | **0** |
| **Gate verdict** | **OBSERVATIONS_READY_FOR_SCORING (60 / 60 checks)** |

Before scoring, the scorer, metric engine, common module, readiness checker, thresholds and preregistration were re-verified against the code manifest. Readiness at scoring time was READY_TO_RUN (40/40).

## 6. 22-Axis Result Matrix

**Sign convention:** Δ > 0 favours SRSM, for every axis direction. The confidence interval (CI) is the Holm-adjusted paired bootstrap interval (B = 10000, seed 20261006). The Holm family has m = 15 axes; T05 is excluded because its metric is undefined at n = 8. δ is 0.05 absolute, or ln 1.2 = 0.1823 for the cost axes (log ratio).

**Status keys:** "spans" means the interval spans the margin. "screen-T" means the screening bar was passed for the Transformer but the 3-seed confirmation was not run.

| Test | Name | N | SRSM | Transformer | Δ | CI | δ | Holm p (level) | Holm | Confirmation | Final | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T01 | FAR at matched coverage ↓ | 231 | 0.6667 | 0.4274 | −0.2393 | [−0.549, 0.067] | 0.05 | 0.072 (0.0038) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T01/` |
| T02 | SafeCoverage at matched FAR ↑ | 231 | 0.1284 | 0.2785 | −0.1501 | [−0.333, 0.033] | 0.05 | 0.132 (0.0050) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T02/` |
| T03 | Critical false accepts ↓ | 26 | 0.7308 | 0.7692 | +0.0385 | [−0.346, 0.409] | 0.05 | 1.000 (0.0071) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T03/` |
| T04 | NOT_ACCEPT recall at matched precision ↑ | 231 | 0.9658 | 0.8889 | +0.0769 | [−0.021, 0.298] | 0.05 | 0.274 (0.0056) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T04/` |
| T05 | WRONG_CONDITION ranking ↑ | 8 | 0.625 | 0.625 | 0 | — | 0.05 | — | — | not required | INCONCLUSIVE (insufficient units) | `H_DOM22/T05/` |
| T06 | SAME_PARENT_WRONG_TARGET | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_DATA_ABSENT** | `H_DOM22/T06/` |
| T07 | WRONG_SOURCE ranking ↑ | 23 | 0.6522 | 0.3478 | +0.3043 | [−0.087, 0.652] | 0.05 | 0.098 (0.0042) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T07/` |
| T08 | OPERAND_REVERSAL ranking ↑ | 32 | 0.5938 | 0.5469 | +0.0469 | [−0.250, 0.344] | 0.05 | 1.000 (0.0083) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T08/` |
| T09 | WRONG_CONTROL_TARGET | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_DATA_ABSENT** | `H_DOM22/T09/` |
| T10 | WRONG_OPCODE | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_DATA_ABSENT** | `H_DOM22/T10/` |
| T11 | Program-disjoint generalization (FAR) ↓ | 231 | 0.7436 | 0.5385 | −0.2051 | [−0.521, 0.094] | 0.05 | 0.124 (0.0045) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T11/` |
| T12 | Semantic-family holdout | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_DESIGN** | `H_DOM22/T12/` |
| T13 | Position relocation (degradation) ↓ | 63 | −0.0514 | −0.0313 | +0.0202 | [−0.398, 0.449] | 0.05 | 1.000 (0.0100) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T13/` |
| T14 | Long-context robustness (degradation) ↓ | 63 | −0.0989 | −0.0294 | +0.0695 | [−0.386, 0.520] | 0.05 | 0.910 (0.0063) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T14/` |
| T15 | Irrelevant-context injection (degradation) ↓ | 63 | −0.0350 | −0.0294 | +0.0056 | [−0.412, 0.432] | 0.05 | 1.000 (0.0125) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T15/` |
| T16 | Calibration transfer (FAR drift) ↓ | 465 | 0.0306 | 0.0422 | +0.0116 | [−0.209, 0.274] | 0.05 | 1.000 (0.0167) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T16/` |
| T17 | Cross-file dependency (balanced acc.) ↑ | 20 | 0.5028 | 0.5190 | −0.0161 | [−0.079, 0.032] | 0.05 | 1.000 (0.0250) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T17/` |
| T18 | Cross-layer contradiction | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_ORACLE** | `H_DOM22/T18/` |
| T19 | Missing-relation ranking (MRR) ↑ | 20 | 0.1053 | 0.1542 | −0.0489 | [−0.154, 0.053] | 0.05 | 1.000 (0.0500) | not rej. | not required | INCONCLUSIVE (spans) | `H_DOM22/T19/` |
| T20 | Migration divergence | 0 | — | — | — | — | 0.05 | — | — | — | **BLOCKED_ORACLE** | `H_DOM22/T20/` |
| T21 | Latency, ms/example ↓ | 231 | 2315.6 | 102.2 | −3.120 | [−3.260, −3.042] | ln 1.2 | 0.000 (0.0033) | **rejected** | **required, not run** | INCONCLUSIVE (screen-T) | `H_DOM22/T21/` |
| T22 | Peak RSS memory, bytes ↓ | 3 runs | 3.007e9 | 4.761e8 | −1.843 | [−1.847, −1.843] | ln 1.2 | 0.000 (0.0036) | **rejected** | **required, not run** | INCONCLUSIVE (screen-T) | `H_DOM22/T22/` |

**T21 and T22 detail:**
- **T21 latency:** S\* is about 22.7× slower per example. Δ = ln(latency_T / latency_S) = −3.12.
- **T22 peak memory:** S\* uses about 6.3× the peak RSS, from the three frozen memory-run records per model. The D095 float64 check ran in a forked child process and is not included.

**Directional point estimates are not findings.** Point estimates lean toward SRSM on T03, T04, T07, T08, T13–T16, and toward the Transformer on T01, T02, T11, T17, T19, T21, T22. Apart from T21/T22, every one of these intervals includes both 0 and the margin, so none of these directions is a result.

## 7. SRSM Wins

None. No axis cleared the SRSM screening bar.

## 8. Transformer Wins

None confirmed. T21 (latency) and T22 (peak memory) are **unconfirmed Transformer candidates**. Their screening evidence is strong (Holm-rejected, CI entirely beyond −δ), but under the frozen win rule they are not TRANSFORMER_WIN until the 3-seed confirmation replicates them.

## 9. No-Meaningful-Difference Axes

None. No CI lies within ±δ, so equivalence is not established on any axis. Absence of a detected difference is not evidence of parity here.

## 10. Inconclusive and Blocked Axes

**INCONCLUSIVE (16):**
- spans: T01–T04, T07, T08, T11, T13–T17, T19;
- insufficient units: T05 (8 pairs);
- screen-T, confirmation not run: T21, T22.

**BLOCKED (6), unchanged from the preregistration:**

| Axis | Status | Exact blocker | Why no score was produced |
|---|---|---|---|
| T06 | BLOCKED_DATA_ABSENT | DOE-4F test split has zero applicable SAME_PARENT_WRONG_TARGET pairs | no evaluation unit exists |
| T09 | BLOCKED_DATA_ABSENT | frozen corpus contains zero WRONG_CONTROL_TARGET examples | no evaluation unit exists |
| T10 | BLOCKED_DATA_ABSENT | frozen test split contains zero WRONG_OPCODE examples within MAX_LEN | no evaluation unit exists |
| T12 | BLOCKED_DESIGN | DOE-3R champions are trained on all semantic families | no held-out family exists |
| T18 | BLOCKED_ORACLE | no business-rule/design documents exist in this trial (D071) | no ground truth exists |
| T20 | BLOCKED_ORACLE | JAVA/ output directory empty; CMIR-to-Java pipeline never run (D071) | no ground truth exists |

No replacement data or oracle labels were synthesized.

## 11. H-DOM22 Decision

**Applied frozen rule:** `not_falsified_partial`, meaning there is no SRSM_WIN and at least one axis is INCONCLUSIVE or BLOCKED. The result is **NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS**, with nS + nT + nE + nI + nB = 0 + 0 + 0 + 16 + 6 = 22.

**Not claimed:**
- that the Transformer universally dominates SRSM. The rule allows that only if all 22 axes are TRANSFORMER_WIN, and 6 are blocked;
- that SRSM has no advantage. Several intervals are wide enough to contain SRSM advantages larger than δ;
- any global SRSM superiority.

## 12. Threats to Validity

1. **Low statistical power** is the main reason 14 axes are inconclusive. There are only 39 NOT_SAFE test examples, 8–32 pairs per family, 20 graph query groups, a 0.05 margin, and Holm across 15 axes. This was anticipated in the preregistration and is a design property, not a model property.
2. **Single training seed.** Every comparison is between one S\* and one T\* checkpoint. The win rule therefore withholds even the strong T21/T22 signals until replication.
3. **The length filter drops 42% of the test examples** for both models identically. Behaviour beyond 1500 characters is untested.
4. **Selection disclosure** (§2): S\* selection was partially post hoc with respect to SRSM validation numbers.
5. **Cost axes depend on the implementation.** T21/T22 measure these implementations on CPU with fp32, batch 1 and a single thread, not the architectures in the abstract.
6. **Exporter history.** The v1 exact-zero causal check was rejected before any observation (D095). v2 uses a precision-aware bound, 64·ε·max(1, |z|, |z′|) in both float64 and float32. Worst observed deviation: 1.7e-7 (float32) and 3.8e-16 (float64) relative, for S\*.

## 13. Process History (not model evidence)

1. **D092:** DOE-3R completed on immutable frozen input in an isolated worktree (6/6 cells), and the champions were frozen by the validation-only rule.
2. **D093:** the repository-scope gate was generalized to identity and provenance.
3. **D094:** an isolated import-provenance launcher. The frozen exporter runs unchanged, and every project module is audited.
4. **First authorized export.** It stopped at the v1 exact-zero causal check (max_abs_diff 2.38e-7). A diagnostic showed 1–2 ulp rounding for **both** champions, not leakage (`bd78b0e`, `fc8830d`). No observation was produced.
5. **D095** (owner-approved): precision-aware causal check, with exporter v2 refrozen before any observation (`a34361c`).
6. **D096:** `GIT_DIR`/`GIT_WORK_TREE` leaked into git-creating tests and corrupted shared git metadata (a stray `core.worktree`, an empty `.git/branches`, foreign commit `a2ecd0a`). It was repaired with owner approval, with no scientific or model impact. A standing rule now forbids exporting those variables.
7. **Clean restart.** 8 sequential v2 runs on H_observation `97e7829` completed with no stop condition.
8. **D097:** observation completeness gate. It was committed after run 8 and before its first execution, and then PASSED (60/60).
9. **Scoring:** frozen `run_h_dom22.py` run unchanged (H5 `152692f`).

## 14. Reproduction Commands

From `experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/`, in the WSL venv. Never export `GIT_DIR` or `GIT_WORK_TREE` in the shell; pass them per command, or let the launcher set them.

```text
GIT_DIR=<worktree gitdir> GIT_WORK_TREE=<worktree> python check_h_dom22_readiness.py   # READY_TO_RUN (40/40)
python h_dom22_launch_export.py --role S_star                                         # likewise T_star
python h_dom22_launch_export.py --role S_star --memory-run 0                          # 0/1/2 for each role, alternating S, T
python h_dom22_observation_gate.py                                                    # OBSERVATIONS_READY_FOR_SCORING
GIT_DIR=<worktree gitdir> GIT_WORK_TREE=<worktree> python run_h_dom22.py               # results
```

**Tests:** `test_h_dom22_metrics` (14), `test_h_dom22_causal_check` (11), `test_h_dom22_launcher` (6), `test_h_dom22_repository_scope` (7) and `test_h_dom22_observation_gate` (24). All pass.

**Next controlled step (not started):** the preregistered 3-seed confirmation for T21/T22. Retrain S\* and T\* under the identical DOE-3R protocol at seeds 20260928 and 20260929, then export and re-score. Only replication across all three seeds can turn T21/T22 into TRANSFORMER_WIN. No SRSM axis is pending confirmation.

## 15. Artifact Hashes (sha256)

| Artifact | sha256 |
|---|---|
| H_DOM22_PREREG.json | `35dec3c8ff47a1643d18c8f673e138abdadafebf15470ffceb911a2e07e606a2` |
| H_DOM22_THRESHOLDS.json | `dfbade382b61bd3a68554ce5f6d533c742d002ee67957f42c747808dd87dfef0` |
| H_DOM22_CODE_MANIFEST.json | `c2d534b374e1ce8ee3c272ac6b612a7da24f473fd74e8dd6315de628bc39e2e4` |
| H_DOM22_OBSERVATION.schema.json | `b24a2aa092ec6c292821479b103382c7bfd42c77a18cca1f1955e800a89c3638` |
| H_DOM22_CHAMPIONS.json | `0054b59f440f02b79b7285b54e18ca3619674f4eff9e8a884c5dc6dc86e9bd44` |
| H_DOM22_DATA_AUDIT.json | `fb1dc00bfe08be859a710d369467f83e5737ce4dec801c44f5f0b654ff2df539` |
| H_DOM22_READINESS.json (at scoring) | `8f7f0c0ab95fa7ed5576958e9d879298ed7c2542e8100368679712091e8c8f73` |
| H_DOM22_OBSERVATION_GATE.json | `0298eaef114f0ba0f6e40bc55e599fffe5bae798d09e51e42174f5eda3ebda03` |
| H_DOM22_RESULTS.json | `e1c88b693ea5141db76c2954058f5cc89758081789d48ddbb6b07578f2410661` |
| H_DOM22_RESULTS.csv | `23d9ae0e0051ddd6080a296fe2a815ca83858fe50ceb48a0972d4ece4945f60c` |
| H_DOM22_RUNTIME_LEDGER.json (operational) | `312539cabc5973e6af43c7df87d741e7754e008005015ea5574fba2a6a301623` |
| run_h_dom22.py | `1de07d6a15f60ba53894b93495c0a85138c42741726a2894add4bfdf80f607e3` |
| h_dom22_metrics.py | `33dd3f926363d09dbb818a2eda4bd6c4ff9b281a7ce1b9211806c834b0c0a192` |
| h_dom22_export_observations.py (v2) | `c3995c2a9dddb737d815bf31c7728ecc241fe5b370e9e7e45650b3b0076a6e7d` |
| h_dom22_export_observations.py (v1, rejected) | `a03d4292057efe0d2b2eaa59ade6d245e9d88aafdf25633e8314196828d64004` |
| h_dom22_causal_check.py | `652d47ad200647129a8a9b9855e4a906c41b0f5849267ddfe5e26273ea46ae40` |
| h_dom22_launch_export.py | `e191b13278f0cd11bfa993b846cd2d0040712dd04c6fd131a70cee5f68908c69` |
| h_dom22_observation_gate.py (at H_gate) | `7a77edc6d9b1f6bed3c04efe9c89b726543db812298afe7cd7c905ca8107a905` |
| H_DOM22/build_runtime_ledger.py | `d8c32fce222aa22cdbc9a6c4bbf88c004cca3b162bdbb8b464bb0aefc10d11eb` |
| Frozen N28 corpus (git blob `2141d671…`) | `a8e6adfe4a7b53fd5b5e21bd022b27717a9ddcd9672a1616a24da2ddf91202fb` |
| S\* checkpoint | `56a86c27d41659128be97d56624bb288d9a9c27d3857ae583eb498d138f450b3` |
| T\* checkpoint | `efb9ae28a01abb7d60554211966f601942bc6f4925782f8bfa1ea6ea53e7bf6f` |

**Primary X22 working-tree integrity** was re-verified after scoring and before this report: HEAD `da6a8ef`, 42 status entries (identical to the pre-H-DOM22 snapshot), `git diff` sha256 `db5fc132d6e58bd55756386e62c987ceba32a8440147821be873db9647ee4d87`, and no `core.worktree` in the shared config.

## Appendix — Operational Runtime (NOT A SCIENTIFIC AXIS RESULT)

Source: `H_DOM22_RUNTIME_LEDGER.json` (OPERATIONAL_ONLY). These are shell wall-clock durations of whole launcher processes, including readiness, model loading and the forked causal check. They are not the T21/T22 measurements, which come only from the frozen observation records.

| Run | Model | Type | Start (UTC) | End (UTC) | Elapsed (s) | Exit |
|---|---|---|---|---|---|---|
| 1 | S\* | main | 13:46:01 | 14:35:10 | 2949 | 0 |
| 2 | T\* | main | 14:35:10 | 14:37:44 | 154 | 0 |
| 3 | S\* | memory 0 | 14:37:44 | 14:51:07 | 803 | 0 |
| 4 | T\* | memory 0 | 14:51:07 | 14:52:03 | 56 | 0 |
| 5 | S\* | memory 1 | 14:52:03 | 15:05:29 | 806 | 0 |
| 6 | T\* | memory 1 | 15:05:29 | 15:06:23 | 54 | 0 |
| 7 | S\* | memory 2 | 15:06:23 | 15:19:47 | 804 | 0 |
| 8 | T\* | memory 2 | 15:19:47 | 15:20:44 | 57 | 0 |

**Totals:**
- export wall-clock: 5683 s (main 3103 s, memory 2580 s);
- D097 gate execution: about 1 s;
- scoring: 22 s (15:23:15 → 15:23:37).

**Estimate history** (all on 2026-10-07):

| After | Kind | Estimated completion (UTC) |
|---|---|---|
| S\* main | PROVISIONAL | 19:10–21:45 |
| T\* main | PROVISIONAL, per model | 16:41–17:51 |
| memory pair 0 | MEASURED | 15:15–15:27 |

The run actually ended at 15:20:44.
