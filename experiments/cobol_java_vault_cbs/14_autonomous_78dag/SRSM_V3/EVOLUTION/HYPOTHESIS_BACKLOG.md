# Hypothesis Backlog (Constitution §22)

**States:** NEW / RANKED / SELECTED / TESTING / PROMISING / REJECTED / CONFIRMATION_READY / ARCHIVED.

Full text, scores and cards are in `GEN1_HYPOTHESES.md`.

| ID | Hypothesis | Source weakness | State |
|---|---|---|---|
| H01 | Streaming SF2 (same function, O(T(w+k))) — CAND-SF2-001 | W04 | TESTING (equivalence passed; latency crossover pending) |
| H02 | Query-conditioned selection | W05, W13 | RANKED (first reserve) |
| H03 | Uncertainty-triggered retrieval — CAND-SF2-002 | W07 | TESTING |
| H04 | Polarity dual channel — CAND-SF2-004 | W09 | TESTING |
| H05 | State-change-gated admission — CAND-SF2-003 | W08 | TESTING |
| H06 | Event-level salience (pool the line before scoring) | W13 | RANKED |
| H07 | Gumbel exploration on top-k | W06 | RANKED (a training trick: no SF name possible) |
| H08 | Adaptive k | W14 | RANKED |
| H09 | Multi-timescale state | — | RANKED |
| H10 | Hierarchical renewal (local / episode / global) | — | RANKED |
| H11 | Supersession eviction | — | RANKED |
| H12 | Provenance subspace | — | RANKED |
| H13 | Regularity × salience coupling (irregular and salient) | — | RANKED (second reserve) |
| H14 | Counterfactual-importance salience | — | RANKED |
| H15 | Recovery reset gate | — | RANKED |
| H16 | SF2 collapse from near-closed initial far paths | gen-1b | NOT SUPPORTED at 256 steps (v0 init also collapses; window too short to see escape) |
| H17 | Confidence-driven far gate (child of CAND-002) | gen-1b | RANKED (after collapse) |
| H18 | Class-balanced loss control | gen-1b | NOT SUPPORTED at 256 steps (still collapsed) |
| H19 | Shifted-L1 normalisation ill-conditioned → start-up collapse (S* and SF2) | gen-1b, ARH v2 | REJECTED (G2-D1: SF2 score gradient 4.0× T_global, not smaller; softmax variant also collapses) |
| H20 | Local-first far-mass warm start | gen-1b | RANKED (training schedule) |
| H21 | Route polarity to a decision slot (child of CAND-004) | gen-1b | RANKED (after collapse) |
| H22 | CAND-SF2-005: SF2 + sparsemax / entmax normalisation (softmax-free) | H19 | ARCHIVED (motivation H19 rejected; init score gradient 150× T_global = instability risk) |
| H23 | SF2 score instability: 4× larger score-path gradient than T_global (sparsemax 150×) keeps it in the collapsed state; a bounded score scale / gradient-normalised salience would let it escape | G2-D1 | REJECTED as stated (RL-010a, existing gen-1b curves: SF2 leaves the loss plateau at epoch 2 like T_global, and its validation then falls *below* majority, i.e. not a stuck / constant-output basin). A reformulation (instability → poor generalisation) is held until RL-010a reads |
| H24 | Data scale: SF2's EV failure is a small-data generalisation gap; at 8192 examples SF2 generalises above majority | RL-010a (gen-1b curves, RL-009b) | SUPPORTED (RL-010a: SF2 best val 0.749 at 8192 vs majority 0.507; `G2_D2/RL010A_RESULT.json`) |
| H25 | Far access not activated at the tested scales: SF2 learns the same near / local cues as T_LOCAL | RL-010a | REJECTED on aggregate (RL-010a: SF2 − T_LOCAL best val +0.109 > 2 SE); per-cell answer still from the frozen DOE-N1 analysis |
| H26 | The EV dev validation set (n = 82, SE 0.055) exaggerated the SF2 vs T_global learnability gap | RL-010a | NEW (methodological: use n ≥ 800 validation sets for later learnability claims) |
| N2-M | Transplant M1 salience, M2 signed, M3 dual polarity, M4 gated state into T_global | Decision B of the DOE program | SELECTED (arms being built) |

## Generation 3 (2026-10-30; cards, ranking and falsifiers in `GEN3_HYPOTHESES.md`; weaknesses W16–W20)

