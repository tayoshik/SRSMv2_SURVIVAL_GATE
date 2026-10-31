# Generation 4 hypothesis cards H47–H55 (written 2026-10-31, before any implementation or run)

**Origin.**
- These come from the failures and the one PASS in the frozen MT-SUBJ run 2b verdict (`GEN3/RUN2_VERDICT.md`, `82b584d`) and from the READOUT exploratory stability audit (`9b1df2a`).
- Until now they existed only as one-line rows in `HYPOTHESIS_BACKLOG.md` (erratum in `RUN2_VERDICT.md`, `1333bff`).

**Freeze.**
- Every falsifier, success criterion and threshold below is frozen at the commit that adds this file.
- A later change needs an amendment committed **before** the affected run. Thresholds cannot change after results.

**Shared rules.**
- **Allowed development data:**
  - fresh MT generators with seed strings `GEN4-*`;
  - the existing MT-SUBJ train / val sets;
  - the MT-SUBJ TEST set, only for *diagnostics of already-frozen checkpoints* (READOUT A3), never for selection or tuning.
- **Forbidden:**
  - FAM5;
  - DOE-N2 TEST;
  - DOE-L TEST;
  - any DOE-22LEVEL corpus;
  - using the MT-SUBJ TEST to choose a regime, a hyper-parameter or a candidate.
- **Primary metric for all new MT experiments: FAR-EVIDENCE AUC.** This is the 3-class macro one-vs-rest AUC with s_c = logit_c − logsumexp_{j≠c} logit_j, as frozen in `GEN3/STABILITY_AUDIT_PLAN.md`. Accuracy is secondary.
- **Failure classes:**
  - HYPOTHESIS_WRONG;
  - MECHANISM_NOT_ACTIVATED;
  - IMPLEMENTATION_BUG;
  - OPTIMIZATION_FAILURE;
  - UNDERTRAINED;
  - TASK_UNINFORMATIVE;
  - SHORTCUT;
  - COMPARATOR_COLLAPSE;
  - COMPUTE_LIMIT;
  - UNRESOLVED.
- **Gating.** No candidate (H47–H50, H52) is trained before **LD-MT** (below) has produced a VALID_MT_REGIME. On MT-SUBJ as run, T_GLOBAL does not learn far retrieval, so a candidate verdict there would be TASK_UNINFORMATIVE by construction.
- **Generation limits** (owner, 2026-10-31):
  - active ≤ 5;
  - medium trainings ≤ 2;
  - expensive trainings ≤ 2;
  - no SF3 / SF4 naming.
- **Active set now:**
  1. LD-MT (H53 + H55);
  2. A3 READOUT analysis (incl. H51-style probes);
  3. H45 DX-1;
  4. H52;
  5. H54.
- **Parked:** H47–H50 and H51-ASSOC. Their cards are kept but they are not active.

---

## LD-MT — joint learnability DOE for H53 + H55 (MERGE RECORD)

**Change record.**
- H53 (difficulty ladder) and H55 (data / update limitation) were separate backlog rows. **They are merged here into one DOE, LD-MT**, because both ask "under which distance / data / budget regime does T_GLOBAL learn far retrieval on MT?". Separate experiments would re-run the same anchor cell.
- H54 (near-miss ID binding) is included as factor D.
- The merge is recorded before any implementation.

