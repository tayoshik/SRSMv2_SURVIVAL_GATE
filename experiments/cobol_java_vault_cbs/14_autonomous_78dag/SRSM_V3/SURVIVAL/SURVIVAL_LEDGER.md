# SRSM Survival Gate — Research Ledger

Branch `experiment/srsm-survival-gate` (isolated worktree), started from H-DOM22 R2 `10b0a1f`.

**Status vocabulary:** CLOSED · SUPPORTED · CONTRADICTED · INCONCLUSIVE · BLOCKED · OPEN.

**Scope of diagnostics:** every diagnostic here uses the frozen Phase-1 champions S\*/T\* (seed 20260927) under the T21/T22 conditions: CPU, fp32, batch 1, 1 thread. Inputs come from the **validation** split only, and no label or score is read. None of it is an H-DOM22 result.

---

## SG01 — Phase-2 baseline freeze · CLOSED

- **Input:** H-DOM22 R2 artifacts.
- **Action:** hashed every baseline artifact into `SG01_BASELINE_FREEZE.json`.
- **Result:** the baseline is NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS, with nS 0, nT 2 (T21, T22), nE 0, nI 14, nB 6. This history is fixed and will not be rewritten.

## SG02 — T21 latency root cause · SUPPORTED (root cause identified)

- **Evidence:** `SG02_LATENCY_PROFILE.json` (torch.profiler, record_function labels on each SRSM stage, 6 validation length quantiles) and `SG02B_LAMINAR_AUDIT.json` (all 234 validation examples).
- **The two engines differ only in the attention submodule.** Embeddings, FFN, heads and layer norms are identical; non-attention time is about 45 ms for both at T=1369.
- **Both engines build dense [B,H,T,T] scores.** The SRSM docstring claims an "O(kN)" sparse attention, but the implementation materializes full T×T scores, masks, normalization and projection. The sparsity is only a mask.
- **Decomposition at T=1369:** T\* takes 195 ms and S\* 4877 ms, a gap of 4682 ms.