| ID | Hypothesis | Source weakness | State |
|---|---|---|---|
| H27 | Q-SAL: query-conditioned far selection (H02 elevated by W17) | W05, W17 | **FALSIFIED** (MT-SUBJ run 2b: hit 1.27× chance, far 0.379 ≤ 0.406; MECHANISM_NOT_ACTIVATED; task-uninformative not excluded; `GEN3/RUN2_VERDICT.md`) |
| H28 | READOUT: decision-position global readout (hybrid control) | W17, W20 | **PASS** (frozen falsifiers; far 0.418 > 0.406, mass 3.9× uniform; hybrid only; single seed; → EXPLORATORY_STABILITY_AUDIT) |
| H29 | Event-level memory slots | W13 | RANKED |
| H30 | Gumbel / straight-through top-k (= H07) | W06 | RANKED (training trick) |
| H31 | Adaptive k from score margin (= H08) | W14 | RANKED |
| H32 | SUFF: evidence-sufficiency detector | W16, W20 | SELECTED (rank 3) |
| H33 | Redaction-aware value channel | W09 | RANKED |
| H34 | Contradiction-aware salience (Candidate A) | W09 | RANKED |
| H35 | Polarity decision slot (= H21) | CAND-004 | RANKED |
| H36 | State-transition importance (Candidate B) | W08 | RANKED |
| H37 | Multi-timescale state (Candidate D) | — | RANKED |
| H38 | ASSOC: gated associative state with learned forgetting (surprise; Candidate E inside) | W17, W18 | **FALSIFIED** (far 0.396 ≤ 0.406; write used: clamp 0.529 → 0.354; MECHANISM_ACTIVE_INSUFFICIENT_GAIN) |
| H39 | Learned eviction of the far pool (Candidate E) | — | RANKED |
| H40 | Recovery reset gate (= H15) | — | RANKED |
| H41 | STREAM: per-event streaming update vs T_GLOBAL recompute / KV-cache | W04 | SELECTED (rank 4) |
| H42 | Event-level compression for cost | W04 | RANKED |
| H43 | SF2 − F (remove regularity) | W10 | RANKED |
| H44 | Hybrid: T_GLOBAL + Q-SAL far memory (transplant of H27) | — | RANKED (after H27) |
| H45 | DX-1 auxiliary retrieval supervision (diagnostic, not an architecture) | W16, W20 | SELECTED as diagnostic |
| H46 | QFIRST-DX query-first rendering (diagnostic only) | W17 | Falsifier triggered (SF2-QF far 0.343 ≈ majority 0.351) but **TASK_UNINFORMATIVE** (TG-QF far 0.394): W17 status unchanged |
| H47 | QSAL-AUX: Q-SAL + auxiliary selection loss on the subject's event (H27 × H45) | H27 fail, W16 | NEW |
| H48 | QSAL-EVT: selection keys from event-pooled target-ID vectors, not characters (H27 × H29) | H27 fail, W13 | NEW |
| H49 | QSAL-ANNEAL: soft-to-hard top-k (dense softmax selection annealed to top-k), so unselected keys receive gradient | H27 fail, W21 | NEW |
| H50 | ASSOC-EVT: associative write keyed by the event's target-ID, value = verb (event-level binding) | H38 fail, W18 | NEW |
| H51 | ASSOC-RET: retention diagnostic — far accuracy by distance bucket and the forget-gate trace; tests whether forget bias −4 erases far events | H38 fail | NEW (diagnostic, from saved checkpoints; no training) |
| H52 | ASSOC+READ: read the associative state with a subject-derived query at the decision position (H38 × H28) | H38 fail, H28 pass | NEW |
| H53 | MT-LADDER: graded micro-task ladder (events 8 / 15 / 30; near-miss on / off) to locate where T_GLOBAL learns far retrieval | H46 inconclusive, W16 | NEW (diagnostic; priority) |
| H54 | Near-miss ID binding: near accuracy plateaus at ≈ 0.65 in every arm (incl. T_LOCAL) because 2-character near-miss IDs need bigram binding | MT-SUBJ near plateau | NEW (diagnostic: split by near-miss flag) |
| H55 | Far learning onset is data-limited (32,768 training items, 48k samples seen): learning-curve slope of T_GLOBAL far accuracy is still positive at 3,000 steps | H46 inconclusive, W16 | NEW (diagnostic; a task-informativeness check, not a candidate comparison) |