| Field | Content |
|---|---|
| ID | LD-MT (covers H53, H55, factor D for H54) |
| Parent architecture | T_GLOBAL (TG, `mt_subj.py` `Softmax`). T_LOCAL is used only as a triviality control. |
| Observed weakness | W16. MT-SUBJ run 2b: TG far acc 0.379 vs far majority 0.371. |
| Causal hypothesis | TG's far failure on MT is a regime problem: too few examples (H55), too few updates (H55), distance (H53) or near-miss binding difficulty (H54). It is not a property of the task class. |
| Mechanism | none (task / regime screening). Goal: **find a learnable but non-trivial regime**, not make TG win. |
| Expected signature | far AUC rises with B (data) and C (updates). It is lower for A+ (long distance) and D+ (near-miss). |
| Strongest confound | a regime that TG learns through a local or positional shortcut. Controlled by the T_LOCAL triviality check and by generator invariants: the label is the verb of the single event whose target is x, distractor verbs are uniform over 7 letters, and x appears only in the relevant event and the query. |
| Design | 2^(4−1) fractional factorial, resolution IV, D = ABC (D-optimal for main effects with 8 runs). TG, model seed 1. |
| Factor A, distance | A− far ∈ [42, 84] tokens; A+ far ≥ 90 (as MT-SUBJ). Near ≤ 36. 30 events, T = 183 fixed. Both far ranges exceed the TL receptive field (2 × 16 window ≈ 31). |
| Factor B, training examples | B− 32,768 (as MT-SUBJ); B+ 131,072 |
| Factor C, updates | C− 3,000 steps; C+ 12,000 steps. Batch 16, lr 3e-4, AdamW as MT-SUBJ. |
| Factor D, near-miss distractor share | D− 0.0; D+ 0.5 (as MT-SUBJ) |
| Runs (A, B, C, D) | (−−−−), **(+−−+) = MT-SUBJ anchor**, (−+−+), (++−−), (−−++), (+−+−), (−++−), (++++) |
| Data | train `GEN4-LD-train-<cell>`; dev-eval 2,000 items `GEN4-LD-dev-<cell>` (selection allowed); held-out `GEN4-LD-test-<cell>` 2,000 items (generated, **not evaluated in LD-MT**; reserved for later candidate comparisons) |
| Primary response | far AUC on dev-eval, with an item-bootstrap 95% interval (2,000 resamples, seed 20263601) |
| Secondary | far acc − far majority; far predicted-class max share; final / best val loss; the learning curve every 500 steps (H55 slope: far AUC at the last two checkpoints) |
| **LEARNABLE (frozen)** | far AUC ≥ 0.65 **and** bootstrap LB > 0.55 **and** max far predicted-class share < 0.90. This is the DOE-L L1 / L2 analogue. |
| **NON_TRIVIAL (frozen)** | T_LOCAL trained in the same cell (seed 1) has far AUC < 0.60 |
| **Selection rule (mechanical)** | Among LEARNABLE cells, prefer A+; then D+; then the lower C; then the lower B. The first such cell that is also NON_TRIVIAL is the candidate regime. |
| **VALID_MT_REGIME (frozen)** | the candidate regime **and** TG seeds 2 and 3 in that cell both LEARNABLE |
| Escalation if 0 / 8 LEARNABLE (bounded, frozen) | one cell (A−, B 524,288, C 48,000, D−), TG seed 1. If not LEARNABLE → LD-MT verdict **NO_LEARNABLE_REGIME_AT_BUDGET**: W16 strengthened, report to the owner. Any further compute needs the owner. |
| Failure classification | NO_LEARNABLE_REGIME → UNDERTRAINED vs TASK_UNINFORMATIVE, decided by the H55 slope: still rising at the last checkpoint → UNDERTRAINED |
| Compute estimate | TG ≈ 0.21 s / step at T = 183, 3 threads. 4 × 11 min + 4 × 43 min ≈ 3.6 h single lane. T_LOCAL controls ≈ 11–43 min each. Seeds 2–3 ≈ 0.4–1.5 h. Escalation ≈ 3 h. Memory ≈ 0.6 GB per run. Runs beside DOE-L Stage 2. |

## H52 STATE-READOUT — SRSM-native query-conditioned read at the decision position

**Definition change, recorded before implementation.**
- The backlog row said "ASSOC + READ (H38 × H28)". But ASSOC already performs a query-conditioned associative read at **every** position inside each layer: o_t = Σ_j dec(t, j) g_j (q_t · k_j) v_j (`mt_subj.py` `Assoc.state`). What READOUT added and ASSOC lacks is a **decision-position read of the final-layer states, added directly to the classifier input**.
- So H52 is defined as **SF2 (unchanged layers) + a decision-position read whose operator is an associative state instead of softmax**. The parent is SF2, not ASSOC.
- This makes H52 a one-operator contrast to READOUT: softmax over T tokens vs a gated, decayed outer-product state.
- The ASSOC-parent variant is kept as H52b (parked).

