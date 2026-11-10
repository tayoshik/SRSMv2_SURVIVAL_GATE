# DRAFT: Stage 1 card: Oq-m vs sham₃-m on D3 (NOT frozen; NOT approved; no training until the owner approves)

**Basis.** The owner forwarded the integrated conclusion of the judgment round (`H97_H98_judgment_discussion.md`). Preparation checks are in `GEN4/H99_STAGE1_PREP.md` and `RESULTS_H99/`.

**Status of the evidence.** S0 was not frozen before H97 was opened, so it is a post-hoc reference only. This card is a **prospective** freeze. Its branch rules apply to Stage-1 results that nobody has seen yet.

## 1. Arms (each 2 seeds; owner approves the seeds, proposed 10 and 11; new seeds, so no H88 / H94 data are reused)

| Arm | Forced far positions (training and evaluation) | Gate handling |
|---|---|---|
| Oq-m | the **queried** centre row: verb, target letter 1 and target letter 2 (3 positions) | the forced positions get scale 1 (they bypass σ(gate)); other far keys get σ(gate) |
| sham₃-m | 3 positions (same offsets) of one **in-band non-centre** row: D3 slots 10–14, of which exactly 2 per item are non-centre. The row is chosen by a hash of (context tokens, query role) | the same bypass |

**Fixed:**
- frozen SF2;
- gate init −4;
- λ = 1.0 (aux target = queried centre slot, `ld_h68.py:66`);
- k = 16, with the forced positions replacing entries inside k;
- AdamW lr 3e-4, batch 16, clip 1.0, 24,000 updates;
- checkpoints with optimizer state at 6k, 12k, 18k and 24k.

**Prerequisites** (from `H99_STAGE1_PREP.md`):
- Effective mass at init on the forced positions:
  - Oq-m 0.14–0.17 (layers 0 and 1, seeds 6–9) = sham₃-m;
  - Oq-pos at gate −4: 0.004, which makes that combination invalid;
  - Oq-pos at gate 0: 0.05–0.06.
- R2 floor: max(1/6, empirical triple null ≤ 0.094) = 1/6.
- The sham verb equals the correct label at the independence rate (0.146 against 0.143).
- The override without forcing equals the stock model.
- New seeds need a smoke test: 500 updates with forcing off must equal a plain run.

**Upper bound:** 4 runs × 1.9 h = 7.6 h, plus 0.5–0.8 h implementation checks.

## 2. Estimands (the primary one is listed first)

1. **Reader readability (primary).** Both arms are evaluated with the true Oq positions forced and bypassed. The contrast is Oq-m − sham₃-m.
2. **Natural condition** (no forcing at evaluation): descriptive. It is **expected to be ≈ 0** by construction: without forcing, the queried row is not selected and is attenuated by the gate. A null here is not counted as negative evidence.
3. **Own-arm condition** (each arm with its own forcing): descriptive.

**Measures:**
- far C_m (primary mechanism response);
- far triple accuracy, F, Q and the three permutation classes;
- near triple accuracy and near role-balanced accuracy (non-inferiority recorded descriptively, draft margin −0.05);
- the gate trajectory;
- gradient norms by parameter group, for main and aux separately.

## 3. Per-seed positive (24k checkpoint only; borderline counts as negative)

A seed is positive if either of the following holds:
- **(A)** the paired far triple difference has LB > 0, **and** the Oq-m far triple LB > max(1/6, empirical null);
- **(B)** the paired far C_m difference has LB > 0, **and** its point estimate exceeds 0.10.

δ = 0.10 is recorded as a value chosen after viewing existing results and not calibrated on seed variance. Intervals use a context bootstrap with 2,000 resamples on 1,000 fresh far contexts (new item RNG `MTv3d2l-S1-D3`).

## 4. Branches (frozen with the card)

| Outcome | Next |
|---|---|
| O0: a run is incomplete (implementation or safety) | one conditional re-run (+1.9 h, pre-approved only for this case) |
| O1: both seeds positive and sham negative | apply for an A2 card (query-conditioned selector); prerequisite: check that the decision representation keeps letter 1 (position 181) |
| O1′: sham₃-m is also positive under its own forcing, or the Oq − sham contrast is not specific | not called specific; re-examine as a bypass / forcing (path-opening) effect |
| O2: exactly one seed positive | hold. Two additional seeds need a separate approval and are not pooled with these |
| O3: both seeds negative | write closing layer 3. Structural change goes to a new card, with B2 listed as a priority candidate only |

## 5. Claims

- A positive result does **not** mean "selection was the bottleneck": Oq-m changes selection, mass scale and gradient at the same time.
- A negative result is limited to:
  - λ = 1;
  - gate −4 with the bypass;
  - k = 16;
  - 24k;
  - these 2 seeds.

  With 0 / 2 positive, the 95 % upper bound on the per-seed success rate is 0.78.

## 6. Closing text: three layers (layer 3 only after Stage 1)

**Layer 1 (confirmed).**
> On MT-SUBJ-v3-DIST-2L D3 (centre rows at distance 98–122), seeds 6–9, 24k: changing the far-gate init from −4 to 0 did not meet the frozen improvement criterion. Far pair rates stayed at the floor by letter type in both arms. This closes the line that changes only the gate init in the current configuration.

**Layer 2 (registered diagnostics, H97).**
> This matched the registered prediction "content does not reach the decision". In the far condition of 8 models (gate init −4 and 0), no consistent following of the centre-row verbs was detected (unstable 1.00, |C_m| ≤ 0.03), and forcing the selection at inference did not restore it. Whether this is a structural defect, non-selection during training, or an out-of-distribution insertion is not separated. S0 was not frozen before opening.

**Layer 3 (after Stage 1):** to be written from the frozen branch table.

## 7. Errata carried with this card

- Earlier prompts to the reviewers gave the far distance as "60–89". These are **token positions**. The distance from the decision position is 98–122, from `dist(slot) = 182 − 6·slot` for slots 10–14.
- The H95 / H97 sham rows were drawn from slots 0–26. Only 7.6 % of them lay in the D3 band. That is why the H98 audit found sham distances of 26–182. The Stage-1 sham uses in-band rows only.