**Generation 4 status (2026-10-31):**
- Cards for H47–H55 are in `GEN4_HYPOTHESES.md`; falsifiers were frozen before any implementation.
- **H53 + H55 (+ H54 as factor D) are MERGED into LD-MT,** the joint T_GLOBAL learnability DOE (merge record in the card).
- **H52 redefined** before implementation as STATE-READOUT: parent SF2, a decision-position associative-state read. The ASSOC-parent variant becomes H52b (parked).
- **Active:** LD-MT, A3 READOUT analysis, H45 DX-1, H52 (gated on VALID_MT_REGIME), H54.
- **Parked:** H47–H50, H51.


**Owner decision 2026-10-31 (after `879ce1b`): status updates.** These are appended; earlier rows are unchanged.
- **H28 READOUT:** **SHORTCUT_EXPLAINED_EXPLORATORY_SIGNAL**.
  - Forbidden: SF3 promotion; use as evidence of query-conditioned retrieval; any Transformer-superiority claim; any external stability-advantage claim.
  - Mechanistic observation: **GLOBAL_STATISTIC_AGGREGATION_SIGNAL**. A softmax readout aggregated global content statistics (the verb counts) without learning query-dependent retrieval. This is not a positive capability.
- **H52:** **INDEPENDENT_TESTABLE_HYPOTHESIS**, *not* "supported by READOUT".
  - It is evaluated only after MT-SUBJ-v2-CLEAN passes the shortcut gate **and** T_GLOBAL passes the LD-MT learnability gate.
- **LD-MT (H53 + H55) and H45:** run only on MT-SUBJ-v2-CLEAN, after the gate. An H45 improvement is never read as architecture superiority.
- **H51 / H54 analyses on v1 checkpoints:** allowed only as **CONTAMINATED_BENCHMARK_DIAGNOSTIC**. They are never used for a positive scientific claim.

**New hypotheses from the READOUT shortcut failure** (≥ 3 per failure):

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H56 | GLOBAL-STAT PREFERENCE: a global softmax readout learns global content statistics (class-correlated histograms) more easily than semantic, query-matched retrieval. When both are available, gradient descent finds the statistic first. Test: on v2-CLEAN plus a controlled re-injection of a weak count cue, measure READOUT's query dependence (QSHUF Δ) as the cue strength varies. | W25, A3b | NEW (cheap; after the v2 gate) |
| H57 | UNFORCED-QUERY DRIFT: a readout whose scores need not depend on the query (rq(z) can collapse to a constant) drifts to shortcuts. Forcing query dependence removes the drift: e.g. keys from target-ID positions only, or a QSHUF-consistency penalty during training. Test: READOUT vs READOUT-QF (forced) on v2-CLEAN; the QSHUF Δ and far AUC. | W25, W17 | NEW (after LD-MT finds a regime) |
| H58 | GENERATOR INVARIANTS: retrieval benchmarks need generator-level invariants that make every label-free nuisance statistic exactly label-independent (histograms, counts, candidate-set composition). Removing local shortcuts is not enough. Test: GENERATOR_SHORTCUT_GATE on v1 (must BLOCK) vs v2 (must PASS); cross-generator audit of DOE-L / N2 / 22-level. | W25 | NEW (benchmark-process hypothesis; A5-03 / A5-07) |
| H59 | QUERY-BYPASS VIA CANDIDATE IDENTIFIABILITY: if the evidence row can be singled out without the query, the task can be solved query-free. Example: in v1 "hard" items all 29 distractor targets are near-misses of x, so x = (the modal first letter, the modal second letter). Then the query-shuffle probe cannot detect retrieval. Test: the query-free ID-frequency probe in the gate (v1 hard items). | design review for the v2 amendment, A3b QSHUF caveat | NEW (data-only; A5-06) |

**LD-MT failure (2026-10-31, `GEN4/LDMT_VERDICT.md`): NO_LEARNABLE_REGIME_AT_BUDGET on MT-SUBJ-v2-CLEAN.** New hypotheses (≥ 3); none is run without the owner:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H60 | CREDIT ASSIGNMENT: a single 3-class end label gives no gradient toward the x ↔ target match; per-row match supervision would bootstrap it (= H45 DX-1, now on v2; SUPERVISION_STRUCTURE_SIGNAL only) | LD-MT, W16, W20 | NEW (cheap ≈ 10–40 min; owner) |
| H61 | CANDIDATE-COUNT LADDER: with 30 rows the match is never found by chance; with 4–8 rows (same clean rules) T_GLOBAL learns, and a curriculum transfers to 30. Needs a parameterised v2 (new version + new gate run) | LD-MT, H53 | NEW (owner: generator version) |
| H62 | COMPOSITION DEPTH: a 2-layer d 64 model cannot easily form the 2-hop circuit (bigram ID match → verb read); 4 layers / d 128 learn it | LD-MT | NEW (compute increase; owner) |
| H63 | ID TOKENISATION: 2-character IDs make matching a bigram-composition problem; single-symbol IDs (one token per ID) make it a 1-hop lookup that T_GLOBAL learns | LD-MT | NEW (format change; owner) |
| H64 | OPTIMISATION: lr 3e-4, batch 16 with an uninformative early loss surface stalls at the uniform predictor; larger batch / warmup escapes it | LD-MT (loss ≈ ln 3 throughout) | NEW (cheap; owner) |

