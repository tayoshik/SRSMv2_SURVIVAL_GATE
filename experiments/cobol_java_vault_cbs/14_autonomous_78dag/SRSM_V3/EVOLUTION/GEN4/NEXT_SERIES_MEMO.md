# Requirement memo: M1 and A2 (on hold; not cards)

**Basis.** `SF2_next_series_direction_discussion.md`, integrated conclusion items 10 and 11. These memos record requirements only. They are not drafted as cards and not frozen until the L1 result exists.

## M1 (L2 pilot: reader-side matching among supplied candidates)

- **Intervention.** Supply all 3 centre rows (9 positions) through the gate bypass, so that the reader must match among them. Under this supply, copying a supplied row scores 0.
- **Positioning.** A composite intervention at level L2. It is not a task positive control and not a required step before A2.

**Start conditions:**
- the cause of the near collapse is characterised (STAGE0_AUDIT: query-insensitive output in about half of near contexts; cause not established);
- the row-level mapping is identifiable;
- all Stage-1 operating rules are carried over.

**Controls:**
- sham₉: 3 non-centre rows, 9 positions, total mass matched; required;
- forward evaluation of the Stage-1 Oq-m checkpoints under 3-row supply;
- sham₃-m: reference only.

**Primary.**
- Counterfactual-harness min_q C_m, with LB > 0 and point > δ_new.
- A separate pre-registered level for any "two-letter matching" wording.

**Required checks.**
- E2 interaction: the same 2 rows are supplied while the query switches. Pairs that share a letter and pairs that do not are reported separately.

**Bootstrap.** Paired by context ID, stratified by query type, with min_q computed inside each resample.

**Near non-inferiority.** Measured against sham₉, with margin m set by the owner.

**Seeds.** 10 and 11 as a pilot; any confirmation uses new seeds.

**Closing text if negative.** "This bypass route did not teach reader-side matching." No sentence denying A2.

## A2 (separate series)

**Sub-stages.**
- A2-sup: supervised selector, an implementation test.
- A2-e2e: selector learned from the main loss only.
- Each is its own card and its own budget.

**For A2-e2e, state** whether it uses a fresh init or fine-tunes from A2-sup, and the supervision decay schedule.

**Selector input.**
- If PC-SHIFT1 succeeds, port its one-token shift to the selector query.
- Do not depend on letter 1 being readable at 182 (A2 audit item 1: 3 / 8).

**Exploration.**
- One mechanism per card (soft, then straight-through, then hard top-k).
- State the forward / backward estimator, the temperature or noise schedule, and the train / inference mismatch.

**Selection unit.** State whether one position, one row, or one row expanded to its 3 positions.

**Mass route.** One of:
- fixed mass for selected keys;
- B2 (separate normalisation).

Never gate init alone (H94).

**Controls to consider.**
- oracle selector;
- query shuffle, paired by seed;
- no retrieval channel;
- sham channel with matched parameters;
- question-independent selection plus the same mass route.

**Judgement.**
- Natural condition, min_q C_m primary.
- E1 / E2 and one-letter-competition checks registered before opening.
- Near non-inferiority against a concurrent control, with a pre-set margin.
- The 2-seed branch table complete: 1 / 2, metric disagreement, near failure.
