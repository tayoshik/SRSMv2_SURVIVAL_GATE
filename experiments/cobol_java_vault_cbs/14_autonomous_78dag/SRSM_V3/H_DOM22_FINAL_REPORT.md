# H-DOM22 Final Report — SRSM vs Transformer, 22-Axis Falsification

Program: H-DOM22 (D069) · Report date: 2026-10-06 · Branch: `experiment/cobol-java-78dag-autonomous`
Commits: A `c436f63` prereg · B `b5c7af5` thresholds+readiness · C `432c2b5` evaluation code · D `bf42e46` readiness record · E `71a04ab` results · F (this report)

---

## 1. Executive Result

**STATUS = BLOCK_RUN · reason = CHAMPIONS_NOT_FROZEN · H-DOM22 = NOT_EVALUATED**

No axis was scored. The admission gate (master instruction §2) failed: DOE-3R, the preregistered source of the frozen champions S\* and T\*, has completed only 3 of its 6 cells, and **no Transformer cell has ever run**. No other checkpoint was substituted.

| SRSM wins | Transformer wins | No difference | Inconclusive | Blocked | Sum |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 22 | 22 |

Everything that does not depend on trained champions is complete, committed and frozen: preregistration, thresholds, a fail-closed readiness checker, a model-free data/leakage audit, one shared metric engine, an observation exporter, an evaluation driver and unit tests. Once DOE-3R finishes on the frozen corpus and a champion manifest is written, the run needs no further design decisions (§12).

Nothing in this report is evidence for or against SRSM or the Transformer.

## 2. Frozen Models

| Role | Required source | State on 2026-10-06 |
|---|---|---|
| S\* | best DOE-3R SRSM cell by the preregistered validation-only rule | **not frozen**: candidates `SRSM_FIXED_SOFTMAX_k16`, `_k32`, `SRSM_FIXED_SOFTMAXFREE_k16` complete; `SRSM_FIXED_SOFTMAXFREE_k32` has a checkpoint but no recorded result (training state incomplete) |
| T\* | best DOE-3R `TRANSFORMER_CONTROL` cell by the same rule | **not frozen**: neither `TRANSFORMER_CONTROL_k16` nor `_k32` has a checkpoint or a result |

- **Selection rule** (`H_DOM22_PREREG.json → champions.selection_rule`, status NEW_PREREG_SELECTION_RULE): within each architecture family, on the **validation split only**, minimize FAR, then maximize ACCEPT precision, then balanced accuracy, then prefer the smaller k. The rule is identical for both families.
- **Disclosure**: validation metrics of the three completed SRSM cells were visible when the rule was written. No Transformer result existed, so no comparative difference could be seen.
- **Not substituted**: `bootstrap_step_*` Transformer checkpoints, X22 Stage-2 variants (X05–X12) and N29-SAFE-01 are not S\*/T\* and were not used.

## 3. Fairness Audit

The fair-match contract is preregistered in `H_DOM22_PREREG.json → fair_match`:
- **Same for both models**: dataset, split, character tokenizer, two-stage objective, 1500-character input limit (skip for both, no truncation), 5-epoch × 686-example training budget, seed 20260927, identical evaluation examples, candidates and labels, one score definition s(x) = P(NOT_SAFE), CPU fp32 batch 1, and one metric implementation.
- **Architecture-essential differences** (recorded, not removed): the attention module (SRSM attention with K41/Leray-Hopf and a normalization variant vs `FixedWindowCausalAttention`), the parameter count, and the SRSM renewal machinery (fixed/neutralized per D068).
- The Transformer control stays a plain fixed-window causal attention with no SRSM machinery. S\* stays the frozen SRSM.

The exporter enforces the following and stops on any failure:
- checkpoint sha256
- frozen-corpus sha256
- vocab sha256
- completed 5-epoch state
- NaN/Inf
- a causal-mask check (appending a suffix must leave the decision logits unchanged)

The driver also stops if the two models' unit sets, labels or exporter headers differ.

**Not verified yet** (requires champions): parameter counts, the causal check on the actual T\*/S\*, and hardware parity on the run host.

## 4. Dataset/Split Audit

Source: `H_DOM22_DATA_AUDIT.json` (model-free).

**The DOE-3R-frozen corpus is intact, but the working tree has drifted.**
- The committed N26/N28 blobs (`9a96d46…`, `2141d67…`) reproduce the DOE-3R manifest exactly: sha256, 2688 lines, split counts 1905/385/398, family counts, smoke-set ids, and the 97-character vocabulary hash.
- The working-tree `FACT_GRAPH/N26`/`N28` (2709 lines, from the later X22 work stream) do **not** match the freeze.
- H-DOM22 therefore reads the corpus only from the pinned git blobs.
- **Hazard**: `n29_doe3r_screening.py` reads the working tree, so resuming DOE-3R now would train the missing cells on a different dataset. This is readiness blocker 4.