**Positive-control ladder phase 1 (2026-10-31, `GEN4/LADDER_PHASE1_VERDICT.md`): REPRESENTATION_SIMPLIFICATION_INSUFFICIENT.**

**Status:**
- **H61:** FALSIFIED at budget. N = 4 is NOT_LEARNABLE for both representations; the far-AUC range is 0.055 (≤ 0.05 + noise).
- **H63:** FALSIFIED at budget. Both representations are NOT_LEARNABLE everywhere.
- **H60 / H64:** next (PCL-10 card).
- **H62:** last.

**New hypotheses (≥ 3)**, from the ladder failure; none is run without a frozen card:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H65 | ROW ORDER / BINDING DIRECTION: the verb precedes the target in each row. Under causal attention, the target position must first absorb its verb (previous-token head) before the decision position can match the query to that target, which is an induction-type 2-step circuit. Rows written target-first (or with the verb repeated after the target) make it a 1-step match-and-copy. Needs a new generator version (oracle unchanged: same row → same verb) | ladder phase 1 (N = 4 ATOM still at ln 3), W16 | NEW (generator version; owner) |
| H66 | PLATEAU LENGTH: an induction-type circuit forms after a long flat plateau. 12,000 × 16 = 192k examples is shorter than the plateau for d 64 at lr 3e-4. A budget ×4–×8 on the easiest cell (L04A) leaves ln 3. Overlaps with H64, but tests budget alone | ladder phase 1, LD-MT ESC (48k steps on v2 N = 30, also flat) | NEW (compute; after H64) |
| H67 | PADDING DILUTION: at N = 4, 26 of 30 rows are identical padding rows. The softmax over ~160 near-identical padding keys gives a vanishing gradient to the 4 event rows early in training. A compact T (only N rows, no padding) learns. This breaks the fixed-T confound control, so it would be a separate diagnostic | ladder phase 1 (N had no effect) | NEW (generator version; owner) |

**H60 / H64 (2026-10-31):** the DOE card is frozen in `GEN4/H60_H64_DOE_CARD.md`. Base cells: L04A and L30C. Design: 2 × 2, seed 1; 6 new runs and 2 reused. It runs only after owner approval, because the autonomous sequence ended at PCL-10 "design".

**H60 × H64 (2026-11-01, `GEN4/H60_H64_VERDICT.md`): H60_H64_DIAGNOSTICS_INSUFFICIENT.**

**Status:**
- **H60:** FALSIFIED on the far primary. Secondary observation NEAR-ONLY: on L30C, ON solves near items.
- **H64:** FALSIFIED on the far primary, with the bundled-protocol caveat.
- **H65:** owner's next priority.

**New hypotheses (≥ 3)**, from the near-only observation; none is run without a frozen card and owner approval:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H68 | DISTANCE-LIMITED RETRIEVAL: once supervision breaks the plateau, T_GLOBAL retrieves evidence ≤ 36 tokens back but not ≥ 90. The residual failure is distance-specific (learned absolute positions / attention dilution over long spans), not a matching failure. Test: H60 ON on an intermediate band (e.g. 42–84 tokens) under the same gate rules; far AUC as a function of distance | NEAR-ONLY observation (L30C ON BASE / IMP) | NEW (generator band config; owner) |
| H69 | LOCATE-BUT-NOT-READ vs NOT-LOCATED: on far items, the aux head may locate the evidence row while the main head cannot read its verb, or it may not locate it at all. Test: split aux slot accuracy by band on the existing L30C ON checkpoints. Data-only, post-hoc, exploratory; proposed, not run | H60 × H64 secondary observation | NEW (cheap; exploratory; owner) |
| H70 | DENSITY ASYMMETRY: the same supervision breaks the plateau on L30C (30 event rows) but not on L04A (4 event rows + 26 padding rows). Dense event rows (more matching practice per item, or less padding dilution; overlaps with H67) are needed for the circuit to form. Test: H60 ON on L16C / L08C (already gate-PASS); near AUC as a function of N | L04A ON vs L30C ON | NEW (owner; links H67) |

