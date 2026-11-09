# EV02 — Weakness Ledger

**Status values:** OPEN / SUPPORTED / CONTRADICTED / FIXED / UNRESOLVED.

**Sources:**
- H-DOM22 (R2: nS 0, nT 2, nE 0, nI 14, nB 6);
- Survival Gate (SG02/SG03 profiling; T07X / T06X INCONCLUSIVE, T10X BLOCKED);
- NICHE Stage A;
- SF2 development log;
- ARH Stage A v1 (MIXED);
- DOE-N1 preparation (smoke latencies);
- `ARCHITECTURE_MAP.md`.

| ID | Arch | Observed symptom | Reproduction | Root-cause confidence | Mechanism implicated | Possible intervention | Expected benefit | Risk | Cost | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| W01 | S\* | Reach without selection: S\* never beats T_local / T_global on ARH v1; collapses on E06 | ARH v1 `RESULTS/`; NICHE hostile review | high | event selection by laminarity + recency (`renewal_kernel.py`), independent of content | learned semantic salience | far evidence selected by content | — | — | **FIXED by SF2** (E06: 100% content-following) |
| W02 | S\* | Prefix-FFT regularity dominates runtime | SG02/SG03 profile | high | `RegularityMonitor` causal prefix FFT, O(T² log T·D) | streaming regularity | cost | changes semantics | — | **FIXED by SF2** (new semantics) |
| W03 | S\* | Events beyond the k-th most recent laminar event are unreachable | N00 receptive-field audit | high | last-k recency renewal | content-based top-k | reach | — | — | **FIXED by SF2** |
| W04 | SF2 | Sparse access implemented densely: SF2 is slower than T_global (ARH v1 E06 40 vs 15 ms; DOE-N1 smoke at 1443 positions 4.6 s vs 0.5 s) | `ARCHITECTURE_MAP.md` fact 1; smoke log | high (code) | dense [B,T,T] candidate / top-k, dense EMA matrix, dense state kernel | streaming top-k + gather attention + recurrent EMA / state (same function) | Success B (sparse-access cost niche) becomes possible | implementation-equivalence bugs | none | SUPPORTED |
| W05 | SF2 | Query-independent salience: all queries share one far-key ranking | code (`allowed_mask`) | high (code); behavioural impact unknown | sal_j = ⟨a, h_j⟩ | query-conditioned selection score | subject- or query-specific retrieval under near-miss distractors | becomes a "top-k Transformer" (loses SRSM identity); cost | +O(T·k·r) | OPEN |
| W06 | SF2 | Unselected relevant keys get no gradient; learnability depended on initialisation (v0 E02 0.50 → v1 0.77) | SF2_DEV_LOG | medium | hard top-k + bias only on selected keys | stochastic or soft exploration of selection; straight-through | faster / more reliable learning of far selection | noise | small | OPEN |
| W07 | SF2 | Far mass is a global scalar: no retrieval-on-demand | code (`far_gate`) | high (code) | `sigmoid(far_gate)` shared by every row | per-query gate from local confidence (uncertainty-triggered retrieval) | fewer irrelevant remote interactions; abstention | gate collapse | tiny | OPEN |
| W08 | SF2 | State-channel write gate ignores whether the event changes the latent state | code (`state`) | medium | g_t = sigmoid(W_g h_t)·laminar_t | admission by predicted state change | path dependence / recovery | — | small | OPEN |
| W09 | SF2 | Sign of evidence = sign of the raw q·k score, not semantic polarity | code (`normalize`) | medium | signed channel = raw / ‖raw‖₁ | explicit support / opposition channels with a learned polarity head | contradiction handling (Factor C) | — | small | OPEN |
| W10 | SF2 | All-on E02 0.77 while single mechanisms reach 0.97–1.00: mechanisms interfere | SF2_DEV_LOG | medium | joint initialisation / optimisation of C+E+G | gate mechanisms by learned use; single-cause variants | attribution | — | — | OPEN |
| W11 | all | lr 1e-3 collapses to constant output; H-DOM22 champions were trained at 1e-3 (S\* val BA 0.488) | NICHE-D2 | high | optimiser setting | fixed by NICHE-D2 protocol (lr 1e-4) | — | — | — | FIXED (training protocol, not architecture) |
| W12 | S\* | No local window: reading multi-character events depends on laminarity | code | medium | renewal mask = self + events only | — (fixed in SF2 by a local window) | — | — | — | FIXED by SF2 |
| W13 | SF2 | Selection is made from the layer input at layer 1: before mixing, h_j carries only the character and position, so salience cannot express "the event about subject X" | code + reasoning | medium | salience on raw early representations | selection after local event composition (event-level pooling, then salience) | event-level rather than character-level selection | — | small | OPEN |
| W14 | SF2 | Exactly k = 16 far keys at every position and in every context | code | medium | fixed top-k | adaptive k | cost on easy items; recall on hard items | — | — | OPEN |
| W15 | SF2 | Slow early learnability: Evolution dev task (363 positions) val stayed at majority 0.46 for 4 epochs while loss fell; T_global reached 0.56 | `RUNS/EV_SF2.log`, `GEN1B_PROTOCOL.md` | medium | top-k selection + far gate init −4 + signed mix: far paths start nearly closed (W06) | longer minimum budget (protocol, gen-1b); architecturally: exploration on selection (H07), adaptive gate (H03) | determines whether SF2 descendants can be evaluated at all | — | — | OPEN |