| Leakage check | Count |
|---|---|
| Program overlap train/val/test | 0 / 0 / 0 |
| Source-anchor (program, paragraph) overlap | 0 |
| Exact rendered text shared across splits | 0 |
| Evaluated DOE-4F pair texts in training smoke set / train / validation / other-split pairs | 0 / 0 / 0 / 0 |
| Non-applicable DOE-4F pair texts shared across splits | 1 (excluded by the preregistered pair filter) |
| Identical text with conflicting labels | 10 groups (76 train rows, 7 validation rows, **0 test rows**); retained, since no remediation is preregistered |
| Graph (DOE-5G) records in training data | 0 (zero-shot for both models) |

**Evaluable units within MAX_LEN 1500**:
- Classification: test 231 of 398 (192 SAFE, 39 NOT_SAFE) and validation 234 of 385.
- Critical semantic families in test: 26.
- DOE-4F applicable test pairs: 63 (WRONG_CONDITION 8, WRONG_SOURCE 23, OPERAND_REVERSAL 32, SAME_PARENT_WRONG_TARGET 0).
- DOE-5G: 916 of 1810 records, 20 query groups.

## 5. 22-Axis Result Matrix

Full table: `H_DOM22_RESULTS.csv` / `.json`. Per-axis files: `H_DOM22/Txx/{config,evidence}.json`, `run.log`. Every axis below is **BLOCKED** by the global gate (CHAMPIONS_NOT_FROZEN). The last column lists any additional gate that would still apply after the champions are frozen.

| Test | Name | Units available | δ | Status | Additional gate after champions exist |
|---|---|---|---|---|---|
| T01 | FAR at matched coverage | 231 | 0.05 | BLOCKED | — |
| T02 | SafeCoverage at matched FAR | 231 | 0.05 | BLOCKED | — |
| T03 | Critical false accepts | 26 | 0.05 | BLOCKED | — |
| T04 | NOT_ACCEPT recall at matched precision | 231 | 0.05 | BLOCKED | — |
| T05 | WRONG_CONDITION ranking | 8 pairs | 0.05 | BLOCKED | LOW_N (< 10): would be INCONCLUSIVE |
| T06 | SAME_PARENT_WRONG_TARGET | 0 | 0.05 | BLOCKED | BLOCKED_DATA_ABSENT (no applicable test pairs) |
| T07 | WRONG_SOURCE | 23 pairs | 0.05 | BLOCKED | — |
| T08 | OPERAND_REVERSAL | 32 pairs | 0.05 | BLOCKED | — |
| T09 | WRONG_CONTROL_TARGET | 0 | 0.05 | BLOCKED | BLOCKED_DATA_ABSENT (none in the corpus) |
| T10 | WRONG_OPCODE | 0 | 0.05 | BLOCKED | BLOCKED_DATA_ABSENT (none in test within MAX_LEN) |
| T11 | Program-disjoint generalization | 231 | 0.05 | BLOCKED | not independent of T01 (split already program-disjoint) |
| T12 | Semantic-family holdout | 0 | 0.05 | BLOCKED | BLOCKED_DESIGN (champions trained on all families) |
| T13 | Position relocation | 63 pairs | 0.05 | BLOCKED | — |
| T14 | Long-context robustness | 63 pairs | 0.05 | BLOCKED | — |
| T15 | Irrelevant-context injection | 63 pairs | 0.05 | BLOCKED | — |
| T16 | Calibration transfer | 234 + 231 | 0.05 | BLOCKED | — |
| T17 | Cross-file dependency | 20 groups | 0.05 | BLOCKED | — |
| T18 | Cross-layer contradiction | 0 | 0.05 | BLOCKED | BLOCKED_ORACLE (no business-rule/design documents, D071) |
| T19 | Missing-relation ranking | 20 groups | 0.05 | BLOCKED | — |
| T20 | Migration divergence | 0 | 0.05 | BLOCKED | BLOCKED_ORACLE (no Java output / CMIR-to-Java run, D071) |
| T21 | Latency | 231 | ln 1.2 | BLOCKED | — |
| T22 | Peak memory | 3 runs | ln 1.2 | BLOCKED | — |

No Δ, confidence interval or effect size exists for any axis. Figures (§44: Δ chart and FAR/SafeCoverage frontier) were **not generated**, because there is no data to plot. An empty chart would imply a measured parity that does not exist.

## 6. SRSM Wins

None. No axis was evaluated.

## 7. Transformer Wins

None. No axis was evaluated.

## 8. No-Meaningful-Difference Axes

None. No axis was evaluated.

## 9. Inconclusive/Blocked Axes