**Owner decision (2026-11-01), status notes:**
- **H69:** approved as EXPLORATORY_POST_HOC_DIAGNOSTIC (`GEN4/H69_ANALYSIS_PLAN.md`).
- **H65, correction:** the H65 entry above assumed that writing rows target-first makes the task 1-step. **That assumption is withdrawn.** Under causal attention, target-first can still need several information-transfer steps (target → verb-position representation → final query). H65 is renamed **CAUSAL_ORDER_CONTROL** unless `CAUSAL_PATH_ANALYSIS.md` shows the circuit depth truly falls; only then may it be called `ONE_HOP_POSITIVE_CONTROL`. If H65 succeeds, the most it supports is `TWO_STEP_ROUTING_DIFFICULTY_SIGNAL`.
- **H70:** kept, independently valuable; after H69 → H68 / causal-readout, or in parallel only if it hardly competes for compute. Its results are not to be conflated with far-retrieval claims.
- **H67:** kept, deferred.
- **H62:** still not run.

**H69 (2026-11-01, `GEN4/H69_VERDICT.md`): branch H69-C.** BASE does not localize far evidence; IMP does (query-following, distance-flat over 92–182), with the main head still weak.

**Status notes:**
- **H69:** done (exploratory).
- **H68:** next. The result weakens the wording "distance-limited": this model can localize at 92–182 under IMP, so H68 measures a transition under BASE and does not assert a hard limit.

**New hypotheses (≥ 3)**; none is run without a frozen card:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H71 | READOUT GAP: the aux objective can be met by matching the query to a target position and reading out that *position*, which needs no verb information. So the aux loss builds location but not verb transfer. Near succeeds on verbs and far does not because something in the near route does not carry to far. Test: aux target = the evidence row's **verb** (or slot and verb) rather than the slot | H69 IMP (aux 0.70, main 0.55 on aux-correct items) | NEW (owner) |
| H72 | NEAR ROUTE IS DIFFERENT: near may be solved by a position-specific route (5 slots near the query) rather than the general match-then-read circuit, which is why near does not transfer. Test: compare near and far attention routing on the existing IMP checkpoint (exploratory, data-only) | NEAR_ONLY_LEARNING_SIGNAL + H69 | NEW (cheap; exploratory; owner) |
| H73 | SAMPLE EXPOSURE vs OPTIMISER: BASE fails to localize far and IMP succeeds; the bundle confounds lr, warmup, batch and 4× examples. Test: H60 ON × BASE with exposure matched to IMP (48,000 steps at batch 16), or IMP at batch 16 with BASE's exposure | H69 BASE vs IMP disagreement | NEW (owner) |

**H68 result (2026-11-02):** `NON_MONOTONE`; D2 and D3 LEARNABLE; `GEN4/H68_VERDICT.md`. The expected distance signature was not observed. Distance as an ordered cause is not supported on seed 1. H71 note: D2 and D3 read the verb with localization ≈ 0.93 (m ≈ 0.99), so the readout gap is not general; it stays open for L30C × ON × IMP.

**New hypotheses (≥ 3)**; none is run without owner approval and a frozen card:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H74 | BREAK TIME: the plateau break is abrupt and its timing varies by run, so a fixed 12,000-update budget censors some cells. D1, D4 and D5 may be unbroken at the budget rather than limited by distance. Test: more seeds on D1–D5 at the same budget, with break step as the measure; a longer budget only as a separate, disclosed factor | H68 curves (D2 7,000; D3 10,000; D1, D4 aux falling at the end) | NEW (owner) |
| H75 | PER-SLOT EXPOSURE: learning depends on how often the queried evidence falls in a given slot, not on its distance. L30C far gives about 0.03 per slot, near and every D band about 0.10. This would also fit near-only learning on L30C and the IMP result (about 4× examples). Test: band width as a factor at fixed distance (for example a 16-slot band sampled unevenly, or width 5 / 10 / 16 over one range) | H68 §What this does not show; L30C near vs far; H73 | NEW (generator version; owner) |
| H76 | READOUT LAG: main-head readout follows localization by some thousands of updates, so the state "aux about 0.6–0.7, main at chance" is a stage rather than a stable failure. This would reinterpret L30C × ON × IMP (aux 0.70, m 0.54) and D1 / D4 (aux 0.59, m 0.50). Test: on a repeat of H68 cells, log aux a and main AUC on a fine grid and measure the lag; extending IMP past 12,000 is a separate owner decision | H68 curves; H69; H71 | NEW (owner) |

