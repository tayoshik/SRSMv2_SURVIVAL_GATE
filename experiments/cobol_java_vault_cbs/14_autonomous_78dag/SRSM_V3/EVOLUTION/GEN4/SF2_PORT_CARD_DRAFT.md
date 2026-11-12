# SF2 port card (DRAFT; nothing frozen, nothing run)

**Status.** Draft for the owner and the external review. Every value marked **[freeze]** is open and is fixed only when the card is frozen.

**Inputs:**
- `QUERY_POSITIONS_181_182.md`;
- `E0_RESULT.md` (`E0_ALL`);
- `L1_CONFIRM_RESULT.md` with addendum A;
- `A2_AUDIT_RESULT.md`, `S1_VERDICT.md`, `SF2_LINE_CLOSING.md`;
- `S32_DIAG_RESULT.md`.

**Owner permission (2026-11-12).** SF2 may be modified. The frozen `SF2/srsm_sf2_attention.py` (`dd5e6bd`) stays untouched as the reference. Modified versions go in a new file.

## 0. History: why A2-type and L1-type are the candidates

The owner / ChatGPT draft is adopted. Corrections and additions from the records are marked ⟨…⟩.

**Starting point.** In the SF2 line, far two-letter matching in the natural condition was never reached.
- H88 / H89: K = 0 / 4 at 24k, not learnable. ⟨RL-033⟩
- H94: opening the gate gave far mass but no relevant far pair gain, with near loss in 3 / 4. ⟨RL-039⟩
- S1: training with the queried row forced in through a gate bypass gave copying of the supplied row (O1). Query matching and mass across the gate were not reached. Under Oq-m, the natural near result collapsed (near triple 0.00 vs sham 0.37). ⟨RL-046⟩
- The current-specification line was closed at layer 3: 「供給した行を迂回して写すことはできたが、問いとの照合と、gate を越える質量はどちらも成立しなかった」. ⟨RL-048⟩

**Why L1 (the shift) became a candidate.** The stage-0 branch rule left PC-SHIFT1 as the only new option to test whether the task is learnable at all ⟨RL-049⟩. The model was TG plus a zero-initialised one-token shift into q / k / v, with generator and task unchanged.
- Development: 2 / 2 seeds passed. ⟨RL-050⟩
- Confirmation: 3 / 4 new seeds ⟨RL-051⟩, audited ⟨RL-052⟩.
- E0: no position, query-ignore, one-letter-decoy or T5 leakage sign in the 5 passing runs. ⟨RL-053⟩

What this establishes is that far two-letter matching on 2L D3 is learnable **by TG with this prior within 48k**. It is ⟨not⟩ shown for SF2, nor under SF2's query-blind far access.

**Why A2 became a candidate.** SF2's design goal is query-conditioned selection of far rows. The A2 audit ⟨RL-047⟩ found three things:
- (item 1, PARTIAL) letter 1 at 182's block-1 input was identifiable ≥ 0.90 in only 3 / 8 models;
- (item 2, PASS) the selector's gradient reaches selected keys only; never-selected keys get exactly 0 (W30);
- (item 3, BYPASS_ESSENTIAL) without the bypass, far mass stays ≈ 0.01.

It proposed a selector that reads 181 + 182. ⟨The draft's phrase 「L1 で得た知見（soft 選択からの段階化、質量経路の分離…）」 is not supported: L1 says nothing about selection or mass. Those needs come from the A2 audit, H94 and S1, not from L1. Only "a one-token shift supplies letter 1 at 182 and two-letter keys" carries over from L1, and E0 / s32-D3 show the layer-1 shift carries letter 1 in a passing seed.⟩

**Relation between the two.** They are different estimands, not rival implementations of one idea (`QUERY_POSITIONS_181_182.md` §3):
- **(b) L1-type** (shift inside SF2 attention) gives two-letter keys and query, but leaves far selection query-blind (W17).
- **(a) A2-type** makes far selection query-dependent.

**Prior expectation (recorded, not a rule).** From W17 and H94, (b) alone may fail because of selection and the gate, not because of matching.

**Do 181 / 182 carry answer information (relevant for reading an (a) pass)?**
- No. They are the query letters. The label is the verb of the row whose target equals them, and nothing at 180–182 encodes the verb (`mt_subj_v3.render`, `oracle`). So (a) gives the selector the **query**, not the answer.
- Every model already sees 181 / 182 at the decision position through the local window. What (a) adds is the use of the query in **far selection**, which is exactly the estimand.
- Hence no extra restriction on reading an (a) pass is needed beyond §1. It does not show anything about frozen SF2.

## 1. Estimand and claims

**Per modified condition:** does SF2 with that modification reach the registered criteria (§3) on 2L D3, far 98–122, natural condition?

**Not claimed:**
- superiority of (a) over (b) or vice versa: seeds are few, so it is stated explicitly that **no ranking is claimed**;
- mechanism;
- generality beyond 2L D3.

## 2. Conditions [freeze]

| Code | Condition | File |
|---|---|---|
| B | frozen SF2 (H88 recipe), at the card's budget | `SF2/srsm_sf2_attention.py`, unchanged |
| (b) | SF2 + zero-initialised one-token shift on the attention input: q, k, v from h_t + W·h_{t−1}, in both layers; salience on h_t unchanged [freeze: whether salience also sees the shifted input] | new `SF2/srsm_sf2_shift.py` |
| (a) | SF2 + query-conditioned selector: far score s(t, j) = ⟨U·[h_t; h_{t−1}], V·h_j⟩ + the frozen salience term, with U, V zero-initialised so it starts as the frozen SF2; plus a mass route [freeze: options below] | new `SF2/srsm_sf2_qsel.py` |
| (a+b) | both | [freeze: include or not; if not, the interaction is **untested** and is stated so] |

