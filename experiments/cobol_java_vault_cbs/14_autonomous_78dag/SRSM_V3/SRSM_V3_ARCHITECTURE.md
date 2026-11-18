# SRSM-v3 — Context-Adaptive Graph Semantic Model

**Status:** architecture adopted; deterministic context-controller prototype implemented. Neural and large-scale claims remain unverified.

**Change 2026-11-18** (owner final decision, item 1):
- The unsupported project-size figure, and the statements based on it, are removed: §2 and §11.
- Product-value evaluation (0-A / 0-B) and any product claims on quality, cost or latency are frozen.
- Fixtures are used only for specification regression and technical feasibility.

## 1. Purpose

SRSM-v3 is a semantic reasoning system for large modernization programs. It identifies the evidence needed for a decision, obtains missing dependency context, sends only unresolved residuals to a learned model, and preserves unsupported decisions as `OPEN`.

This redefines SRSM from a standalone sequence model into a system architecture. The neural backbone may be SRSM, Transformer, or another model selected by controlled evaluation.

## 2. Evidence behind the change

The routing policy follows the measured DOE-7C pattern:

| Evidence | Bundling state | Observed result | Design consequence |
|---|---|---|---|
| D079 Block 1 | partial decision-relevant bundling | partial partition gain | partial BC cannot justify a bundled-only route |
| D080 Block 2 | complete decision-relevant bundling | full partition gain | P3 can replace explicit closure when it contains the full required neighborhood |
| D082 Block 3 | no decision-critical external evidence needed | all modes at 29/29 | source-sufficient work should take the cheapest LOCAL route |
| D084 DOE-7C-NC | BC=0 below ceiling | P3 gain=0; closure adds 4/7 | unrelated partition context cannot replace a missing decision-critical callee |

These results support the controller within the tested programs and semantic slices. They do not establish a universal BC threshold.

## 3. System boundary

```text
COBOL / copybooks / docs / tests / runtime evidence
                         |
                         v
             Source-centered evidence graph
                         |
          +--------------+---------------+
          |                              |
          v                              v
 Deterministic semantics          Dependency analyzer
          |                  required nodes / BC / risk
          +--------------+---------------+
                         v
              Adaptive Context Controller
          +--------------+---------------+
          |              |               |
        LOCAL       P3_BUNDLED        CLOSURE
          +--------------+---------------+
                         |
                         v
                  Residual reasoner
                         |
             candidate + evidence + confidence
                         |
          Canonical Contract / Cross Verification
                         |
           VERIFIED / CONTRADICTED / OPEN
```

## 4. Routing contract

`ContextMode(q)` has four values:

- `LOCAL`: source-local evidence contains every decision-critical dependency.
- `P3_BUNDLED`: P3 contains every decision-critical dependency.
- `CLOSURE`: one or more required nodes cross the selected work-unit boundary and are available for explicit retrieval.
- `OPEN`: the dependency set is incomplete or a required node cannot be retrieved.

Exact semantics already closed by deterministic machinery bypass the residual path.

### Bundling Completeness

For query `q` and candidate work unit `W`:

```text
BC(q, W) = |required decision-critical nodes(q) intersect W|
           / |required decision-critical nodes(q)|
```

The denominator is frozen from cited semantic evidence before evaluating generated output. Generic graph adjacency is insufficient. A shared copybook, co-located source, or CALL edge enters the denominator only when it is decision-critical for the query.

Current conservative policy:

```text
deterministic semantics closed              -> deterministic bypass
dependency evidence incomplete              -> OPEN
all required nodes local                    -> LOCAL
all required nodes in P3                    -> P3_BUNDLED
missing nodes available                     -> CLOSURE
missing node unavailable                    -> OPEN
```

The controller chooses the cheaper known base for closure when both measured context-byte costs are supplied. It does not infer that P3 is cheaper.

## 5. Reasoning split

| Class | Owner | Required disposition |
|---|---|---|
| Deterministic | parser, compiler, static analysis, exact rule | exact result with provenance |
| Learned residual | residual model over selected evidence | candidate, evidence, confidence |
| Under-specified | controller or verifier | `OPEN` |

The learned model never becomes the truth source. Its output remains a candidate until a contract, verifier, executable oracle, or human authority settles it.

## 6. Source-centered graph

The target graph has multiple evidence views:

- source and paragraph structure;
- CALL and parameter binding;
- COPYBOOK and data lineage;
- tests and executable oracles;
- runtime observations and incidents;
- design documents and business rules;
- CMIR and target-language artifacts.

IR22 supplies the layer and boundary coordinates. SRSM-v3 adds query-time retrieval and routing over those coordinates. Existing IR22 artifacts are retained unchanged.

## 7. Local and graph channels

The residual reasoner should expose separate local and graph channels so large local text cannot displace a short remote dependency solely through sequence position. Channel budgets must be selected from evidence; the proposed 70/30 example is not a default.

The current prototype does not implement these neural channels. D058-D066 showed that the existing renewal gate is saturated or position-driven and has no measured semantic relevance advantage. Reusing that gate as the SRSM-v3 router would conflict with the evidence.

## 8. Attention policy

Softmax and SoftmaxFree remain pluggable candidates. A two-channel design is registered as a hypothesis:

```text
positive relevance:       evidence supporting the candidate
signed contradiction:     evidence opposing the candidate
combined state:            learned or controlled gate over both channels
```

This is `PROPOSED`, not an implemented feature. It must first pass the existing 22-candidate static screen and then a pre-registered predictive DOE against the same task, data, budget, and safety metrics.

## 9. Risk-adaptive safety

| Risk | Safety layer |
|---|---|
| Low | Canonical Contract |
| Medium | Canonical Contract + lightweight verifier |
| High or migration boundary | Canonical Contract + lightweight verifier + independent cross verification |

D078 showed substitution between Canonical Contract and Cross Verification for one defect class. The table is a routing policy to test, not a claim that the layers are interchangeable for every defect.

## 10. Continuous determinization

When a residual pattern is repeatedly verified:

1. preserve the originating cases and evidence;
2. express the rule deterministically;
3. add regression and mutation checks;
4. remove that case family from neural responsibility;
5. retain `OPEN` for cases outside the rule's proven scope.

This converts learned discoveries into auditable infrastructure and steadily narrows the residual task.

## 11. (Removed 2026-11-18)

This section was removed under the owner's final decision of 2026-11-18, item 1. That decision found no asset inventory, code metrics, project record or owner confirmation behind the project size the section was named after. The previous text remains in git history.

## 12. Implemented artifact

`context_controller.py` is a deterministic reference implementation of Sections 4 and 9. `validation_scenarios.jsonl` freezes D079, D080, D082, and D084-derived routes. The implementation deliberately accepts a cited decision-critical dependency set rather than trying to learn that set from generated Java results.
