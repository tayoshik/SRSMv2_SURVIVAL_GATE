# EV03–EV06 — Generation 1: hypotheses, ranking, candidate cards

**Boundary.** The Evolution Lab is a separate track from DOE-N1 / N2.
- DOE-N1 and N2 evaluate only the frozen arms (S\*, SF2, T_local, T_global, and the preregistered N2 mechanism arms).
- No CAND / SF3 enters them.
- Evolution uses its own development generator and promotion generator (separate seeds, shorter contexts) and never touches the DOE-N1 test data.

## EV03 — 15 mechanism hypotheses (from `WEAKNESS_LEDGER.md`)

| # | Hypothesis | Weakness | Family |
|---|---|---|---|
| H01 | Streaming SF2: query-independent salience makes top-k streamable; a gather-based O(T·(w + k)) forward plus a recurrent EMA / state computes the **same function** as SF2 at sub-quadratic cost | W04 | cost / streaming (M12) |
| H02 | Query-conditioned selection: s_ij = sal_j + ⟨P_q h_i, P_k h_j⟩ (rank 8) lets different queries retrieve different far evidence | W05, W13 | routing (M1) |
| H03 | Uncertainty-triggered retrieval: a per-query far gate sigmoid(b + w·h_i) replaces the global scalar, so retrieval happens only when local evidence is insufficient | W07 | routing / uncertainty (M6) |
| H04 | Polarity dual channel: a learned polarity π_j = tanh(⟨c, h_j⟩) splits the value stream into support and opposition sums; contradictions are kept apart instead of cancelling | W09 | evidence (M4) |
| H05 | State-change admission: salience_j += β·‖m_j − m_{j−1}‖ (state-channel update magnitude), so events that change the latent state are retained | W08 | state (M5, M13) |
| H06 | Event-level salience: pool the 6-character line before scoring, so selection operates on events, not characters | W13 | compression (M8) |
| H07 | Exploration noise on top-k (Gumbel during training) gives unselected relevant keys a gradient | W06 | optimisation (not an architecture → no SF name) |
| H08 | Adaptive k: k_i = k_max·sigmoid(·) with a soft mask | W14 | M7 |
| H09 | Multi-timescale state: two state channels with fixed fast / slow decay floors | — | M2 |
| H10 | Hierarchical renewal: local window + episode summary every 64 positions + global top-k | — | M3 |
| H11 | Supersession eviction: a far key is masked once a later key with the same "address" (subject) is selected | — | M11 |
| H12 | Provenance tag: actor-identity subspace kept separate from content in values | — | M9 |
| H13 | Regularity × salience coupling: sal_j·(1 − laminar_j) (irregular **and** salient) instead of sal_j·laminar_j | — | M13 |
| H14 | Counterfactual importance: train salience to predict a one-step gradient-norm proxy of each key | — | M14 |
| H15 | Recovery memory: a reset gate in the state channel triggered by events opposite in polarity to the stored state | — | M10 |

## EV04 — Ranking

Criteria are scored 1–5: specificity, novelty, real-failure link, a nontrivial route to beating T_global, efficiency, implementation simplicity (higher = simpler), confound safety, falsifiability, SRSM compatibility.

| # | spec | nov | fail | >Tg | eff | simp | conf | fals | srsm | Σ |
|---|---|---|---|---|---|---|---|---|---|---|
| H01 | 5 | 3 | 5 | 4 (cost niche) | 5 | 3 | 5 | 5 | 5 | **40** |
| H03 | 5 | 4 | 4 | 3 | 5 | 5 | 4 | 4 | 4 | **38** |
| H05 | 4 | 4 | 3 | 3 | 4 | 4 | 4 | 4 | 5 | **35** |
| H04 | 4 | 4 | 3 | 3 | 4 | 4 | 4 | 4 | 4 | **34** |
| H02 | 5 | 2 | 4 | 3 | 3 | 4 | 3 | 5 | 2 | 31 |
| H13 | 4 | 3 | 2 | 2 | 5 | 5 | 4 | 4 | 5 | 34 |
| H06 | 4 | 3 | 3 | 3 | 4 | 3 | 3 | 4 | 4 | 31 |
| others | — | — | — | — | — | — | — | — | — | ≤ 30 |

## EV05 — Selection (portfolio: memory / routing + regularity / state + contradiction / evidence + one surprise)

| Candidate | Hypothesis | Portfolio slot |
|---|---|---|
| **CAND-SF2-001** | H01 streaming SF2 | cost / streaming |
| **CAND-SF2-002** | H03 uncertainty-triggered retrieval | memory / routing (**surprise**) |
| **CAND-SF2-003** | H05 state-change admission | regularity / state |
| **CAND-SF2-004** | H04 polarity dual channel | contradiction / evidence |

- H02 (query-conditioned selection) is held as the **first reserve**. It turns SF2 into a top-k Transformer: low SRSM identity, and it breaks streaming.
- H13 is the second reserve.

## EV06 — Candidate cards (written before implementation)

