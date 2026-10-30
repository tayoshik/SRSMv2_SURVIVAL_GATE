# Generation 3 — Architecture hypotheses (Foundry EV-04 / EV-05 / EV-06, 2026-10-30)

## Inputs (EV-01 / EV-02)

**Evidence read:**
- DOE-N2-A final report / R1: all 10 arm-seeds collapse. SF2 far AUC 0.500 (3 / 3), near AUC 0.54–0.58.
- DOE-L Stage 1: T_GLOBAL 0 / 8 regimes.
- GEN1 / GEN2 records:
  - CAND-002 and CAND-004: MECHANISM_NOT_ACTIVATED;
  - CAND-003: OPTIMIZATION_FAILURE;
  - CAND-001: streaming SF2, equivalent; dev-stage cost crossover at 4,096 positions.

**SF2 source re-audit.** New weaknesses W16–W20 (`WEAKNESS_LEDGER.md`). The central one is **W17, subject-after-evidence blindness**: query-independent far selection cannot fetch subject-specific evidence when the subject is stated last.

**Rules:**
- No candidate uses N2-A TEST or FAM5.
- Discovery uses new development generators and seeds only.
- Card fields follow Foundry §7. Fields are abbreviated where the meaning is direct.

## Card format

Each card gives:
- the parent and the weakness it addresses;
- the root cause;
- the mechanism (+), and what is removed or replaced (−);
- why it should work;
- the predicted signature;
- the prediction vs SF2 and vs T_GLOBAL;
- latency and memory;
- the strongest confound;
- the falsifier;
- the promotion criterion.

## Family A — Memory / Routing

### H27 Q-SAL — query-conditioned far selection

- **Parent / weakness:** SF2; W05, W17.
- **Root cause:** sal_j does not depend on the query t, so the decision position cannot ask "events about x".
- **Mechanism:**
  - (+) sal_tj = ⟨P_q h_t, P_k h_j⟩ / √r, low rank r = 16; top-k per query via chunked scoring (O(T·T/C) score blocks, no T × T at once).
  - (−) the query-independent salience vector.
- **Why it should work:** the selected far keys can match the subject's ID.
- **Signature:** the relevant line enters the decision position's top-k far above chance.
- **Prediction:** vs SF2, far AUC > SF2 on subject-conditioned retrieval; vs T_GLOBAL, ≈ at short T, cheaper at long T.
- **Cost:** latency +O(T·k·r) selection + candidate scoring; memory O(T·k).
- **Strongest confound:** gains could come from extra parameters or capacity. Control: SF2 with the same r added as query-independent.
- **Falsifier:**
  - on micro-task MT-SUBJ (below), the relevant-line top-k hit rate at the decision position is ≤ 2× chance; **or**
  - far accuracy ≤ SF2 + 0.05.
- **Promotion:** hit rate and far accuracy both above SF2, ablating the query term restores SF2 behaviour, and cost is measured.

### H28 READOUT — decision-position global readout (hybrid)

- **Parent / weakness:** SF2; W17, W20.
- **Root cause:** the decision is formed where no far route can depend on the question.
- **Mechanism:** (+) one softmax cross-attention read at the decision position only (query = decision hidden state, keys = final-layer states). O(T), not O(T²).
- **Why it should work:** it is the cheapest possible "question-aware" access.
- **Signature:** readout attention mass on the relevant lines.
- **Prediction:** vs SF2, far ↑; vs T_GLOBAL, ≈ or slightly below.
- **Cost:** latency +O(T·d); memory O(T·d), already held.
- **Strongest confound:** it is plainly Transformer attention, so a gain is a transfer *to* SF2, not an SRSM mechanism.
- **Falsifier:** readout mass on relevant lines ≤ uniform, or far accuracy ≤ SF2 + 0.05.
- **Promotion:** only as a hybrid (TRANSFERABLE in reverse); never as "SRSM advantage".

### H29 EVENT — event-level memory slots

- **Parent / weakness:** SF2; W13.
- **Mechanism:**
  - (+) pool each 6-character line into one event vector after the local window, and select or retrieve over events (≈ 240) rather than characters (1,443);
  - (−) character-level far keys.
- **Signature:** the selection unit becomes an event.
- **Cost:** latency ↓ (k over T / 6), memory ↓.
- **Strongest confound:** the line format is task-specific; pooling uses known line boundaries.
- **Falsifier:** no hit-rate gain over character-level selection with an equal number of keys.
- **Promotion:** gain plus robustness to unaligned line boundaries.

### H30 EXPLORE — Gumbel / straight-through top-k (= H07)

- **Parent / weakness:** SF2; W06.
- **Note:** a training trick, so no SF name is possible.
- **Falsifier:** no change in the hit-rate learning curve.

### H31 ADAPT-K — adaptive k from the score margin (= H08)