All 22 are BLOCKED (CHAMPIONS_NOT_FROZEN). Global blockers from `H_DOM22_READINESS.json` (28 checks, 24 passing):
1. `doe3r_screening_complete`: 3/6 cells. Missing `SRSM_FIXED_SOFTMAXFREE_k32`, `TRANSFORMER_CONTROL_k16`, `TRANSFORMER_CONTROL_k32`.
2. `doe3r_checkpoints_present`: no checkpoint for either Transformer cell.
3. `champion_manifest_present`: `H_DOM22_CHAMPIONS.json` cannot be written before DOE-3R completes.
4. `doe3r_runner_corpus_not_drifted`: the DOE-3R runner would train the missing cells on the drifted working-tree corpus.

Even with champions, six axes stay blocked (T06, T09, T10 data absent; T12 design; T18, T20 oracle absent) and T05 is expected to be INCONCLUSIVE (8 pairs). **At most 15 axes can ever be scored under the current frozen data.** That ceiling was fixed before any result existed.

## 10. H-DOM22 Decision

Derived mechanically by `h_dom22_metrics.decide`: **NOT_EVALUATED** (nB = 22).

H-DOM22 is neither falsified nor supported. In the hypothesis ledger it stays ACTIVE (status unchanged since D069).

Under the preregistered rules, the strongest result available even after a complete run is either FALSIFIED (any SRSM_WIN) or NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS. "Transformer dominates all 22" is unreachable, because ≥ 6 axes are blocked by data/oracle/design.

## 11. Threats to Validity

1. **Test numbers already exist on disk.** The DOE-3R runner computes and stores test-split metrics for every completed cell (`DOE3R_screening_result.json`, untracked). They were not read for this work. The readiness checker selects champions from validation only, but anyone inspecting that file could see SRSM test numbers before T\* exists.
2. **The completed cells' training data is attested only by timing.** They finished on 2026-09-30, before the X22 corpus change. The screening result records no training-corpus hash. The champion manifest must attest `training_corpus_sha256`, and the checker enforces it.
3. **Degenerate validation behaviour.** Two completed SRSM cells accept every validation example (validation FAR = 1.0). Matched-operating-point axes remain well defined because they use the continuous score, but such models may produce ties. Ties are broken deterministically by example id.
4. **Low statistical power.** Only 39 NOT_SAFE test examples, 8–32 pairs per family and 20 graph query groups. With δ = 0.05 and Holm across up to 15 axes, most scored axes are likely to end INCONCLUSIVE rather than as wins. This is a design property, not a result.
5. **Single screening seed.** Any win requires retraining both champions at seeds 20260928 and 20260929 (D069 Phase 6), and that protocol is not yet run.
6. **The length filter drops 42% of test examples** for both models identically (no truncation, by the DOE-3R contract). Long-context behaviour beyond 1500 characters is not tested.
7. **Line endings.** Frozen hashes are over LF files. A re-checkout with CRLF conversion would make the checker block (fail-closed); it would not silently pass.
8. **Selection rule written after SRSM validation numbers were visible** (§2 disclosure).

## 12. Reproduction Commands

From `experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/`:

```text
python h_dom22_data_audit.py                 # model-free audit -> H_DOM22_DATA_AUDIT.json
python check_h_dom22_readiness.py            # prints READY_TO_RUN | BLOCK_RUN -> H_DOM22_READINESS.json
python test_h_dom22_metrics.py               # 14 unit tests (synthetic fixtures only)
python run_h_dom22.py                        # 22-axis results (all BLOCKED while BLOCK_RUN)
```

To unblock (each step needs its own decision-log entry; none was done here):
1. Restore the frozen corpus for DOE-3R. The runner reads the working tree, so first set aside the X22 corpus changes, then `git show HEAD:<FACT_GRAPH>/N26…` / `N28…`. The X22 work stream owns those working-tree changes; they were not touched.
2. Resume `11_tools/n29_doe3r_screening.py` (WSL venv) until all 6 cells are complete.
3. Write `H_DOM22_CHAMPIONS.json` for the validation-selected cells. It must contain the checkpoint sha256, config sha256, parameter count and training-corpus sha256, and the checker recomputes the selection.
4. `check_h_dom22_readiness.py` → READY_TO_RUN, then in WSL: `h_dom22_export_observations.py --role S_star`, `--role T_star`, plus `--memory-run 0/1/2` for each role.
5. `python run_h_dom22.py`. For any axis that passes the screening bar, retrain both champions at seeds 20260928/20260929, export, and rerun.

## 13. Artifact Hashes (sha256)