### CAND-SF2-001 — Streaming SF2 (H01)
| Field | Content |
|---|---|
| Parent | SF2 v1 (`dd5e6bd`) |
| Observed weakness | W04: SF2 is slower than T_global (40 vs 15 ms on ARH E06; 4.6 vs 0.5 s at 1443 positions) although its access pattern is sparse |
| Root cause | dense T×T materialisation of the candidate scores, the EMA weights and the state kernel |
| New mechanism | (i) the EMA and the state as linear recurrences (chunked scan); (ii) running top-k of the query-independent salience over the far prefix; (iii) attention computed only over w local + k far gathered keys |
| Why it should work | every SF2 quantity is a causal function that admits an incremental form; nothing semantic changes |
| Behavioural signature | outputs equal SF2's (max abs diff ≤ 1e-4 in float32 for identical weights); cost grows ~linearly in T |
| vs SF2 | identical capability, lower latency at long T |
| vs T_global | equal or worse accuracy; cheaper beyond a crossover length T\* |
| Compute effect | O(T·(w + k)·D) attention + O(T·k) selection |
| Strongest confound | non-equivalence (a silent semantic change) |
| Falsification | output mismatch above 1e-4, **or** no latency crossover vs T_global up to T = 8192 (1 thread) |
| Promotion criterion | equivalence + a measured crossover T\* ≤ 8192. Note the novelty gate: equivalent function, so this is an *implementation* (named **SF2-S**), not SF3, unless the streaming-append capability (O(w + k) per appended token) is demonstrated as a new capability |

### CAND-SF2-002 — Uncertainty-triggered remote retrieval (H03)
| Field | Content |
|---|---|
| Parent | SF2 v1 |
| Observed weakness | W07: the far mass share is one learned scalar per layer |
| Root cause | `far_gate` is not a function of the query |
| New mechanism | far-key scale ρ_i = sigmoid(b + ⟨w, h_i⟩), with b initialised to −4 and w to 0 (identical to SF2 at init) |
| Why it should work | when local evidence decides (NEAR cells), remote noise from 16 far keys can be shut off; when it does not (FAR cells), retrieval can be opened |
| Behavioural signature | ρ is higher on queries whose evidence is far than on near-evidence queries; fewer distractor-driven errors under hard distractors with near evidence |
| vs SF2 | ≥ SF2 on NEAR + hard-distractor items; ≈ on FAR |
| vs T_global | possible advantage under hard distractors, because T_global cannot gate remote access by confidence |
| Compute effect | negligible; enables skipping far retrieval when ρ < τ (streaming variant) |
| Strongest confound | gate collapse (always open or always closed) = SF2 with a different scalar |
| Falsification | after discovery training, the gate distribution at the decision position does not differ between NEAR and FAR cells (\|Δρ\| < 0.05), **or** forcing ρ to its mean does not change accuracy |
| Promotion criterion | the gate is used (difference + causal ablation) **and** CAND ≥ SF2 on the targeted cells |

### CAND-SF2-003 — State-change-gated admission (H05)
| Field | Content |
|---|---|
| Parent | SF2 v1 |
| Observed weakness | W08: memory admission (salience, state write gate) ignores whether an event changes the latent state |
| Root cause | sal_j = ⟨a, h_j⟩ uses the representation, not the state dynamics |
| New mechanism | salience_j += β·‖Δm_j‖ / (mean ‖Δm‖ + ε), where Δm_j is the state-channel update at j (computed from the state channel's own gate and value, before the output projection); β learned, init 0 |
| Why it should work | the decisive events in path-dependent and dynamic items are exactly those that write to the state |
| Behavioural signature | relevant subject events receive higher admission than distractors; gains concentrate in E (path dependence) and G (dynamic) cells |
| vs SF2 | > SF2 in E-on / G-dynamic cells |
| vs T_global | the only plausible route is the F × E crossover |
| Compute effect | +O(T·D) |
| Strongest confound | β stays ≈ 0 (mechanism never activated) |
| Falsification | \|β\| < 0.05 after training, or zeroing the state-change term does not change predictions in E / G cells |
| Promotion criterion | β is active, causal ablation hurts E / G cells, and CAND ≥ SF2 on them |

### CAND-SF2-004 — Polarity dual channel (H04)
| Field | Content |
|---|---|
| Parent | SF2 v1 |
| Observed weakness | W09: "signed" evidence sign = the sign of a q·k score, not of semantic polarity |
| Root cause | the signed channel normalises raw scores; values are not split by polarity |
| New mechanism | π_j = tanh(⟨c, h_j⟩); output += W_o2 [Σ_j w_ij·relu(π_j) v_j ‖ Σ_j w_ij·relu(−π_j) v_j] (support and opposition streams, concatenated and not cancelled); W_o2 init 0 |
| Why it should work | contradicting reports and decisive events are preserved as two quantities, so the head can weigh them rather than read their average |
| Behavioural signature | π separates s/p from c/n events; gains in C-high (contradiction) cells |
| vs SF2 | > SF2 on contradiction cells |
| vs T_global | possible in C-high × FAR cells |
| Compute effect | +1 value matmul |
| Strongest confound | an extra parameter / capacity effect |
| Falsification | π does not separate polarity (AUC < 0.6), or removing the opposition stream does not change C-high accuracy |
| Promotion criterion | mechanism active + causal ablation + CAND ≥ SF2 on C-high cells |

## Discovery protocol (frozen before any candidate result)

- **Development generator (`EV_DEV`).** DOE-N1 generator logic with 60 lines (363 positions); NEAR ≤ 60 positions, FAR ≥ 240.
  - Seeds `EV-DEV-*`, train families FAM1 / FAM2, 1024 scenarios over the full 2^7 factorial.
  - The validation slice is internal.
- **Promotion generator (`EV_PROMO`).** Same logic; seeds `EV-PROMO-*`, held-out FAM3 / FAM4, 1440 scenarios (the 16 fraction cells + 4 anchors, 72 each). Inspected **once** per candidate version.
- **Training budget.** NICHE-D2 optimiser and the ARH-v2 convergence control: patience 3, **cap 10** epochs, 1 seed.
- **Arms.** SF2 (parent control), T_global (hard control) and S\* (ancestor, where cost permits) are kept alongside each candidate.
- **Failure taxonomy.** Every failure is labelled A–F per the Evolution prompt §29: hypothesis wrong / implementation wrong / optimisation failed / never activated / dataset could not expose it / the comparator had a simpler solution.
