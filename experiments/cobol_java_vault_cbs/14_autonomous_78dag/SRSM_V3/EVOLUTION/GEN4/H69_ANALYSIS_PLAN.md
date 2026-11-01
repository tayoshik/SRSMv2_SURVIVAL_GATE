# H69 analysis plan: far failure decomposition (H69-01; FROZEN before any H69 computation)

**Status:** EXPLORATORY_POST_HOC_DIAGNOSTIC (owner 2026-11-01). The benchmark is clean, so this is not a contaminated analysis.

**Freeze.** This plan, including the classification rule in §6, is committed before the analysis code is written and before any H69 number is computed. Only the overall dev aux accuracy (already in the H60 × H64 verdict) was known at the freeze. Nothing split by band or distance has been computed or seen.

**Primary question.** Decompose the far failure into:
- **A:** evidence-row / evidence-slot localization failure;
- **B:** value / readout failure after localization.

That distinction is the only purpose. Nothing here is used for architecture superiority, for H52 validation, or to change any frozen verdict. `H60_H64_DIAGNOSTICS_INSUFFICIENT` stands.

## 1. Inputs

**Weights (existing only, no training):**
- `RESULTS_H6064/H6064_L30C_ON_BASE_s1.pt`
- `RESULTS_H6064/H6064_L30C_ON_IMP_s1.pt`

Each is verified against `PT_SHA256.json` before use. Each holds the final-checkpoint weights and the aux head.

**Data (all from the gated generator, hash asserted against the gate result; generator unchanged):**

| Split | Items | Seed | Use |
|---|---|---|---|
| DIAG | 20,000 fresh | `MTv3-H69diag-L30C` | **classification** and distance bins; never seen by anything |
| DEV | the existing 2,000 dev-eval items | `MTv3-dev-L30C` | reproduction check and consistency report |
| TRAIN-S | the first 20,000 training items | `MTv3-train-L30C` | fit vs generalisation report only |

The `test` split is **not** evaluated. N2 TEST, FAM5 and the 22-level assets are not touched.

**Why DIAG classifies.** The overall dev aux accuracy is already known, DIAG has never been evaluated, and it gives about 10× the far sample.

**Integrity checks (a failure stops the analysis as an integrity problem):**
- recomputed main-head logits match the stored dev logits (max absolute difference < 1e-3);
- recomputed dev aux accuracy equals the JSON value (0.5475 BASE, 0.8625 IMP) to within 1 / 2,000;
- `render` output through `example_v3(with_meta=True)` equals `make()` item for item.

## 2. Baselines (why 1/30 alone is not enough)

Chance = 1/30 is reported as the owner requires. It is **not** the classification comparator, because a head that ignores the query can exceed it with a band prior (evidence lies in slots 0–15 → 1/16) plus a verb prior (evidence verb is in s/c/k).

| Name | Definition |
|---|---|
| Q-free empirical **b** | **QSHUF:** on far items, replace the query ID with the query ID of another far item (fixed derangement, seed `H69-qshuf`). Score top-1 against the item's **original** evidence slot. Measures what the head gets without the correct query. |
| Band-only | 1/16 (reported) |
| Band + verb | mean of 1 / (number of far-band slots with a verb in s/c/k) over DIAG far items (reported) |
| Query-switch chance | 1/3 (see §3 item 5) |

## 3. Required analyses (both checkpoints, identical code)

1. **Aux slot accuracy by band** (owner §1): overall, near, far. Top-1, top-3, top-5, n, Wilson 95% CI, with 1/30 stated. All are computable from the existing aux head.
2. **BASE vs IMP** (owner §2): every quantity side by side, descriptive only.
3. **Conditional main head** (owner §3), far items:
   - macro AUC and accuracy of the main head on aux-top-1-correct and aux-top-1-wrong items, with bootstrap CI (2,000 resamples, seed 20263601);
   - reported as NA if a subset has fewer than 100 items or lacks a class.
   Post-hoc conditioning; not confirmatory.