| Field | Content |
|---|---|
| ID / candidate | H52 / CAND_SF2_011 (assigned when implemented) |
| Parent | SF2 (`SF2Attention` w 16, k 16; layers unchanged) |
| Observed weakness | W17 (query-independent far selection, code-verified); W18 (the state cannot be queried by content) |
| Causal hypothesis | READOUT's far gain (exploratory, 6 / 6 seeds) comes from **query-conditioned** access at the decision position, not from softmax over all tokens as such. A content-addressable state read gives the same gain. |
| Exact definition | Final states x_j = LN(block-2 output), j = 0..T−1; z = x_{T−1}. Per head h (H = 4, d_h = 16): k_j = normalize(W_k x_j), v_j = W_v x_j, write gate g_j = σ(w_g · x_j), forget f_j = σ(w_f · x_j + b_f), b_f init −4. State S_t = (1 − f_t) S_{t−1} + g_t k_t v_tᵀ, S_{−1} = 0 (d_h × d_h per head). Query q = normalize(W_q z). Read o = concat_h (S_{T−1}ᵀ q), z' = z + W_o o; logits = head(z'). |
| Causality | S_{T−1} contains only positions ≤ T−1, the decision position included. Causal like READOUT. |
| Complexity | write O(T · d²) for the projections + O(T · H · d_h²) for the state; read O(H · d_h²), independent of T. Memory O(H · d_h²) state, streaming-compatible. Compare READOUT: read O(T · d), keeps O(T · d) states. |
| Not claimed | not "sparse retrieval": the state is dense over all writes. |
| Added parameters | W_k, W_v, W_q, W_o (4 × 64 × 64) + w_g, w_f (≈ 16.6 k) vs READOUT's 12.3 k. The parameter count is reported. A capacity control is in the falsifier. |
| Expected signature | (i) clamping the write (g = 0) at the relevant row lowers far AUC; (ii) the retrieval score r_j = Π_{i>j}(1 − f_i) · g_j · (q · k_j) is higher on the relevant row than the mean distractor row (ratio > 2) |
| Strongest confound | an extra pooled global feature (any read of the context) rather than query-conditioning. Control arm **H52-UQ**: identical but q is a learned constant vector (not from z). |
| Evaluation | only in VALID_MT_REGIME (LD-MT). Arms H52, H52-UQ, SF2, READOUT; seeds 1–3 paired; dev-eval for monitoring; the frozen LD-MT held-out set for the verdict. |
| **Falsifier (frozen)** | H52 is FALSIFIED if any of: (a) mean far AUC (3 seeds) ≤ SF2 mean + 0.05; (b) mean far AUC ≤ H52-UQ mean + 0.02, so no query-conditioning effect; (c) the relevant-row write clamp lowers far AUC by < 0.02 (mean over seeds), i.e. MECHANISM_NOT_ACTIVATED |
| Success | not falsified. Then report H52 − READOUT. "SRSM-native read matches the hybrid" iff mean H52 ≥ READOUT mean − 0.02. |
| If it beats T_GLOBAL in the regime | STRONG-SIGNAL protocol (owner 2026-10-31 §13): stop tuning, freeze, hostile review, fresh confirmation preregistration, report to the owner |
| Failure classification | (a) with (c) → MECHANISM_NOT_ACTIVATED; (a) with the mechanism active → HYPOTHESIS_WRONG; (b) only → the gain is not query-conditioned (HYPOTHESIS_WRONG for the query-conditioning claim) |
| Compute | 3 seeds × 4 arms = 12 SF2-family runs. At the C− budget ≈ 0.5 h each ≈ 6 h single lane; at C+ ≈ 2 h each ≈ 24 h. This counts as one **expensive** training of the generation. More than 2× this estimate → owner. |

## H53 / H55

Merged into LD-MT (above). H53 = factor A (distance) plus the regime search. H55 = factors B and C and the learning-curve slope.

## H54 — near-miss ID binding

| Field | Content |
|---|---|
| Observed | near accuracy plateaus at ≈ 0.62–0.68 in every MT-SUBJ arm, including T_LOCAL |
| Hypothesis | 2-character IDs with a shared letter (near-miss) need bigram binding. The plateau comes from near-miss items. |
| Test (no training) | for the frozen run 2b / audit checkpoints, split TEST near accuracy by the item's near-miss flag (re-generated from the TEST RNG; no model change) |
| Falsifier | near accuracy on near-miss items ≥ near accuracy on clean items − 0.05 (mean over the arms) |
| Also | factor D of LD-MT |
| Classification | descriptive only (no architecture claim) |

## H51 — retention diagnostic (ASSOC, checkpoint-only)