- **Parent / weakness:** SF2 or H27; W14.
- **Mechanism:** k_t is chosen so that the selected mass reaches τ (learned).
- **Signature:** k is small on easy items and large on hard items.
- **Falsifier:** the k distribution does not differ between near-evidence and far-evidence items (d < 0.3), or accuracy drops > 0.02 at matched cost.

## Family B — Contradiction / Evidence

### H32 SUFF — evidence-sufficiency detector

- **Parent / weakness:** SF2 (or H27); W16, W20.
- **Root cause:** "is the decisive element visible in the retrieved event?" is never asked explicitly.
- **Mechanism:**
  - (+) for each retrieved far event, a small match head computes m_j = σ(subject match) · σ(element visible);
  - (+) the insufficiency logit is fed from 1 − max_j m_j.
- **Signature:** m_j is high on the present twin's decisive line and low on the missing twin's.
- **Prediction:** vs SF2, twin AUC ↑; vs T_GLOBAL, ≈ or ↑ at small data.
- **Strongest confound:** the head may learn the swap location (M) rather than visibility. Control: the pair-equivalence audit of the M distribution.
- **Falsifier:** the m_j twin difference is not larger on the decisive line than on M (paired d < 0.3).
- **Promotion:** the m_j causal intervention (force m_j = 0) flips insufficiency in the predicted direction.

### H33 REDACT — redaction-aware value channel

- **Parent / weakness:** SF2; W09.
- **Mechanism:** (+) a separate value stream for "element masked", marked by `?`, at the retrieved position.
- **Falsifier:** ablating the stream does not change twin discrimination.

### H34 CONTRA-SAL — contradiction-aware salience (Foundry Candidate A)

- **Parent / weakness:** SF2; W09.
- **Mechanism:** (+) sal_j += β · |polarity_j − state polarity|.
- **Note:** earlier polarity evidence was CAND-004: a representation was learned but not used.
- **Falsifier:** retention or selection of contradicting events is not above non-contradicting events of equal salience.

### H35 POL-SLOT — route polarity to a decision slot (= H21)

- **Parent / weakness:** CAND-004.
- **Falsifier:** the decision does not change when the polarity slot is clamped.

## Family C — State transition / Temporal state

### H36 TRANSITION-SAL — state-transition importance (Foundry Candidate B)

- **Parent / weakness:** SF2; W08.
- **Mechanism:** (+) sal_j × ‖Δm_j‖, the predicted state change.
- **Note:** CAND-003, a precursor, was UNRESOLVED because it never left collapse.
- **Falsifier:** events that change the latent state are not selected more than equally salient non-changing events.

### H37 MULTI-TS — multi-timescale state (Foundry Candidate D)

- **Parent / weakness:** SF2.
- **Mechanism:** (+) 3 state channels with gates constrained to decay bands (≈ 10, 100, 1,000 positions).
- **Falsifier:** no channel specialisation (band usage entropy ≈ uniform), or no gain at d > 500.

### H38 ASSOC — gated associative state (outer-product memory with learned forgetting) — SURPRISE

- **Derived from:** the source audit W17 + W18.
- **Parent / weakness:** SF2.
- **Root cause:** evidence arrives before the question. Remembering *for later questions* requires a content-addressable store, not a single summary vector or a query-blind top-k.
- **Mechanism:**
  - (+) S_t = (1 − f_t) S_{t−1} + g_t k_t v_tᵀ (per head; k, v from h_t; f_t a learned forget gate (Candidate E), g_t a learned write gate);
  - (+) read o_t = S_t q_t at every position, so the decision position reads with the subject as its query;
  - (−) SF2's vector state channel G.
- **Why it should work:** it stores events keyed by their content, and lets the end-of-sequence question retrieve them. O(1) per-token streaming update.
- **Signature:** the read at the decision position correlates with the subject-matched value; removing the write of the relevant line (g_j = 0) removes the effect.
- **Prediction:** vs SF2, far ↑ (structural); vs T_GLOBAL, ≈ at small distractor load, ↓ under capacity interference (many similar keys); far cheaper at long T and in streaming.
- **Cost:** latency O(T·d_k·d_v); memory O(d_k·d_v) state; streaming per event O(d_k·d_v).
- **Strongest confound:** it is linear attention, known prior art (GLA / RetNet / Mamba-2 family). Novelty must come from the SRSM coupling (salience-gated write g_t, regularity-gated forgetting), and that coupling must be shown to matter.
- **Falsifier:**
  - on MT-SUBJ, far accuracy ≤ SF2 + 0.05; **or**
  - clamping g at the relevant line does not reduce accuracy (MECHANISM_NOT_ACTIVATED).
- **Promotion:** a qualitatively new behaviour vs SF2 (subject-after-evidence recall), streaming cost measured, and the salience-coupled write gate beats an uncoupled gate in an ablation.

### H39 EVICT — learned eviction for the far pool (Foundry Candidate E)

- **Parent / weakness:** H27 / SF2.
- **Mechanism:** (+) a retention score; carried top-k entries are evicted by learned score, not raw salience.
- **Falsifier:** evicted events are not less relevant than retained ones (relevance by oracle label).