**Mass route options for (a)** [freeze, owner]:
- (i) the frozen gate (−4 init), which is likely binding (A2 audit item 3);
- (ii) gate init 0 (as H94, which gave no gain alone);
- (iii) separate normalisation of selected far keys (the "separate-softmax arm" left open in RL-039).

Recommendation: (iii). It is the one route not yet tested. Because it is a new mechanism, it is an owner decision.

**Training.** H85 / H88 recipe: λ 1.0, AdamW 3e-4, batch 16, 2 threads; data and order per seed as L1. Budget [freeze]: 48k as L1, or 24k as H88. Seeds are paired: the same seed number gives the same data, order and base initialisation across conditions; added parameters are zero-initialised.

## 3. Primary criteria [freeze]

The proposal is to reuse the L1 addendum-A criteria with the same harness (`l1_harness`, `l1_confirm_eval_a` statistics). Per seed, `FAR_PASS` iff:
- far min_q C_m LB ≥ 0.80;
- triple LB ≥ 0.80;
- disc H/P1 LB ≥ 0.90 and disc H/P2 LB ≥ 0.90.

Near is reported, with `NEAR_COLLAPSE` if LB < 0.50.

## 4. Development stage

- B, (a) and (b) (and (a+b) if included), each on the same 2 new seeds [freeze: seeds].
- An evaluation set new to this card.

**Interpretation table (fixed in advance):**

| B | (a) | (b) | Reading |
|---|---|---|---|
| fail | fail | fail | Neither modification reaches the criteria at this budget. The SF2 port is not supported; budget or design changes need a new card |
| fail | pass | fail | Query-conditioned selection (with its mass route) suffices here; the in-attention shift alone does not |
| fail | fail | pass | The in-attention shift suffices despite query-blind selection |
| fail | pass | pass | Both suffice; the selection rule below decides which one goes to confirmation |
| pass | any | any | The frozen SF2 passes at this budget. This contradicts H88 at 24k (budget effect); the modifications are not needed for the criteria, and the card stops for the owner |
| mixed across seeds | — | — | A condition with 1 / 2 seeds passing is "seed-dependent"; it goes to confirmation only if no condition has 2 / 2 |

"Pass" at the development level means 2 / 2 seeds.

**Selection rule when both pass (independent of the scores; fixed now):** (a). It is the condition that addresses SF2's design goal, query-conditioned selection. (b) is recorded as also passing. [freeze: owner may reverse the fixed priority before any run.]

## 5. Confirmation stage

- Only the selected condition, on 4 new seeds [freeze], with an unopened confirmation set.
- Rule as L1: 3 / 4 → 「SF2 移植 確認基準達成」. The label is about this protocol, not a success rate.

## 6. Implementation checks (before any training run; reported)

1. **Normal weights.** With the same seed, every tensor that exists in frozen SF2 is bit-identical at init in (a), (b) and (a+b) (`torch.equal`).
2. **Disabled modification.** With the added parameters at zero (their init), the forward output equals frozen SF2 exactly on 100 items, and the selected top-k indices are identical.
3. **Gradient.** One backward step at init: the added parameters get non-zero gradient. For the zero-initialised bilinear U, V in (a) this needs care: with both at zero, the gradients are zero. [freeze: initialise U to 0 and V small random, or similar, and state it.]
4. **Parameter accounting.** Per condition, the number of parameters, the optimizer groups, the learning rate and the weight decay are recorded. Any difference between conditions is stated.

## 7. SF2 diagnosis card (separate; frozen before any port run is opened)

- **Thresholds re-derived from SF2's task structure**, not copied from E0. SF2 has a local window of 16 plus top-16 far keys and a gate, so the tests must cover selection as well: whether the queried row is in the selected set, and the far mass on it.
- **Self-check** with:
  - synthetic shortcut policies;
  - context-level and query-level mixtures;
  - a near-ceiling policy that errs at random.
- **Complementarity with the primary criteria**, checked on synthetic policies: what passes E0-style tests but fails the primary, and the reverse. This covers the known E0 limit, query-level 25 % query-ignoring.

## 8. Budget (estimate from H88: ≈ 100 min per SF2 run at 24k including analysis; RSS ≈ 1.4 GB)

| Plan | Runs | Estimate |
|---|---|---|
| Development at 24k, 3 conditions × 2 seeds | 6 | ≈ 10 h |
| Development at 48k, 3 conditions × 2 seeds | 6 | ≈ 18–20 h (multi-day for one lane; **owner**) |
| Adding (a+b) | +2 | +3.3 h (24k) or +6.5 h (48k) |
| Confirmation, 4 seeds at the same budget | 4 | ≈ 7 h (24k) or ≈ 13 h (48k) |

The modified attention adds compute; its timing will be measured in the implementation checks before the cap is frozen.

## 9. Open decisions for the freeze (owner)

1. 24k or 48k.
2. Include (a+b) or not.
3. The mass route for (a).
4. Whether salience in (b) sees the shifted input.
5. The selection priority if both pass.
6. Seeds and caps.