**W15 qualification (2026-10-13, RL-010a; the row above is unchanged).** Under the gen-1b budget, SF2's validation does not stay *at* majority. After epoch 1 it falls *below* majority (0.30–0.46) while its training loss falls (1.21 → 0.97), and T_LOCAL and S\* do the same. The symptom is a generalisation failure at 1024 examples, not slow start-up. The EV dev validation set (n = 82, SE ≈ 0.055) is too small to separate arms reliably. Whether W15 survives at 8192 examples is tested by RL-010a (H24).

**W15 update (2026-10-15, RL-010a).** At 8192 examples (DOE-N1), SF2's validation rises from 0.49 to 0.75 by epoch 3 (majority 0.507). W15 is **resolved by data scale** (training data, not an architecture fix). It does not appear at N1 scale. At 1024 examples it remains a property of the small-data regime, so it applies to every Evolution verdict made there (RL-011).

## Generation 3 additions (2026-10-30; sources: DOE-N2-A final report R1, DOE-L Stage 1, SF2 source re-audit EV-02)

| ID | Arch | Observed symptom | Reproduction | Root-cause confidence | Mechanism implicated | Possible intervention | Expected benefit | Risk | Cost | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| W16 | all | The shortcut-free twin task is learned by no architecture: N2-A all 10 arm-seeds collapse; DOE-L Stage 1 T_GLOBAL 0 / 8 regimes (data ×4, curriculum, lr ×4, budget ×2), far pair-AUC 0.49–0.52; **GEN3 MT-SUBJ run 2b (183 tokens, 30 events): T_GLOBAL far acc 0.379 vs majority 0.371 (query first 0.394 vs 0.351) — reproduced on a micro-task** | `DOE_N2/FINAL_REPORT.md` §2; `POST_N2/DOE_L/STAGE1_RESULTS.json` | high (behaviour); cause unknown | task + single end-position label (credit assignment over 1,443 positions, 2 relevant lines of 240, near-miss IDs, identical marks) | diagnostic microtasks of graded difficulty; auxiliary retrieval supervision (DX-1) | an informative development task for every candidate | changing the task changes the question | small | OPEN |
| W17 | SF2 | **Subject-after-evidence blindness.** The subject x appears only at the end (`?` + x); SF2's far keys are chosen by a query-independent salience, so the decision position cannot select x's evidence lines, except by chance or through the dense local / state paths. Consistent with N2 R1: SF2 far AUC 0.500 in 3 / 3 seeds, near AUC 0.54–0.58 | code (`allowed_mask`: sal_j = ⟨a, h_j⟩ · λ_j); N2 R1 | high (code); behavioural link = hypothesis H27 / H38 | W05 made decisive by the task's query-last layout | query-conditioned selection (H27); content-addressable associative state (H38); decision-position readout (H28) | far retrieval becomes possible at all | becomes a top-k Transformer | +O(T·k·r) | OPEN |
| W18 | SF2 | The state channel is a single gated vector m_t: it can hold a running summary but cannot be **queried by content** later (no key–value structure) | code (`state`) | high (code) | m_t = (1 − g_t) m_{t−1} + g_t u_t | associative (outer-product) state with learned forgetting (H38) | subject-keyed recall at the decision position, O(1) streaming update | capacity interference | small | OPEN |
| W19 | SF2 | Implementation fact: the DOE-E rebuild `POST_N2/DOE_E/sf2_efficient.py` duplicates CAND-SF2-001 (H01), which was not checked before rebuilding | this ledger + `SRSM_EVOLUTION_TREE.json` | high | process | DOE-E stays as the **preregistered confirmation** of the CAND-001 cost crossover (dev-stage, 1 thread, attention module only); report the duplication | — | — | — | RECORDED |
| W20 | all | The prediction is made at one decision position from one label; near-only cues are learned (SF2 near AUC 0.54–0.58), far never | N2 R1 | medium | credit assignment | auxiliary per-event retrieval loss (DX-1: training-signal diagnostic, not an architecture) | separates "unlearnable task" from "architecture cannot route" | — | small | OPEN |