**H74 result (2026-11-02):** R5 `NON_REPLICATED_DISCOVERY_SIGNAL` + R3 `DISTANCE_PATTERN_NOT_REPLICATED`; `GEN4/H74_VERDICT.md`. As first written, H74 also proposed break time as the measure; the owner narrowed H74 to seed replication, and break time stays open under H66 and H78. H68 as a distance hypothesis: not supported. H71 note: three LOCALIZED runs have m ≈ 0.50, so H76 and the readout gap stay open.

**New hypotheses (≥ 3)**; none is run without owner approval and a frozen card:

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H77 | INITIALISATION DEPENDENCE: whether a run localizes depends mainly on the initial weights. Seeds 2 and 5 are 0 / 5 LOCALIZED and seed 3 is 4 / 5, and cells share the initialisation within a seed. Test: cross init seed and batch-order seed independently on one cell | H74 observation 4 | NEW (owner) |
| H78 | ESCAPE HAZARD: plateau escape is a random event with a low rate after about 7,000 updates, with no strong dependence on band. Then learned share rises with budget in every cell, and the band counts 2, 1, 1, 0, 1 of 5 are noise. Test: event curves under a longer budget, as part of H66 | H74 onset table | NEW (owner; with H66) |
| H79 | SINGLE EVENT IN D CELLS: with equal per-slot frequency, near and far are solved in one event; every H74 run is solved on both or on neither. L30C solves near alone. Test: H75 band-frequency factor, measuring whether near and far events separate | H74 observation 1; H75 | NEW (owner; with H75) |

**H66 result (2026-11-03, ×2 on D1, D3, D5 only):** B1 `BUDGET_TRUNCATION_SIGNAL`; `GEN4/H66_VERDICT.md`. The L04A version of H66 (×4–×8) is untested. Notes on open entries:
- **H76:** one supporting case (D3 s3 localized at 12,000, LEARNABLE at 16,000); lag 0–8,000 updates, median 2,000.
- **H78:** escapes keep arriving between 15,000 and 22,000; the hazard has not ended at 24,000.
- **H79:** contradicted as stated: D5 s1 solves far with near at chance, and D1 s5 and D3 s5 lead with near.
- **H77:** no support beyond H74.

**New hypothesis:**

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H80 | UPDATES vs REPETITION: escape at 24,000 may come from more updates, or from seeing each training item about twice as often. Test: 24,000 updates on 262,144 items (same passes as H74) against the H66 runs | H66 confound; H73 | NEW (owner) |

**H81 result (2026-11-07, fresh seeds 6–10 and fresh training items, D3 and D5 at 24,000):** C1 `FRESH_SEED_CONFIRMED_D3` (D3 4 / 5, D5 5 / 5); `UNLOCALIZED_LEARNER` on D3 s6 and D5 s8; `GEN4/H81_VERDICT.md`. Notes on open entries:
- **H79:** a third run against it (D5 s9: far 0.973, near 0.572).
- **H78:** D5 escapes all fall in 19,500–23,000; at 12,000 every fresh D5 run would be NOT_LEARNABLE.
- **H80:** unchanged; fresh items per run, but still about 2.9 passes.

**New hypothesis:**

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H82 | TRANSITION, NOT SHORTCUT: the two `UNLOCALIZED_LEARNER` runs (D3 s6, D5 s8) are mid-escape at 24,000 and would become LOCALIZED with query switch ≥ 0.80 if training continued. Alternative: they found a partial non-localized route. Test: continue those two checkpoints' paths (deterministic rerun) past 24,000 and re-audit; this is a budget extension, owner decision | H81 flags | NEW (owner) |

**H82 result (2026-11-07):** T2 `FLAG_MIXED`; `GEN4/H82_VERDICT.md`. H82 is supported for D5 s8 and not for D3 s6, which holds a partial plateau (far 0.79, a 0.48, s 0.48, query switch 0.53) to 36,000. H83 (H60 OFF control, paired to H81) is drafted, not frozen.

