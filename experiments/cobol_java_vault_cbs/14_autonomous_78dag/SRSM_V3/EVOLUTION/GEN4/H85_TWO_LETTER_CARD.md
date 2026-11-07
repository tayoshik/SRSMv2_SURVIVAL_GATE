# H85 two-letter retrieval on a letter-sharing generator variant: card (FROZEN before any H85 code or run)

**Trigger.** H84 (W29): the 3 centre ids of MT-SUBJ-v3-DIST share no letters, so one query letter identifies the evidence row among the centres. Every learned model uses only the second query letter. H80 `261b103` closed the last characterization step. **Owner decision (2026-11-08): run H85 before H52.** This authorizes a generator / task-semantics variant; it does not authorize H52 entry.

**Objective.** On a generator variant where one query letter no longer identifies the evidence row among the centres, determine whether the H81 regime (24,000 updates, H60 ON) learns far retrieval that uses both query letters.

**Freeze.** Committed before any H85 code, gate or run. Not edited after results; dated addenda only.

## 1. Generator variant MT-SUBJ-v3-DIST-2L

New module `mt_subj_v3d2l.py`. It imports `mt_subj_v3d.py` and `mt_subj_v3.py` unchanged (hash-asserted) and reuses `render`, `oracle`, `query`, `row_ids`, the bands, the vocabulary and the geometry. **The only change is how the 3 centre ids are drawn:**

| | v3-DIST (H68–H84) | v3-DIST-2L (H85) |
|---|---|---|
| Centre ids | 3 ids, pairwise letter-disjoint | a **hub triple**: H = `ab`, P1 = `ad`, P2 = `cb`, with a, b, c, d distinct letters |
| Queried centre | the first drawn id | H, P1 or P2 with probability 1/3 each (`role`); the other two in random order |

Everything else is drawn as in v3-DIST, in the same order up to the centre draw: near / target band, centre slots, verb placement, distractors (ids not equal to a centre id), actors. Label by placement is unchanged, so verbs never depend on y.

**What changes for a one-letter reader.** Matching only letter 2 finds 2 centres when the query is H or P2, and 1 when it is P1. Matching only letter 1 is the mirror case. Matched against the centres, the best accuracy from one letter is 1/2 on items whose query is H, and 2/3 over all items. Both letters together give 1.

**No new query-free route by construction.** The hub is visible without the query, but the queried role is uniform and independent of y. So the hub's verb equals the label with probability 1/3, as does each other centre's verb.

**Data names.** Splits are new: `MTv3d2l-<split>-<cell>` for dev and test, and `MTv3d2l-train-<cell>-d<seed>` for training (131,072 items per run). DIAG is drawn by the unchanged `h74_analysis.analyse` from the name `MTv3d-diag-<cell>`. With the 2L generator, that name gives 2L items. This is disclosed and covered by the overlap audit.

## 2. Gate (before any training)

1. **Invariant tests** `test_mt_subj_v3d2l_invariants.py`. They check:
   - the v3-DIST invariants: length, vocabulary, unique oracle answer = y, centre slots in band, centre verbs {s, c, k}, distractor verb multiset, label-independent token statistics over y = 0, 1, 2;
   - the hub-triple structure;
   - role frequencies within 1/3 ± 0.01 (30,000 latents);
   - the one-letter ceilings: 2/3 ± 0.01 over all items, and 1/2 on H items;
   - P(hub verb = label) within 1/3 ± 0.01;
   - pre-centre draws equal to v3-DIST for the same RNG;
   - a mutation-detection case.
2. **Generator shortcut gate.** `mt_gate_v3d2l.py` runs the `mt_gate_v3.py` probes and `gate_core.py` unchanged, threshold 0.52, as `mt_gate_v3d.py` did, on D3 and D5. It also runs the v1 positive control and NULL_LABEL on D5. Result: `MT_SUBJ_V3D2L_GATE_RESULTS.json` and the audit freeze `MT_SUBJ_V3D2L_AUDIT_FREEZE.md`.
3. **Stop rule.** If an invariant test fails, a control fails, or D3 or D5 is blocked, H85 **stops and returns to the owner**. No re-draw, no threshold change.

## 3. Training design

