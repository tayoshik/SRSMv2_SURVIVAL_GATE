# SRSM-X22 Complementary Semantic Ensemble

**Status:** logical specialist design and deterministic reference policies implemented. Most learned specialists remain proposed.

## 1. Objective

SRSM-X22 optimizes a portfolio of specialists that fail for different reasons. It does not seek 22 copies of the same strong model and does not use majority vote as its safety rule.

The target is:

```text
high individual quality
+ rescue when another specialist fails
+ unique safe coverage
- correlated errors
- execution and verification cost
```

A Transformer may be a backbone or portfolio member. The research question is whether specialist roles add safe incremental value over the strongest single baseline.

## 2. Distinction from DOE-SF22

| Name | Unit | Purpose | Current state |
|---|---|---|---|
| DOE-SF22 | 22 attention-normalization formulas | static mechanism screening | script exists as an untracked experimental artifact; no canonical result directory exists at D086 |
| SRSM-X22 | 22 semantic specialist roles | route failure modes to complementary evidence and reasoning | registry and reference router/arbiter implemented |

An attention candidate can implement part of X06-X10. It does not become a semantic specialist merely by having a different normalization formula.

## 3. Groups and tiers

| Group | Types | Role |
|---|---|---|
| A Context | X01-X04 | LOCAL, closure, bundling, long-range retrieval |
| B Attention | X05-X08 | baseline, positive, signed, dual-channel evidence |
| C Robustness | X09-X12 | position, near/far, length, distractors |
| D Semantic error | X13-X16 | condition, target, source/data, arithmetic |
| E Graph/system | X17-X20 | cross-file, missing relations, migration divergence, runtime evidence |
| F Safety/meta | X21-X22 | OPEN and portfolio arbitration |

Tier 1 handles cheap routing and refusal. Tier 2 handles semantic residuals. Tier 3 handles system-wide relations and arbitration.

The type registry records whether a role is implemented, historical, available only as a static candidate, or still proposed. `22 logical types` does not imply `22 independent checkpoints`; shared backbones with specialist heads are allowed where mechanism independence is not required.

## 4. Sparse routing

The reference router consumes static features already available or planned in SRSM-v3:

- context mode and Bundling Completeness;
- dependency-set completeness and cross-file requirements;
- error family;
- sequence length, position, long-range, and distractor risks;
- migration divergence and runtime-evidence flags;
- risk level through the existing controller.

It selects 2-4 workers plus X22. Attention variants enter only when an explicitly identified attention experiment requests them. This prevents a proposed X08 implementation from entering production routing before its DOE.

## 5. X22 reference arbitration

The deterministic X22 policy is intentionally stricter than voting:

1. Any `NEEDS_CLOSURE` result requests closure.
2. Different accepted candidate IDs are a contradiction.
3. ACCEPT versus REJECT is a contradiction.
4. X21 `OPEN` versus another specialist's ACCEPT is a contradiction.
5. Deterministic verification failure rejects the candidate.
6. High-risk and migration-boundary candidates require independent cross verification.
7. An accepted candidate without deterministic verification requires further checking.
8. No evidence-backed acceptance remains `OPEN`.

Every decisive specialist output must contain evidence. Confidence cannot override missing evidence or a deterministic failure.

This reference policy is implemented now. A learned meta-SRSM for X22 remains a separate, unverified hypothesis and must first beat this deterministic policy on frozen data.

## 6. Complementarity metrics

For specialist `i` and `j`:

```text
C_ij = P(i correct | j wrong)
```

The evaluator also records:

- individual quality;
- pairwise error phi correlation;
- unique coverage count;
- leave-one-out incremental oracle coverage;
- total oracle portfolio coverage.

Oracle portfolio coverage is a retrospective diagnostic upper bound. It is not deployable performance because it uses correctness labels to select the winning specialist after the fact.

## 7. Kill rule

A specialist is excluded only when all three pre-frozen conditions hold:

```text
individual quality below minimum
AND maximum rescue of another specialist's failures below minimum
AND unique coverage at or below limit
```

This preserves a lower-average specialist that rescues cases missed by the rest. Thresholds are function arguments and must be recorded before evaluation results are inspected.

## 8. DOE sequence

1. **Role admission:** verify each type has a distinct failure mode, evidence view, and falsifier.
2. **Individual performance:** measure safety and task metrics on frozen program-level splits.
3. **Pairwise complementarity:** compute `C_ij`, error correlation, and raw rescue counts.
4. **Incremental portfolio value:** add one specialist at a time to a frozen baseline portfolio.
5. **Sparse-router evaluation:** compare selected 3-5-role execution with all-admitted-role execution.
6. **Independent test:** apply the frozen portfolio and arbiter once.

Primary safety responses are FALSE_ACCEPT_RATE, SafeCoverage, OPEN recall, unresolved contradiction rate, and cross-system contradiction detection. Average accuracy alone cannot admit a type.

## 9. Current evidence boundary

The registry is motivated by measured failure families, including context incompleteness, position effects, WRONG_CONDITION, same-parent WRONG_TARGET, false acceptance, and cross-file inconsistency. That evidence justifies distinct roles. It does not verify that each proposed specialist can learn its role or add portfolio value.

No X22 predictive DOE was run in D086. The implementation verifies registry integrity, sparse routing, non-majority arbitration, complementarity calculations, and kill-rule mechanics only.
