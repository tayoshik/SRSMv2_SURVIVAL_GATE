# SRSM Advantage Search — Hypothesis Backlog and Queues

**Governing rule:** architecture → mechanism → predicted regime → preregistered test → observation, and **never** observation → favourable explanation → redesigned benchmark.
- **Discovery labels:** PROMISING / NEUTRAL / CONTRADICTED / BLOCKED.
- **Confirmation:** only a frozen confirmation stage can give CONFIRMED_SRSM_NICHE_ADVANTAGE.
- **Strongest-signal rule:** any discovery showing focal > T_global on ≥ 2 levels → freeze its artifacts, stop touching that test, run the hostile confound audit, and draft the confirmation preregistration.
- **No goalpost movement:** after an unfavourable observation, a new hypothesis ID / version is created; the old one is never rerun with changed criteria.

**Arms** (separate claims, never conflated):
- **S\*** — the frozen SRSM.
- **SF2** — the new SoftmaxFree architecture with learned salience, signed / dual normalization, streaming regularity and a state channel. It is labelled separately from S\* everywhere.
- **T_local**, **T_global**.

**Recorded parameter counts:** SF2 has additional parameters (salience, gate, state projections). For any SF2 > T_global finding, a **parameter-matched T_global** control (hint 61) is mandatory before promotion.

## Executed (results frozen)

| ID | Hypothesis | Status |
|---|---|---|
| H-DOM22 T01–T22 | general capability / cost | nS 0, nT 2, nI 14, nB 6 (immutable) |
| SG07 T07X | WRONG_SOURCE expanded | INCONCLUSIVE |
| SG08 T06X | same-parent wrong target | INCONCLUSIVE; both models near chance |
| SG09 T10X | wrong opcode | BLOCKED (dependent units) |
| NICHE N02 / N03 / N06 | distractor / near-wrong far-right / position | **no valid PROMISING signal**: decoy and majority shortcuts, S\* unlearned on N06 (`8ba1790`). Negative evidence recorded. |

## Discovery queue — ARH Stage A, wave 1 (preregistration in preparation; maps to hints)

| ID | Task | Hints | Mechanism probed | Strongest confound and control |
|---|---|---|---|---|
| ARH-E01 | long-range cause + misleading local cue | 09, 11 | sparse access (renewal / salience) | receptive field → T_global; renewal coincidence → ON/OFF strata |
| ARH-E02 | surface sentiment vs latent | 40 | signed / dual evidence | surface shortcut → polarity balanced by design (audit) |
| ARH-E04 | path dependence, identical final region | 19, 38 | state channel / far access | local shortcut impossible by construction; set-level unit |
| ARH-E05 | random vs hard distractors | 03, 33 | salience top-k, signed | majority shortcut → HARD distractors target *other* people, label-independent (audit) |
| ARH-E06 | missing evidence → INSUFFICIENT | 20 | state / uncertainty | class balance; false certainty reported |
| ARH-E09 | sparse salient event in a long context | 01, 33 | salience top-k | length artifact → format-shortcut audit |

## Backlog — wave 2 candidates, ranked by mechanism specificity × information gain × confound resistance

| Rank | ID | Hints | Prediction (focal > T_global because …) | Falsifier | Required controls |
|---|---|---|---|---|---|
| 1 | W2-H10 two remote events + local event must be combined | 10, 36, 100 | the state channel / sparse access integrates without averaging | focal ≤ T_global at ≥ 2 distance levels | T_global; each event alone gives a wrong answer (audit) |
| 2 | W2-H06/H55 authority vs majority (7 weak say A, 1 authoritative B) | 06, 04, 55 | signed / dual channels keep a decisive negative from being averaged away | focal ≤ T_global, or a majority shortcut solves it | reliability not revealed by style; majority-only baseline |
| 3 | W2-H12 role reversal of E01 (near correct, far wrong) | 12 | a genuine mechanism is consistent under reversal | asymmetric collapse | paired with E01 |
| 4 | W2-H16 false-transition resistance | 15, 16 | streaming regularity separates perturbation from regime change | false-transition rate ≥ T_global | matched noise ladder |
| 5 | W2-H51/52 recovery after corruption, delayed correction | 51, 52, 90 | renewal / state update recovers faster | recovery lag ≥ T_global | correction delay sweep |
| 6 | W2-H81 data-efficiency (1–100% of train) | 81 | the inductive bias helps at low data | no low-data gap | same seeds, same subsets |
| 7 | W2-H71/72 mechanism knockout and transfer into T_global | 71, 72 | an advantage disappears when the mechanism is knocked out | the advantage survives knockout | only after a PROMISING signal exists |
| 8 | W2-H59/60 capability / cost frontier at long context | 59, 60, 79, 80 | sparse cost below T_global at equal capability | — | **BLOCKED beyond MAX_LEN 1500** unless the protocol is changed with approval. In this implementation T_global ≡ T_local in cost (dense masked scores), so a cost-niche claim also needs a genuinely sparse T_global-cost baseline. |

**Recorded blockers:**
- Hints 09, 01 and 59 at ≥ 2500 positions and hints 78/79 at 10k–1M events are **BLOCKED** by the frozen MAX_LEN 1500 and by S\*'s O(T² log T) cost. SF2 is also O(T²) in its current dense implementation.
- Lifting these blockers is an owner decision.