4. **Aux confidence vs distance** (owner §4). Per bin: n, top-1, top-5, mean correct-slot probability, mean entropy, mean top-1 / top-2 margin. Spearman correlation of distance and correct-slot probability within far items.

   **Distance bins, frozen.** Distance of slot s is 182 − 6s.

   | Bin | Slots | Distance |
   |---|---|---|
   | F1 | 0–3 | 164–182 |
   | F2 | 4–7 | 140–158 |
   | F3 | 8–11 | 116–134 |
   | F4 | 12–15 | 92–110 |
   | N | 25–29 | 8–32 |

5. **QUERY-SWITCH** (added to resolve A vs B; data-only). Each item has 3 exchangeable centres, and the generator guarantees each is a valid query (unique target, letters disjoint). For each far DIAG item, query each of the 3 centre IDs in turn on the identical rows. **s** = the fraction of (item, query) pairs where aux top-1 equals that centre's slot. A query-insensitive head cannot exceed 1/3. Also reported:
   - main-head accuracy against the oracle label of each variant;
   - the share of items whose main prediction changes across the 3 queries.
6. **Fit vs generalisation** (added; descriptive). Main far AUC, near AUC and aux far top-1 on TRAIN-S vs DIAG. TRAIN-S is not fully seen: BASE drew 192k examples and IMP 768k from 131,072 items.

## 4. Handling of the training-exposure note

Exposure of TRAIN-S differs between BASE and IMP by design (the bundled protocol). No comparison of BASE vs IMP is read as an optimiser effect.

## 5. Quantities used for classification

All on DIAG far items, per checkpoint:

| Symbol | Quantity |
|---|---|
| a | aux top-1 accuracy against the true evidence slot |
| b | QSHUF hit rate (§2) |
| Δ | a − b |
| s | query-switch accuracy (§3 item 5) |
| m | main-head far macro AUC |

## 6. Classification rule (frozen before results)

**Per checkpoint:**

| Class | Rule |
|---|---|
| **LOC_ABSENT** | Δ < 0.03 and s < 0.40 |
| **LOC_PRESENT** | Δ ≥ 0.15 and s ≥ 0.60 and Wilson LB(a) > Wilson UB(b) and m < 0.60 |
| **LOC_AMBIGUOUS** | anything else |

**Thresholds, chosen before results.**
- 0.40 and 0.60 sit either side of 1/3, against a perfect query-conditioned head at 1.0.
- 0.03 is about the Wilson half-width for far n ≈ 1,000 and generously above it for n ≈ 10,000.
- 0.15 is a clearly useful localization gain.
- m < 0.60 is the existing MARGINAL bar.

**Branch (both checkpoints):**

| Branch | Rule | Label | Next (owner) |
|---|---|---|---|
| **H69-A** | both LOC_ABSENT | `FAR_LOCALIZATION_FAILURE_SIGNAL` | H68 card → generator / audit → small distance ladder |
| **H69-B** | both LOC_PRESENT | `LOCALIZATION_WITHOUT_SUCCESSFUL_VALUE_READOUT_SIGNAL` | `CAUSAL_PATH_ANALYSIS.md` before any H65 run |
| **H69-C** | anything else, including BASE and IMP disagreeing | intermediate / ambiguous | H68 prioritised; H65 not yet |

The branch is assigned from these rules alone. The conditional, distance, top-k and fit results do not change the branch. If m ≥ 0.60 on DIAG the checkpoint cannot be LOC_PRESENT, and the fact is reported rather than reinterpreted: no frozen verdict changes.

## 7. Limits of interpretation

- The aux head and the main head are separate linear heads on the same final state. Aux localization does not prove the main head can use that information.
- Any localization signal is consistent with a mechanism, not proof of one. No claim that an induction-head circuit or query-matching mechanism formed.
- Near-band results are secondary. Never promote a secondary observation over a frozen primary endpoint.
- Seed 1 only; single checkpoints.

## 8. Outputs

- `GEN4/h69_analysis.py`: refuses to overwrite.
- `GEN4/RESULTS_H69/H69_RESULTS.json`: all values, split fingerprints, hashes.
- `GEN4/H69_VERDICT.md`: the branch, frozen.

Compute: inference only, CPU, about 10–20 min.