## Conditional candidate causes (owner, after `87466d7`)

These rows are **OPEN-CONDITIONAL**. They are activated if a TRAINING_INSTABILITY_SIGNAL (between-seed SD of the far pair-AUC ≥ 0.04 on the development split) is observed in the 22-level DOE learnability check. A signal is not an automatic failure. Evidence for each cause must be produced separately.

| ID | Arch | Candidate cause of seed instability | Diagnostic that would support it | Status |
|---|---|---|---|---|
| W21 | any (esp. SF2 family) | **Optimisation instability:** loss-landscape sensitivity, collapse / escape timing | per-seed loss curves; best-chunk index spread; gradient-norm spikes | OPEN-CONDITIONAL |
| W22 | SF2 family | **Routing instability:** far-key selection (top-k) differs across seeds for the same input | cross-seed overlap of selected far keys on a fixed probe set | OPEN-CONDITIONAL |
| W23 | SF2 family / memory candidates | **Memory-selection instability:** which events enter / stay in memory varies by seed | cross-seed agreement of write / retain gates on a fixed probe set | OPEN-CONDITIONAL |
| W24 | any | **Initialisation sensitivity:** outcome determined by initial gate / salience values (cf. SF2 v0 → v1 dev fix) | outcome vs initial far-gate / salience statistics; re-init with fixed data order | OPEN-CONDITIONAL |

| W25 | dev task (MT-SUBJ) | **Verb-count shortcut in the MT-SUBJ generator.** Distractor verbs are uniform over `sckrpnw` and the label verb is in `sck`, so the verb multiset predicts the label: COUNT rule far AUC 0.682, far acc 0.488 (better than every trained arm). READOUT exploits it (query-independent: QSHUF / QCONST Δ ≈ −0.004; s / c / k verb mass 62× r / p / n / w) | `GEN3/A3_READOUT_ANALYSIS_REPORT.md`, `A3B_READOUT_ANALYSIS.json` | high (generator + probes) | generator design error (`ae13763`) | balanced label-verb counts per item; generator COUNT audit (far AUC < 0.52) before any further MT run | a valid development task | — | small | OPEN — reported to the owner |


## Owner decision on W25 (2026-10-31, after `879ce1b`) — appended, no earlier row changed

**W25: formal weakness.** Its status changes from "OPEN — reported to the owner" to **OPEN — fix approved**.
- The generator `mt_subj.py` (sha256 `c5e17555…`, introduced in `ae13763`) is frozen as **MT-SUBJ-v1**, status **SHORTCUT_CONTAMINATED**. It is never overwritten.
- Its frozen verdicts stay as historical records: run 2b `82b584d` and the READOUT stability audit `9b1df2a`. Both carry the interpretation **SHORTCUT_CONTAMINATED**.
- The H54 verdict (FALSIFIED, `6b5156b`) is kept.
- The fix is a new, separately versioned generator, **MT-SUBJ-v2-CLEAN**, with an unchanged oracle. The order is fixed: amendment frozen → GENERATOR_SHORTCUT_GATE → invariant tests → audit freeze → only then any training.
- **Lesson.** The apparent READOUT advantage was explained by a global verb-count shortcut in the MT-SUBJ development generator. The research process detected and isolated the shortcut before promotion or publication.

**W17: status update.** W17 returns to **OPEN as a code-derived hypothesis**.
- Its only behavioural support, READOUT's far gain on MT-SUBJ-v1, is withdrawn: that gain is SHORTCUT-explained.
- The code-level argument stands: `allowed_mask` salience is query-independent.

**W16: unchanged.** It stays the main bottleneck. It is re-tested only on a clean generator (LD-MT on MT-SUBJ-v2-CLEAN).