**New hypothesis:**

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H84 | PARTIAL ROUTE IN D3 s6: the plateau at far AUC 0.79 comes from solving a subset of the target slots (e.g. the slots nearest the near band), not from a query-free heuristic. Test, inference only on the stored H82 checkpoint: per-slot main accuracy, a and s; accuracy by verb / distractor structure; compare with a fully learned D3 run | H82 D3 s6 | NEW (owner) |

**H84 result (2026-11-07):** `GEN4/H84_VERDICT.md`. H84 (backlog) is supported: D3 s6 solves one target slot (10) completely and the rest barely. The route is query-dependent. New finding: every learned run uses only the second query letter (W29).

**New hypothesis:**

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H85 | TWO-LETTER RETRIEVAL: if centre ids shared one letter (so one letter no longer identifies the evidence row), far learning at 24,000 would be slower or absent. Test: a generator variant with letter-sharing centres; this is a generator / task-semantics change and needs the owner and a new gate | W29; H84 | NEW (owner) |

**H83 result (2026-11-08, H60 OFF control):** P3 `H60_DEPENDENCE_SIGNAL_D3`, `D5_OFF_NONE`; `GEN4/H83_VERDICT.md`. All 9 ON learners have a non-learning OFF partner on identical items, init and order. OFF states carry no evidence-slot information under a linear probe. An OFF budget extension is not run (H83 card).

**H80 result (2026-11-08, updates vs repetition):** U1 `UPDATES_SUFFICIENT_SIGNAL_D3`, no flags; `GEN4/H80_VERDICT.md`. At 24,000 updates on 262,144 items (≈ 1.46 passes, the H74 level) D3 is 4 / 5 LEARNABLE and fully learned, D5 3 / 5. Three of seven learners escape after 19,000.

**H85 result (2026-11-08, owner-approved generator variant MT-SUBJ-v3-DIST-2L):** Q3 `TWO_LETTER_NOT_REACHED_D3`; `GEN4/H85_VERDICT.md`. 0 / 10 runs reach two-letter retrieval at 24,000; all 6 learners are second-letter matchers at or below the one-letter ceiling. H85 status: TESTED (Q3). Follow-ups (2L budget extension, recipe aimed at two-letter matching, H52 entry) are owner decisions.

**IPER guideline (owner instruction 2026-11-08).** Influence (per-coordinate influence profile), Projection (orthogonal separation of contexts, ‖P_a P_b‖ ≤ ε), Exterior (set rank by ‖u_1 ∧ … ∧ u_k‖² = det Gram), aRithmetic robustness (a proven gap between a discrete invariant and zero). Adopted as a diagnostic and design guideline. Engine changes go through CAND pre-registration (constitution §4 LEVEL 2, §12); changes to the meaning of S\* / SF2 stay LEVEL 3. Caveat recorded: an "arithmetic firewall" guarantee holds only where the invariant is discrete with a known minimum gap AND the float error has a proven bound below half that gap; otherwise it is a tolerance, not a certificate.

| ID | Hypothesis | Weakness / source | Status |
|---|---|---|---|
| H87 | IPER-COLLISION: the one-letter limit of H85 / H86 is a fibre collision in the state z (query letter 1 not linearly decodable from z), not a readout limit | W29; H85; IPER | CARD `GEN4/H87_IPER_COLLISION_CARD.md` |
| CAND-IPER-1 | SF2 salience is query-independent (ARCHITECTURE_MAP), so different questions collide on one far top-k set: a structural fibre collision at selection. A query-conditioned salience (P layer: per-query projection) removes it | ARCHITECTURE_MAP fact 2; IPER P | NEW (CAND; pre-register before any comparison) |
| CAND-IPER-2 | Rank-collapse monitor for token selection / compression: log det Gram (E layer) of the selected far keys per query; a sharp drop vs the unselected set predicts retrieval failure | IPER E | NEW (diagnostic first) |
| CAND-IPER-3 | Influence profile (I layer) of each far position on the decision state, used to audit whether selection keeps the high-influence positions | IPER I | NEW (diagnostic first) |

**H86 result (2026-11-08, 2L budget 48,000):** R3 `ONE_LETTER_PERSISTS_D3`; `GEN4/H86_VERDICT.md`. 0 / 10 TWO_LETTER; 9 / 10 LEARNABLE, all with the letter-2 pattern. D3 s7 and D5 s8 show partial letter-1 use (acc_H 0.68–0.69, full 0.78 > 2/3), below the frozen 0.80 bar. D5 s10 path diverged from H85 by float rounding (same items).