| Artifact | sha256 |
|---|---|
| H_DOM22_PREREG.json | `35dec3c8ff47a1643d18c8f673e138abdadafebf15470ffceb911a2e07e606a2` |
| H_DOM22_THRESHOLDS.json | `dfbade382b61bd3a68554ce5f6d533c742d002ee67957f42c747808dd87dfef0` |
| H_DOM22_CODE_MANIFEST.json | `0dc5bddd1b0a1a60626b29df76167241018148a31bdf095c6cc737354272edc8` |
| H_DOM22_OBSERVATION.schema.json | `b24a2aa092ec6c292821479b103382c7bfd42c77a18cca1f1955e800a89c3638` |
| H_DOM22_READINESS.json | `1c908f67cc30d99626469ed3864162015c5a40eb13e8b477883481fb692a1044` |
| H_DOM22_DATA_AUDIT.json | `ac201354ad97f838c8c3d7aadd2053b6f51b29e5e9383ae50b6715bb52a6245c` |
| H_DOM22_RESULTS.json | `9419efd2966367258952b1759d022eb27f5371b10a112cafc088739e15b1438e` |
| H_DOM22_RESULTS.csv | `ef4097b7f98d9a9e8c8f2ef3cb1bf2964e85a2fa962895b87e75a91a230a70ed` |
| Frozen N28 corpus (DOE-3R; git blob `2141d671…`) | `a8e6adfe4a7b53fd5b5e21bd022b27717a9ddcd9672a1616a24da2ddf91202fb` |
| Frozen N26 corpus (DOE-3R; git blob `9a96d46a…`) | `c546f62aafc3a497dd855df9e43efd2434f300c22391fca9076a57c4b1dd6a5d` |
| Tokenizer vocabulary | `36b9665ba1535ca15332b4797934e71238f3748f34dcf976ed14c4a53c4c9ce2` |
| Smoke-set example ids | `fb2c28791c698d59a6f4f9fcdf95752658b486dd68c9c8a45d7384843b33c72e` |
| DOE3R_dataset_freeze_manifest.json | `c4bd71d0d8c6b11b1cfe4eabe188c8407a9196b9b48fd23382c6b4059bab5a8a` |
| DOE3R_screening_result.json (untracked; validation fields only were read) | `bec156088e5df757d4700a1e81eb156d55365cb529792d7e5d9465df4f711d69` |
| DOE4F_stage1_dataset.jsonl | `b3a3a75d1f245f73ec18fefa47640e41db7d21698a1563f8d99c6bf70bf1fc83` |
| DOE5G_g17_g19_dataset.jsonl | `2171477d1d149ac083eadbb75a379ac6bdc36925acc637abea6a0ae424a6af39` |
| n29_doe3r_screening.py | `0650893bbc732f2b0171e2233065cfd3c77b25037a9c6e7bcf7e5d36b9bf0dbd` |
| n29_transformer_control_attention.py | `0ce909a326d238f1cc67e6ad24f8e48fdf583daaa4d7d86faff8eeb601afa20a` |
| Checkpoint SRSM_FIXED_SOFTMAX_k16 (not a champion) | `225b7c3623270171d2d41caaba154e861c532cc0f627820c94439ffb0be6e018` |
| Checkpoint SRSM_FIXED_SOFTMAX_k32 (not a champion) | `18f16022f9a02d70e7fb08c181ee76f66308f4c7d8594c364cc6ffcac9a1200b` |
| Checkpoint SRSM_FIXED_SOFTMAXFREE_k16 (not a champion) | `56a86c27d41659128be97d56624bb288d9a9c27d3857ae583eb498d138f450b3` |
| Checkpoint SRSM_FIXED_SOFTMAXFREE_k32 (incomplete training state) | `6770a66f61520ecbd3f9da3e3929c1642bc2eda87b8358c9b27b0a741cba70c1` |

The per-file evaluation-code hashes are in `H_DOM22_CODE_MANIFEST.json`.

## 14. What Has NOT Been Proved

- **No comparison**: nothing about SRSM versus the Transformer on any of the 22 axes. No model was run and no Δ exists.
- **Not falsified**: H-DOM22 has not been falsified.
- **Not supported**: no evidence of Transformer dominance, partial or universal.
- **No claim about SRSM**: that SRSM has, or lacks, any capability advantage, specialist or general.
- **Not achievable here**: "Transformer universally dominates SRSM", even after a complete run, because at least 6 axes are blocked by data, oracle or design.
- **Cells never compared**: the three completed SRSM cells have validation metrics, but none was compared with any Transformer. Those metrics are not H-DOM22 evidence.
- **Earlier negative evidence**: the negative renewal-routing results (D058/D061/D064/D066) are neither strengthened nor weakened by this work.
- **Exporter on real champions**: it has only been verified to refuse to run while blocked.
- **Statistical behaviour on real data**: the unit tests use synthetic fixtures only.