| Component | ms | Share of gap | Classification |
|---|---|---|---|
| RegularityMonitor causal tail-energy FFT | 4110 | 87.8% | **Architectural / algorithmic.** For each position t it computes an `rfft` over the whole prefix x[:, :t+1]: T sequential FFT calls per layer (5464 per forward), O(T² log T · D). The mechanism is **live**: forcing `is_laminar` = True changes the decision logits on 150 of 234 validation examples (max \|Δlogit\| 1.91). Layer 0 is only 49.8–100% laminar and layer 1 is 83–100%. |
| Attention diagnostics (entropy, max, leak, with `.item()` syncs) | 258 | 5.5% | **Avoidable implementation overhead.** Computed every forward and documented as "never used for any pass/fail gate". |
| Leray-Hopf projection | 138 | 2.9% | Mechanism cost (live SRSM component) |
| Shifted-L1 normalization | 128 | 2.7% | Mechanism cost (S\*'s normalization) |
| Renewal mask (Python loop over T) | 85 | 1.8% | Partly implementation overhead; exactly vectorizable |
| K41 bias | 16 | 0.3% | Mechanism cost |

- **Correction to D068.** D068's premise that `is_laminar` saturates at 100% does **not** hold for the trained S\*. The regularity → renewal path materially routes attention in layers 0–1.
- **Conclusion.** About 93% of the 22× gap is attributable to live SRSM mechanisms under their current exact definitions. At most about 7% (diagnostics plus the renewal loop) is removable by semantics-preserving optimization. If every SRSM mechanism except the dense core were removed, S\* would still be about 4.7× slower on validation (that removal is an ARCHITECTURE_CHANGE, measured only as a counterfactual). This counterfactual leaves out the regularity monitor and nothing else.
- **Open (SG10):** an *exact* skip of the per-prefix FFT using a Parseval upper and lower bound on Q(t). Output depends on Q only through `is_laminar` = (Q ≤ ε\*), so certifiably laminar or non-laminar positions need no FFT. The tightness of the bound is unmeasured.
- **Side finding:** inference mutates the `running_mean_q` / `running_var_q` buffers. Nothing reads them, so outputs are unaffected.

## SG03 — T22 memory root cause · SUPPORTED (root cause identified: implementation defect)

- **Evidence:** `SG03_MEMORY_RUNS.jsonl` (single-forward peaks), `SG03B_GROWTH.jsonl` (RSS over 80 sequential validation forwards) and `SG03C_K41_BOUNDED.json` (equivalence check).
- **Same parameters.** Both models have 14.9 MB of parameters and about 250 MB RSS after load.
- **Single forward at T=1369:** peak RSS is 727 MB for S\* and 381 MB for T\*, about **1.9×**. The regularity FFT adds little to the peak (forced-laminar gives 708 MB). glibc allocator retention adds about 105 MB.
- **Accumulation.** Over sequential forwards S\* RSS grows steadily, by about 8 MB per example (446 → 1075 MB over 80 examples). T\* stays flat at about 300 MB.
  - The growth is unchanged with the regularity monitor bypassed and with glibc malloc constrained, so it is neither the FFT nor the allocator.
- **Root cause: the unbounded K41 bias cache.** `K41ScalingBias.precompute_bias` stores one [1,1,T,T] fp32 bias per distinct T in `self._cache`, with no bound. There is one K41 instance per block, so 4 in total.
  - Over the T22 workload (231 test examples, 155 distinct lengths), the cache reaches Σ T²·4 B ≈ 550 MB per instance, or **≈ 2.2 GB** for all 4.
  - 2.2 GB plus the ≈ 0.73 GB single-forward peak gives ≈ 2.9 GB, matching the measured S\* T22 value of 3.01 GB.
- **Classification.** About 73% of S\*'s T22 peak is an **implementation defect** (unbounded cache), not intrinsic SRSM state. The intrinsic single-forward ratio is about 1.5–1.9×.
- **Exact fix (SEMANTICS_PRESERVING_IMPLEMENTATION_OPTIMIZATION).** Keep one bias at the largest T seen and slice the leading [T,T]. The bias depends only on |i−j|.
  - Verified on 60 validation examples: decision logits **bitwise identical 60/60**, bias tensors bitwise identical.
  - Cache size after 60 examples: 628 MB originally versus 28.6 MB bounded.
- **The frozen Phase-2 T22 result (6.3×) stands as a measurement of the original implementation.** An optimized implementation would be a new result.

## SG04 — T07 dataset expansion feasibility · SUPPORTED (feasible, with a strong limitation)

- **Pseudo-replication (hostile-review finding).** The H-DOM22 T07 "23 test pairs" are **3 independent mutation pairs** (EX-002472/002481/002475) rendered under up to 8 factorial conditions. The validation pairs are 4 base pairs × factor renderings, 16 in total. The Phase-1 bootstrap treated the 23 renderings as independent units. **The SRSM-favouring T07 point estimate (+0.30) therefore rests on about 3 independent mutations.** The same structure affects T05, T08 and T13–T15.
- **Expansion.** The N26 generator (`make_wrong_source_negative`: substitute a different real field of the same program as the source operand, under a fixed seed) sampled only 10% of eligible positives. Held-out eligible ACCEPT positives with a `source_operand` that fit within MAX_LEN number:
  - test: **42**, from 3 programs (EOMPROC0 21, HOLDCALC0 17, CTRFIL0 4);
  - validation: **22**, from 3 programs (TXNPOST0 16, FEECALC0 3, SARFIL0 3).

  Applying the identical generator rule to all of them keeps the task definition unchanged. The oracle is deterministic by construction.
- **Not usable:** the train split, since its programs' paragraphs occur in the training smoke set (program-disjointness).
- **Power** (paired binary ranking, 95% interval, δ 0.05): n = 42 detects Δ ≳ 0.25; n = 64 detects Δ ≳ 0.20.
- **Hard limit:** only 6 held-out programs, and 21 of the 42 test units come from one program. Program-level generalization is weak, so the analysis must report a program-clustered bootstrap alongside the unit-level one.
- **Seeds:** S\*/T\* at 3 seeds already exist (D098), so a replicated test needs no new training.
- **Readiness:** a T07X preregistration is draftable (SG07).

## SG05 — T18 oracle design · BLOCKED as originally defined; OPEN as a constructed cross-layer consistency task

- **No business-rule or design layer exists** (the D071 blocker stands for T18 as defined).
- **IR22 boundary registry (32 boundaries):** PENDING 17, CLOSED 5, BLOCKED_EXTERNAL 4, PARTIAL 2, NOT_APPLICABLE 2, OPEN 2. Only 8 have any inputs.
  - The CLOSED boundaries are deterministic composite mappings from the same COBOL-derived Semantic Fact Graph (L03) to data attributes (L07, 581), high-level records (L06, 119), arithmetic and rounding (L09, 1626), compound conditions (L08, 619) and control flow (L10).
- **Executed evidence beyond COBOL↔CMIR** (which is already the T01–T04 base task): only the DOE-7C Java pilot, a handful of units in one CALL cluster.
- **Possible construction:** cross-layer contradictions defined by deterministic consistency rules between two CLOSED layers derived from the same statement. For example, an L09 rounding or scale fact that contradicts the L07 PIC scale of the same field. The positives would be the real mapped facts; the negatives single-fact corruptions checked by the rule.
  - This is a **new task definition**, not T18 as preregistered.
  - Like SG06, it needs a new multi-layer input format, so both architectures would have to be trained on it.

## SG06 — T20 oracle design · OPEN (groundable in principle; requires new construction and training)

- **Toolchain present in WSL:** GnuCOBOL 3.1.2 and OpenJDK 21.
- **Precedent:** D076 verified Java units by **differential execution** against compiled COBOL (`oracle_audit_callers.cob`, `verify_move_semantics.cob`, `verify_decimal_semantics.cob`). That is a deterministic oracle, not AI judgment.
- **Scale today:** only a few Java units exist (DOE-7C), too few for a benchmark.
- **Viable path, all deterministic:** statement-level COBOL→Java pairs for MOVE/ADD/SUBTRACT/COMPUTE, with a correct translation and targeted divergent variants (decimal truncation versus rounding, PIC width/padding, sign handling, wrong field mapping). Each pair is labelled by executing the COBOL and Java harnesses on input vectors. Splits are program-disjoint.
- **Cost:** a new input language means tokenizer and vocabulary changes, so **both architectures must be trained on a new task** (development, validation and test splits). That is a new experiment requiring its own preregistration and on the order of hours of training per architecture and seed.

## T06 / T09 / T10 · OPEN

- **T10** (WRONG_OPCODE) and **T06** (SAME_PARENT_WRONG_TARGET): N26 generators exist, so held-out expansion is possible in the same way as T07.
- **T09** (WRONG_CONTROL_TARGET): the generator is NOT_YET_IMPLEMENTED, and a new mutation definition would be needed (the N15 CALL graph or N23 PERFORM targets could ground it).

## SG07 — T07X (WRONG_SOURCE, expanded) · INCONCLUSIVE (frozen `SG07_T07X_RESULT.json`)

- **Setup:** preregistered (`62dab08`) before generation. 42 independent test base units in 3 programs, plus 18 validation units in 3 programs. Leakage audit 8/8 passed. Renderer fidelity 7/7 byte-identical.
- **Test Δ (S−T pairwise accuracy):** +0.048 / +0.071 / 0.000 at seeds 20260927 / 28 / 29. The screening CI is [−0.167, +0.262] and the bootstrap p versus the margin is 1.0. Leave-one-program-out signs flip with seed and program.
- **Validation (secondary):** +0.083 / −0.167 / −0.167.
- **Conclusion: CONTRADICTED** for the hypothesis that H-DOM22 T07's +0.30 reflects an SRSM capability. That signal rested on 3 independent mutations and does not replicate at the independent-unit level.

## SG08 — T06X (SAME_PARENT_WRONG_TARGET) · INCONCLUSIVE (frozen `SG_T06X_RESULT.json`)

- **Setup:** 103 independent test units in 4 programs, plus 70 validation units. Audit 8/8 passed. Fidelity 46/46.
- **Test Δ:** −0.039 / 0.000 / −0.010. The screening CI is [−0.184, +0.117].
- **Both models are near chance** (pairwise accuracy 0.46–0.52): a floor effect. Neither architecture demonstrates this capability. Equivalence (90% CI within ±0.05) is also not shown.

## SG09 — T10X (WRONG_OPCODE) · BLOCKED (dataset construction, before any score)

- **Audit failure:** `no_duplicate_negative_text`. Two statements of one paragraph mutate to the same opcode, giving dependent units (one such case in test, one in validation).
- **No post-hoc exclusion was added.** Even with deduplication there would be about 10 test units, 8–9 of them from EOMPROC0, which was pre-declared as unable to satisfy the dominant-program rule.

## Family and Survival Gate state

- **Holm family {T07X, T06X, T10X}:** all screening p = 1, no rejection.
- **Confirmed SRSM capability wins: 0.** Confirmed Transformer capability wins: 0.
- **State: SURVIVAL_GATE_PENDING_ABLATION.** Neither PIVOT nor FREEZE may be chosen yet. FREEZE additionally requires the *measured* semantics-preserving optimized latency (SG10–SG12), and PIVOT requires a preregistered mechanism-ablation program (SG16).