| Item | Value |
|---|---|
| Runs | 10: D3, D5 × seeds 6, 7, 8, 9, 10 |
| Recipe | as H81: T_GLOBAL, BASE AdamW, batch 16, H60 ON (λ = 1.0), 24,000 updates, 131,072 training items per run |
| Trainer | `ld_h68.py` unchanged. `ld_h85.py` patches only `G` (generator), `GATE`, `STEPS`, `RES` and `make` (data names above), and asserts the 2L generator hash against the gate |
| Init and order | `torch.manual_seed(seed)` and order RNG name as H81 (same names; the items differ) |
| Comparator | H81 (v3-DIST): D3 4 / 5 LEARNABLE, D5 5 / 5. Not paired: the data differ |

**Run failure rule.** As H81. No budget extension.

## 4. Measurements

Per run, on the frozen definitions (`h74_analysis.analyse` with the 2L generator):
- far AUC and CI, frozen class (LEARNABLE / MARGINAL / NOT_LEARNABLE), near AUC;
- aux-head localization class, query-switch main accuracy, onset.

**New per-run measures** (`h85_analysis.py`), on the far DIAG items:
- **acc_H, acc_P1, acc_P2:** main accuracy by queried role.
- **Query-letter ablation** as H84. Variants: `KEEP_1`, `KEEP_2`, `NONE`. The replacement letters come from `random.Random("H85-qablate")` and are drawn from letters in none of the 3 centre ids. Accuracy is against the original label.

**Per-run TWO_LETTER:** LEARNABLE **and** acc_H ≥ 0.80. The one-letter ceiling on H items is 0.50.

Fresh items are audited for overlap with dev, test and DIAG.

## 5. Branch rules (mechanical; frozen before viewing)

Let k2(c) = number of TWO_LETTER runs of 5 in cell c, and k(c) = number of LEARNABLE runs. **D3 is the primary cell; k2(D3) is the primary endpoint.**

| Branch | Rule | Label |
|---|---|---|
| Q1 | k2(D3) ≥ 4 | `TWO_LETTER_REGIME_D3` |
| Q2 | 2 ≤ k2(D3) ≤ 3 | `TWO_LETTER_INCONCLUSIVE_D3` |
| Q3 | k2(D3) ≤ 1 | `TWO_LETTER_NOT_REACHED_D3` |

**Added flags:**

| Flag | Rule |
|---|---|
| `ONE_LETTER_PLATEAU` | a LEARNABLE run with acc_H < 0.80; reported run by run |
| `D5_2L_MAJORITY` / `D5_2L_NONE` | k2(D5) ≥ 4 / k2(D5) = 0 |
| `UNLOCALIZED_LEARNER` | a TWO_LETTER run not LOCALIZED (aux head) or with query switch < 0.80; run by run |
| `QUERY_FREE_ROUTE` | `NONE` accuracy ≥ 0.40 in any run (chance 1/3). **Integrity flag: stop and return to the owner** |
| `DATA_OVERLAP` | any training item equals a dev, test or DIAG item |

**Power.** As H81: at a true rate of 0.8, P(k ≥ 4 of 5) = 0.74.

**Claims not allowed:**
- Q1 shows two-letter retrieval in this generator variant at this budget. It does not show anything about v3-DIST runs, or that earlier models "really" retrieve ids.
- Q3 is "not reached at 24,000", not "impossible". The budget is not extended in H85.
- A comparison with H81 is descriptive only: different generator, unpaired data.
- Also not allowed: distance effect, H60 claims beyond H83, L30C, L04A, SF2 / SRx. **H52 stays closed.**

## 6. Next

Report to the owner. H52 entry, and whether H52 uses v3-DIST or v3-DIST-2L, are owner decisions. A `QUERY_FREE_ROUTE` flag, or a gate stop, also returns to the owner before anything else.

## 7. Compute

| Stage | Estimate |
|---|---|
| Invariant tests | minutes |
| Gate: D3, D5, v1, null; about 28 min each; 2 lanes | ≈ 1 h wall |
| Training: 10 runs, 2 lanes, ≈ 31 min each | ≈ 2.7 h wall |
| Analysis: H81 measures plus role accuracy and ablations | ≈ 30 min wall |

Total ≈ 4.3 h. The owner approved H85 itself.