**H87 result (2026-11-08, IPER collision diagnostic):** C1 `STATE_COLLISION_SIGNAL` (6 / 6); `GEN4/H87_VERDICT.md`. H87 status: SUPPORTED in its linear form. Query letter 1 is not linearly decodable from the last-position z of any checkpoint (20 / 20); queries differing only in letter 1 give z with cosine ≥ 0.99996; no exact collisions. Open: where along depth / position letter 1 is lost (only the last-position state was measured), and what the free-letter influence in H86 D3 s7 / D5 s8 encodes.

**H88 result (2026-11-09, frozen SF2 on 2L D3, run as H88b):** S3 `NO_BREAKTHROUGH_AT_24000`, K = 0 / 4; `GEN4/H88_VERDICT.md`. SF2 shows no far learning at all at 24,000 (0 / 4 LEARNABLE, accuracy ≈ 1/3), while H85 TG on the same data is LEARNABLE in 3 / 4 (one-letter). Post-hoc observation, no attribution: the SF2 far gate stayed near its initial value (sigmoid ≈ 0.015). Card next step (48,000, ≈ 12.5 h) and QSAL (CAND-IPER-1) go to the owner.

**H89 stopped (2026-11-09):** `GEN4/H89_STOPPED.md`. SF2 at 48,000 stopped after 12 min: H88's no-far-learning matches W17 (query-independent far selection with the subject stated last; GEN3 N2 R1 far AUC 0.500), which more updates cannot change. No arm has a TWO_LETTER positive control on 2L (TG 0 / 10 at 24,000 and 48,000). Next steps (QSAL variants H47–H49, READOUT H28, ASSOC H38, or a task / recipe change for a positive control) go to the owner.

**H89 addendum 1 (2026-11-09, read-only):** `GEN4/H89_STOPPED_ADDENDUM_1.md`. W17 is not a capacity barrier on the 2L generator (fixed evidence band, 15 needed tokens ≤ k 16); TG's wall is two-letter binding (letter-2 pattern, same 10 paths at 24,000 and 48,000); frozen SF2 is above the one-letter ceiling on **near** items in 4 / 4 runs with equal role accuracy (descriptive). Proposed H90: near-band query ablation on existing SF2 / TG checkpoints (inference only, ≈ 15 min) to test whether a local two-letter positive control already exists. Owner decision.

**H90 result (2026-11-09, exploratory, forward only):** `SF2_NEAR_BOTH_LETTERS` 4 / 4; `GEN4/H90_VERDICT.md`. Valid-input pair test on near items: frozen SF2 is correct on both queries of a pair differing only in letter 1 (or only in letter 2) about half the time, TG almost never for letter 1. A partial two-letter positive control exists inside the 2L task (near band, SF2). The open problems split: TG letter-1 use; SF2 far path (selection learning W30, closed far gate).

**H91 result (2026-11-09, forward only):** `GEN4/H91_VERDICT.md`. SF2: far keys carry 2–4 % of the decision-position weight in all 4 runs; selection drifts by seed (two runs away from the D3 band, s9 partly toward it) without raising that weight. TG: the decision position looks up the target letters directly (one head 0.38–0.57 on the queried row) but hardly attends to query letter 1. Candidate next experiments (owner): SF2 far-gate change or fixed-band selection screen; TG query-side change.

**H94 result (2026-11-09, training screen):** `IMPROVEMENT_NOT_DETECTED` 0 / 4; `GEN4/H94_VERDICT.md`. Far gate init 0: far pair change vs H88 within ±0.05 in every seed (largest +0.030), far weight 2–4 % → 22–59 %, selection drifted away from the D3 band (6 / 8), near accuracy lower in 3 / 4 (one near-chance with one-class bias). The gate drifts toward closing under weight decay 0 but stays open at 24k. Open, owner: series budget and stop rule; far-removal A/B (renormalised vs value-only) on H94 checkpoints; H93 gradient diagnostic; oracle or fixed-band selection arm; separate near/far softmax arm; letter-type split of pair rate.

**H95 result (2026-11-09, diagnostics):** `GEN4/H95_VERDICT.md`. Rule D → row 2 (candidate-oracle training arm, owner); Claude recommends against. New primary candidate for the far failure: at far, SF2 (both gate inits) answers both queries of a pair identically in 64–95 % of contexts, i.e. the decision ignores the query when the evidence is far, while near uses both letters. Removing far paths does not recover H94 near; an inference oracle does not help. TG is behaviourally letter-1 invariant (9 / 10 conditions). Candidate series (owner): far query sensitivity (why the query is used near but not far); TG letter-1 path check.