| Field | Content |
|---|---|
| Hypothesis | forget bias −4 lets ASSOC erase far events before the decision position |
| Test | ASSOC seed-1 checkpoint: Π(1 − f) from the relevant row to T−1 per head, far vs near items; far accuracy by distance bucket |
| Falsifier | mean retention of far relevant rows ≥ 0.5 in at least one head |
| Status | PARKED, cheap. Runs after A3 if time allows (ASSOC has only seed 1). |

## H45 DX-1 (existing card in `GEN3_HYPOTHESES.md`, made concrete here)

| Field | Content |
|---|---|
| Arm | TG + auxiliary per-position loss: a linear head on the final states predicts "this position belongs to the relevant event row" (BCE, positive weight 1); total loss = CE + λ · BCE, **λ = 1.0 (single value, no tuning)** |
| Cell | LD-MT anchor cell (+−−+) = MT-SUBJ condition. Seed 1. |
| Falsifier | far AUC (dev-eval) with aux ≤ TG anchor far AUC + 0.05 |
| Maximum classification | **SUPERVISION_STRUCTURE_SIGNAL**. Never an architecture claim. The auxiliary label uses oracle row positions (development only). |
| Compute | ≈ 11 min |

## H47–H50 (PARKED until VALID_MT_REGIME)

| ID | Parent | Mechanism | Falsifier (frozen) | Compute |
|---|---|---|---|---|
| H47 QSAL-AUX | QSAL (H27) | QSAL + BCE on "the selected key belongs to the relevant row" at the decision position | the hit rate stays ≤ 2× chance, or far AUC ≤ SF2 + 0.05 | medium |
| H48 QSAL-EVT | QSAL | selection keys from event-pooled vectors (mean over a row's 6 states) instead of characters | the same as H47 | medium |
| H49 QSAL-ANNEAL | QSAL | the softmax over all far candidates anneals to top-k over the first half of training | the same as H47 | medium |
| H50 ASSOC-EVT | ASSOC (H38) | the write happens only at row ends (';'), with key = target-ID states and value = verb state | far AUC ≤ SF2 + 0.05, or the write clamp at the relevant row changes far AUC by < 0.02 | medium |

**Failure classification for H47–H50:** the same classes as above. Each failure must yield ≥ 3 new hypotheses.

## LD-MT run specification on MT-SUBJ-v2-CLEAN (appended 2026-10-31, BEFORE any LD-MT run)

**Basis:**
- owner decision 2026-10-31 §12: LD-MT uses MT-SUBJ-v2-CLEAN only;
- amendment `1b7aab7`, audit freeze `249294c` (gate PASS).

**Unchanged.** Every frozen LD-MT rule above: factors, the 8 runs, LEARNABLE, NON_TRIVIAL, the selection rule, VALID_MT_REGIME, the escalation and the failure classification.

**This spec pins the points the card left open.**

**Code and data:**
- Code: `GEN4/ld_mt.py`. Models and recipe are imported unchanged from `GEN3/mt_subj.py`: d 64, 2 layers, 4 heads, batch 16, AdamW lr 3e-4, betas (0.9, 0.95), wd 0, clip 1.0, batches sampled by `random.Random`.
- The code checks the frozen v2 sha256.
- Generator config per cell: A+ → `Aplus`, A− → `Aminus`; D+ → p_hard 0.5, D− → 0.0.
- Data seeds: `GEN4-LDv2-{train,dev,test}-<cell>`. The test split is generated and fingerprinted only; it is **not evaluated**.

**Primary response:**
- far AUC on dev-eval at the **final checkpoint**. There is no checkpoint selection, so no selection bias on dev.
- The maximum over the 500-step checkpoints is reported as secondary only. It never enters LEARNABLE.
- Bootstrap CI: far items, 2,000 resamples, seed 20263601.

**H55 slope** = far AUC(final) − far AUC(final − 500 steps). "Still rising" means > 0.

**Order** (one lane, beside DOE-L Stage 2; medium compute):
1. the 8 TG seed-1 cells, in card order;
2. then mechanically:
   - T_LOCAL seed 1 in the LEARNABLE cells, in selection-rule order, until a NON_TRIVIAL one is found;
   - then TG seeds 2 and 3 in that cell;
   - or the escalation cell if 0 / 8 cells are LEARNABLE.

**Reporting.** The outputs (`GEN4/RESULTS_LDMT/`) are development-only. They are never a capability claim.