| W26 | dev task (MT-SUBJ-v1) | **Query bypass in v1 "hard" items (S2 / H59).** All 29 distractor targets are near-misses of x, so x = (the modal target first letter, the modal target second letter). A query-free rule reaches AUC **1.000** on v1 hard items (0.845 on all items). Consequence: on v1, the query-shuffle probe (A3b QSHUF) could not detect retrieval on half of the items | `GEN4/MT_SUBJ_V2_GATE_RESULTS.json` (positive control) | high (data-only probe) | generator design error (`ae13763`) | MT-SUBJ-v2-CLEAN rules G3–G5 (three exchangeable same-band centres with verbs {s, c, k}); v2 QFREE AUC 0.495–0.502 | a query-dependent development task | — | small | FIXED in v2 (v1 frozen, SHORTCUT_CONTAMINATED) |
| W27 | eval task (DOE-L / N2 / 22-level lineage) | **Twin mark-context leak in E1G1.** The missing twin shows `??s` (R1's verb is always s). The present twin's matched line has a random verb after the actor mark. Results: one-bigram pair-AUC 0.916 on E1G1 far pairs, 0.604 on all far pairs; BIN_LR_BIGRAM 0.590 [0.568, 0.611] | `BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md` | high (data-only) | generator design (N2 latent, kept in N2.1) | in E1G1, M's verb = R1's verb; add bigram / mark-context probes to every twin audit | valid L1 | — | small | OPEN — owner (DOE_L_GENERATOR_CONTAMINATED; N2 BLOCKED_INVALID + GENERATOR_SHORTCUT_CONTAMINATION) |
| W28 | train task (DOE-L / N2 lineage) | **YES / NO verb-count shortcut (W25 analogue).** Relevant s / c verbs depend on the label; distractor verbs are uniform. Results: R_SC 0.59; zone-count 0.71 (near 0.83); TREE5 0.76 | same | high (data-only) | generator design (G6) | balanced label verbs per zone | a training signal without a non-retrieval solution | — | small | OPEN — owner; it bears on the interpretation of W16 |

## Benchmark observations from the DOE-L contamination (owner 2026-10-31) — appended

- **Observation A.** Counterfactual twins can still leak through local n-grams: the mark context `??s` in E1G1 (W27).
- **Observation B.** A training-label shortcut can contaminate the optimisation even when it cannot reach the primary endpoint (W28). The model weights from such a training cannot serve as clean evidence.
- **Observation C.** Equal multisets do not guarantee that a benchmark is valid. The frozen DOE-L / N2 audits were multiset-based and missed W27 / W28.
- **Observation D.** A benchmark audit must cover global counts, local n-grams and conditional structure (§38 extension).

**Status updates:**
- W27 and W28: OPEN.
  - DOE-L Stage 2: ABORTED (`bb6e512`).
  - N2: BLOCKED_INVALID + GENERATOR_SHORTCUT_CONTAMINATION.
  - 22-level: GENERATOR_INVALIDATED_BEFORE_RUN.
  - The fix belongs to DOE-L-CLEAN (a new ID, after LD-MT).
- **W16 now carries a caveat.** The DOE-L Stage 1 and N2 non-learning evidence came from contaminated training distributions (W28). They remain valid behavioural records, but not clean evidence of task unlearnability.

**W16 update (2026-10-31, LD-MT on MT-SUBJ-v2-CLEAN):** strengthened on a **clean** task.
- T_GLOBAL (2 layers, d 64) learns neither near nor far items in 8 regime cells plus the escalation (up to 524k items and 48k steps).
- Dev loss ≈ ln 3 throughout.
- The earlier v1 partial learning is attributable to v1 shortcuts (W25, W26).
- Cause: UNRESOLVED. Candidates: H60–H64.

**W16 update (2026-10-31, positive-control ladder phase 1, MT-SUBJ-v3-LADDER, gate ALL_PASS):** further strengthened.
- T_GLOBAL stays at ln 3 even with **4 candidate rows and atomic single-token IDs**, in all 8 cells.
- Candidate count (H61) and ID composition (H63) are ruled out as sufficient explanations at the fixed recipe.
- Remaining candidates:
  - H60 (supervision structure);
  - H64 (optimisation);
  - H65 (row order / binding direction);
  - H66 (plateau length);
  - H67 (padding dilution);
  - H62 (capacity, last).

**W16 update (2026-11-01, H60 × H64):** far-band non-learning persists under auxiliary row supervision and the improved protocol, in all 8 cells.
- **First break of the ln 3 plateau on a clean task:** H60 ON on L30C solves **near** items (near AUC ≈ 1.0). Far stays at chance.
- W16 is now narrowed to **long-distance (≥ 90-token) evidence retrieval** under the tested conditions, plus the L04A density asymmetry.
- Candidates: H65, H68, H69, H70, H67; H62 last.

**W16 refinement (owner 2026-11-01):** W16 is not described simply as "the model cannot learn". It is decomposed into two unresolved phenomena:
1. On L30C with H60 ON, near items are learnable and far items are not.
2. On L04A the plateau remains, near items included.

The cause of both is UNKNOWN. This refines the 2026-11-01 update above, whose "narrowed to long-distance retrieval" wording did not state a cause.

**W16 update (2026-11-01, H69, exploratory):** on L30C × H60 ON, far non-learning has two different signatures. Under BASE far evidence is not localized. Under IMP it is localized (query-following, distance-flat over 92–182), but the main head reads little of the verb. The cause of each remains UNKNOWN. The L04A plateau is unchanged and unexplained.

**W16 update (2026-11-02, H68):** the first clean far-learnable regime exists: MT-SUBJ-v3-DIST D3 (distance 98–122, 5-slot band), H60 ON × BASE, seed 1, AUC 0.983, with main accuracy 0.917 against the query-switched oracle. D2 (68–92) is LEARNABLE too. D1, D4 and D5 are not, and in those cells near is not solved either. So W16 is **not** a hard limit on evidence at distance ≥ 90 under H60 ON. L30C far stays NOT_LEARNABLE and the L04A plateau is unchanged. The regime is one seed and depends on the fixed H60 ON and the 5-slot band. W16 stays OPEN; the cause remains UNKNOWN.

**W16 update (2026-11-02, H74):** corrects the H68 update above. The H68 cell pattern does not replicate: D2 and D3 are LEARNABLE on 0 of 4 new seeds. Over 5 seeds × 5 D cells, 5 of 25 runs are LEARNABLE, and 20 stay at the plateau, near included. So no D cell is a reliable learnable regime at 12,000 updates. Individual clean runs do solve far evidence (D3 s1 at 98–122, D5 s3 at 158–182), so W16 is still not a hard limit at distance ≥ 90 under H60 ON, but that is existence, not reliability. W16 now reads as an **unreliable plateau escape** on these cells, plus the earlier L30C and L04A observations. The cause remains UNKNOWN.

**W16 update (2026-11-03, H66):** on D1, D3 and D5, much of the H74 non-learning was budget truncation. At 24,000 updates, 11 of 15 runs learn far evidence (D1 4 / 5, D3 4 / 5, D5 3 / 5), including 98–122 and 158–182, with query-switch accuracy ≥ 0.94; no learned run is lost. Escape is still slow and run-dependent: none before 9,500, new ones up to 22,000, and 4 runs still on the plateau at 24,000. This is a candidate regime (same seeds, post-H74 choices, H60 ON only), not confirmation. L30C and L04A are untested at this budget. W16 stays OPEN.

**W16 update (2026-11-07, H81):** the H66 regime carries over to fresh seeds and fresh training items. At 24,000 updates, D3 (98–122) is 4 / 5 LEARNABLE and D5 (158–182) is 5 / 5, with 7 of 10 runs fully learned (LOCALIZED, query switch 0.88–0.97). Two learners are flagged `UNLOCALIZED_LEARNER` and only partly learned at the cutoff. H60 is ON throughout, and L30C and L04A are untested at this budget. W16 stays OPEN.

**W16 update (2026-11-07, H82):** of the two H81 flagged learners, D5 s8 completes by 26,000 updates. D3 s6 stays partial and not localized to 36,000. So the fresh-seed D3 regime has 3 / 5 fully learned runs, 1 stable partial learner of unknown route, and 1 non-learner at 24,000. W16 stays OPEN.

| ID | Arch | Observed symptom | Reproduction | Root-cause confidence | Mechanism implicated | Possible intervention | Expected benefit | Risk | Cost | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| W29 | dev task (MT-SUBJ-v3-DIST) | **One query letter suffices (H84).** The 3 centre ids share no letters, so either query letter alone identifies the evidence row among the centres. All learned D3 runs use only the second (final-token) letter: `KEEP_2` gives full accuracy (0.955–0.968), `KEEP_1` gives chance. Not query-free (both letters replaced → chance) | `GEN4/H84_VERDICT.md`, ablation table | high (behavioural, 4 runs, 1 cell) | generator design (centre ids letter-disjoint) | letter-sharing centre ids (H85), with a new gate | claims about "id matching" become 2-letter, not 1-character | changes task semantics; H68–H84 comparability lost | generator change + gate + reruns | OPEN (owner) |

**W16 update (2026-11-08, H83):** the far-learnable regime of H66 / H81 needs H60 at 24,000 updates. With λ = 0 and everything else paired, D3 and D5 are 0 / 5 each, and near is not learned either. The unsupervised T_GLOBAL recipe still does not learn this task at this budget, so the original W16 symptom stands for main-loss-only training. W16 stays OPEN.

**W16 update (2026-11-08, H80):** with H60 ON, the D3 far-learnable result at 24,000 updates holds when each item is seen about 1.46 times instead of 2.9 (4 / 5). The H66 budget effect is not only repetition, for D3. W16 stays OPEN (main-loss-only training still does not learn, H83).

**W29 update (2026-11-08, H85):** on the letter-sharing variant MT-SUBJ-v3-DIST-2L, where one letter no longer suffices, the H81 regime still learns only the second-letter match (0 / 10 two-letter runs at 24,000; 6 runs at the one-letter pattern). One-letter matching passes the frozen LEARNABLE bar (far AUC up to 0.88). W29 stays OPEN (owner): claims about id retrieval in this regime are one-character claims.

**W16 update (2026-11-08, H85):** the far-learnable regime of H66 / H81 reflects one-letter matching; two-letter retrieval is not reached at 24,000 on the 2L variant. W16 stays OPEN.

**W29 update (2026-11-08, H86):** at 48,000 updates on the 2L variant, 0 / 10 runs are two-letter by the frozen rule; 9 / 10 learn, all with the letter-2 pattern. Two runs show partial letter-1 use (acc_H 0.68–0.69). W29 stays OPEN (owner).

**W16 update (2026-11-08, H86):** doubling the budget on the 2L variant raises LEARNABLE from 6 / 10 to 9 / 10 without two-letter retrieval. Also recorded: training is not bit-deterministic in every run (H86 D5 s10 diverged from H85 by float rounding on identical items), so paired-path claims need the path check. W16 stays OPEN.

**W29 update (2026-11-08, H87):** the one-letter limit matches a near collision in the last-position state z: letter 1 is not linearly decodable from z in any of 20 checkpoints (24,000 and 48,000), while letter 2 is decoded perfectly. The limit is therefore not only a readout that ignores available information. W29 stays OPEN (owner).

**W29 update (2026-11-09, H88):** frozen SF2 with H60 ON reaches 0 / 4 TWO_LETTER on 2L D3 at 24,000 and does not learn far retrieval at all (0 / 4 LEARNABLE). Swapping TG for frozen SF2 does not lift the two-letter limit at this budget. W29 stays OPEN (owner).

**W16 update (2026-11-09, H88):** on 2L D3 at 24,000, frozen SF2 is NOT_LEARNABLE in 4 / 4 runs where TG is LEARNABLE in 3 / 4 (same data, 4 pairs, descriptive). The far-learnable regime of H66 / H81 / H85 is shown for TG only. W16 stays OPEN.

**W17 update (2026-11-09, H88 / H89):** frozen SF2 on the 2L generator at 24,000 shows far AUC 0.487–0.500 in 4 / 4 seeds (H88), the same as GEN3 N2 R1. Consistent with W17 (not a measured attribution: recall@k of the H88 checkpoints not measured). H89 (48,000) was stopped on this ground. W17 stays OPEN.

**W17 update (2026-11-09, H89 addendum 1, correction):** the H89 stop note over-applied W17. On MT-SUBJ-v3-DIST(-2L) the far evidence of a cell lies in fixed slots (D3: 10–14), and 5 rows × 3 needed tokens = 15 ≤ k = 16 with salience seeing the position embedding, so a query-independent, position-based selection can cover the band; W17 is a code property but not a capacity barrier on this generator. The earlier behavioural support (DOE-N2-A R1; GEN3 MT-SUBJ run 2b) had TG failing too. W17 stays OPEN.

**W30 (new, 2026-11-09, code; SF2 and QSAL):** hard top-k selection gives no direct loss gradient that raises the rank of an unselected key; selected keys get gradient only through their additive salience bias, and the shared salience weight moves other scores only indirectly. Candidate explanation of H27 `MECHANISM_NOT_ACTIVATED` and of the closed far path in H88 (not measured). Remedies to consider in any selection card: soft / annealed selection (H49), an auxiliary selection loss (H47). OPEN.

**W29 update (2026-11-09, H90):** the one-letter limit is arm-specific. Frozen SF2 uses both query letters on near items (H90, 4 / 4; pair test on valid inputs), while TG does not use letter 1 on near or far items. W29 stays OPEN (owner).