### H40 RECOVER — recovery reset gate (= H15)

- **Falsifier:** the reset is not triggered at labelled recovery events above base rate.

## Family D — Efficiency / Streaming

### H41 STREAM — streaming per-event update of SF2 (CAND-001 incremental form) vs T_GLOBAL recomputation / KV-cache

- **Parent / weakness:** CAND-001; W04.
- **Signature:** per-event latency flat in history length for SF2-S, growing for T_GLOBAL recomputation and linear for KV-cache.
- **Falsifier:** the per-event cost of SF2-S grows ≥ linearly with T, or it is not below KV-cached T_GLOBAL at T ≥ 4,096.
- **Promotion:** a streaming niche (Foundry §27).

### H42 COMPRESS — event-level compression for cost (pairs with H29)

- **Falsifier:** no cost reduction at equal accuracy.

### H43 MINUS-F — SF2 without regularity (remove F)

- **Parent / weakness:** SF2; W10.
- **Hypothesis:** F (laminar gating) adds nothing.
- **Falsifier:** removing F lowers MT accuracy by > 0.02 or changes selection hit rate.
- **Outcome either way:** an architecture simplification, informative both ways.

## Surprise / cross-cutting

### H44 HYB-QSAL — T_GLOBAL backbone + Q-SAL far memory (hybrid)

- **Parent:** T_GLOBAL.
- **Mechanism:** (+) local softmax window + Q-SAL top-k far keys, softmax normalisation (no signed / cap).
- **Role:** the transplant counterpart of H27 (Foundry §25).
- **Falsifier:** ≤ T_GLOBAL at long T in accuracy and not cheaper.

### H45 DX-1 — auxiliary retrieval supervision

- **Type:** training-signal diagnostic, **not** an architecture.
- **Hypothesis:** W16 is credit assignment. Adding a per-position auxiliary loss ("does this event concern the subject") makes T_GLOBAL learn the dev task.
- **Falsifier:** T_GLOBAL stays at chance with the auxiliary loss.
- **Use:** decides whether the dev task is informative (TASK_UNINFORMATIVE vs OPTIMIZATION_FAILURE).

### H46 QFIRST-DX — query-first rendering

- **Type:** diagnostic only (an oracle-preserving task change; never for capability).
- **Hypothesis:** if SF2 learns far retrieval when the subject is stated first, W17 is the cause of its N2 far failure.
- **Falsifier:** SF2 is still at chance with the query first.

## EV-05 Ranking

Scoring is conceptual (information gain × importance × specificity × falsifiability × value ÷ cost ÷ confound):

| Rank | ID | Family | Why it ranks here |
|---|---|---|---|
| 1 | **H38 ASSOC** (surprise) | C (+ D) | Directly targets W17 / W18, which is the strongest code-level explanation of SF2's N2 far failure. Qualitatively new behaviour, recall of earlier evidence by a later question. Streaming value. Both outcomes informative. |
| 2 | **H27 Q-SAL** | A | Minimal one-cause change of SF2's selector, and the cleanest test of W17. Pairs with H44 for transplant. |
| 3 | **H32 SUFF** | B | Targets the twin decision itself (visibility of the decisive element). Mechanism directly probeable. |
| 4 | **H41 STREAM** | D | No training. Measures a niche (streaming) that does not depend on the unlearnable task. |
| 5 | **H28 READOUT** | A (hybrid control) | The cheapest question-aware access. Tells whether any question-conditioned read suffices. Serves as the positive control for H27 / H38. |

**Diagnostics run alongside (not candidates):**
- H46 QFIRST-DX and H45 DX-1. They decide whether W17 and W16 are real and whether the dev task is informative.

**Not selected now:** H29–H31, H33–H37, H39, H40, H42–H44. They stay RANKED in the backlog with reasons.

## Micro-task MT-SUBJ (new development generator; seeds `GEN3-MT-*`)

**Construction:**
- N events "AB v CD;" (the N1 line grammar, fresh pools);
- the subject x is stated **last**: `?` + x;
- label = the verb of the single event whose target is x (s / c / k → 3 classes);
- distractor events use other targets, with near-miss IDs in half the items;
- the relevant event's distance is drawn from {near ≤ 48, far ≥ 120}, with T = 300 (50 events).

**Expected behaviour:**
- T_GLOBAL should learn it;
- T_LOCAL must fail on far items (a positive control);
- SF2 is predicted to fail on far items **if W17 holds**.

**Sizes:** small (d_model 64, 2 layers, 4 heads, T 300). Training 4,000 steps, batch 32, 2 threads, ≤ 1.5 GB (DOE-L O-L2 rule).

## EV-06 Falsifiers

The falsifiers are frozen above, before any implementation. Thresholds:
- **far accuracy:** "+0.05";
- **hit rate:** "2× chance";
- **paired d:** 0.3.

They are fixed here, and any change after results is forbidden.
