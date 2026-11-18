# SRSM-v3 structural analysis (step 6)

**Basis.** The owner's final decision of 2026-11-18, step 6. The decision places the main ground for closing SRSM-v3 on structure, not on fixture difference counts. It states the structure to be recorded:

> P3 は事前計算済みの閉包／キャッシュであり、その取得上の利益はキャッシュ付き 2 状態方式へ移植できる。また、固定 LOCAL を基底とする missing-only CLOSURE に対して、4 状態分割でなければ実現できない利益を構造的に確認できない。

This record checks that statement against the implemented controller. It does not assume it.

**What P3 is here.** Under LP-v1 option (A), P3 is a precomputed partition unit, not a dependency closure (`LOCAL_P3_SPEC.md` §1). In routing it acts as a co-location cache: a node inside the target's P3 unit is already at hand. The analysis models it that way.

**Tool.** `structural_analysis.py` → `STRUCTURAL_ANALYSIS_V1.json`, deterministic.
- It imports `context_controller.py` **unchanged** (sha256 `ec30b4ab…`, recorded in the JSON).
- No model, no training, no product data.

## 1. What is compared

| Router | Rule |
|---|---|
| **4S** | `context_controller.route`, as implemented: LOCAL / P3_BUNDLED / CLOSURE (LOCAL or P3 base) / OPEN |
| **2S** | Fixed LOCAL plus the missing decision-critical nodes (missing-only CLOSURE). Routable only if every missing node is `available_for_closure`; otherwise OPEN |
| **2S+cache** | As 2S, but a node in the target's P3 unit also counts as available. This is the decision's キャッシュ付き 2 状態方式 |

**Enumeration.** Every case over a 4-node universe {T, A, B, C}, where T is the target. It covers every P3 set, every decision-critical set and every availability assignment, with dependency evidence complete. (An incomplete set gives OPEN in every router.)

**Two regimes:**
- **LP-v1:** LOCAL = {T}, and the P3 unit contains T. This always holds under LP-v1: the unit is the one containing the target.
- **General:** LOCAL and P3 are arbitrary non-empty sets. This is the DOE-7C SIZE-unit form, kept for reference only.

## 2. Results

| Property | LP-v1 (648 cases) | General (18,225) |
|---|---|---|
| 4S routes, 2S opens | 183 | 3,070 |
| 4S routes, 2S+cache opens | **0** | **0** |
| 2S+cache routes, 4S opens | 0 | 1,202 |
| Routed, but a decision-critical node missing from the context | 0 (4S) | 0 (4S) |
| 4S context minus 2S+cache context contains anything other than non-critical P3 peers | **0** | 0 |
| 2S+cache context not a subset of the 4S context | 0 | 1,408 |
| 4S context strictly larger (by P3 peers only) | 108 | 1,164 |
| 4S modes | LOCAL 24, P3_BUNDLED 168, CLOSURE 183 (72 on a P3 base), OPEN 273 | LOCAL 3,825, P3_BUNDLED 2,560, CLOSURE 5,820, OPEN 6,020 |

**Reading, LP-v1 regime:**
1. **Every routing advantage of 4S over plain 2S comes from the cache.** The 183 cases are exactly those where a decision-critical node is marked unavailable for closure but lies in the P3 unit. Example: P3 = {T, A}, deps = {A}, A unavailable gives P3_BUNDLED in 4S and OPEN in 2S. Once P3 membership counts as availability (2S+cache), routability is identical in all 648 cases.
2. **Decision-critical coverage is identical.** When routed, both contexts contain every decision-critical node.
3. **The only context difference is extra P3 peers.** The 4S context equals the 2S+cache context, plus, in 108 cases, P3 peers that are not decision-critical. No 4S context lacks a node of the 2S+cache context.
4. **The P3 base in CLOSURE is never chosen on cost.** Under LP-v1, LOCAL is a subset of P3, so P3 ∪ deps is never smaller than LOCAL ∪ deps. The 72 P3-base CLOSURE cases are all availability cases, covered by item 1.

**Reading, general regime (reference only):**
- 4S still never routes a case that 2S+cache opens.
- The differences run the other way: 2S+cache is more permissive in 1,202 cases. Its context is not nested in 4S's in 1,408 cases, because a SIZE-unit LOCAL need not lie inside P3.
- So even in the DOE-7C form, nothing is found that only the 4-state split achieves.

## 3. The 4 fixtures

| Fixture (risk) | 4S | 2S+cache | Context difference |
|---|---|---|---|
| D082 (LOW) | LOCAL | LOCAL | none |
| D079 (HIGH) | CLOSURE, LOCAL base | CLOSURE | none |
| D080 (MEDIUM) | P3_BUNDLED | CLOSURE | none: the P3 unit equals LOCAL ∪ deps, so only the label differs |
| D084 (MIGRATION_BOUNDARY) | CLOSURE, LOCAL base | CLOSURE | none |

Every decision-critical node in the fixtures is `available_for_closure`, so plain 2S already matches 4S on routability here.

## 4. Conclusion recorded

**Under LP-v1, the 4-state controller reduces to a 2-state router (missing-only CLOSURE over the fixed LOCAL, or OPEN) plus two simple components:**
- **(a)** P3 membership counted as availability, which is the cache;
- **(b)** optionally, the inclusion of non-critical P3 peers in the context.

No routing or decision-critical coverage benefit was found that requires the 4-state split. The decision's structural statement holds for the implemented controller, at the level checked in §5.

**Consequence for step 7.** A fixture difference between the implementation and LP-v1 / 2S+cache is first checked against the decision's four questions, in order:
1. Is it a deviation from the frozen spec?
2. Can it be attributed to a simple component (the cache, the inclusion test, the OPEN rules)?
3. Can it only be reproduced by the 4-state split?
4. Does it give an observable benefit on a real product target?

By §2, any difference should resolve at (1) or (2).

## 5. Scope and limits (not verified here)

- **Granularity.** The analysis is at the program-node level, the level the controller routes on. Copybooks are added by the same LP-v1 rule in both routers. LP-v1 defines no copybook rule for a P3-base context, because P3 results are reference values only.
- **Effect of extra P3 peers on a model.** Whether they help or hurt a model's answer is not tested. Model M is unconfirmed and product evaluation is frozen. Any such effect would be attributed to component (b), not to the 4-state split.
- **Retrieval cost and latency of the cache.** Not measured. That benefit belongs to the cache, which a 2-state router can also carry.
- **Universe size.** The enumeration uses 4 nodes. The LP-v1 equivalence in §2 also follows directly from LOCAL ⊆ P3:
  - deps \ LOCAL ⊆ avail ∪ P3 holds exactly when deps \ P3 ⊆ avail;
  - each of 4S's routable conditions implies that, and the converse holds through 4S's P3-base CLOSURE branch.
  - The enumeration confirms the argument. It does not replace it.
- **No product claim follows from this record.** It only records that a controller-specific claim has no structural ground.

## 6. Addendum (2026-11-18, after the external consultation): P3 element mapping and provenance

**Why.** The consultation asked that portability be shown element by element, and that P3's provenance be checked. Both are forward-only record checks. No result, threshold or verdict above is changed.

| P3 element | In 4S | In 2S+cache | Portable? |
|---|---|---|---|
| Generation | Deterministic, from the fact graph (N09, N15) by the unchanged `n29_doe8p_r1_call_correction.py`; inputs sha-checked (`LOCAL_P3_SPEC.md` §1) | The same tool builds the cache | Yes: same input, same set |
| Freshness / invalidation | **Not defined** in DOE-8P, DOE-7C or the controller. P3 is a static snapshot | Same snapshot; regenerate when an input sha changes | Yes, and equally unspecified in both. Recorded as a gap, not as a 4S property |
| Selection signal | `p3_bc == 1`, closure feasibility, optional byte cost | `deps \ LOCAL ⊆ avail ∪ P3`: the same three inputs (decision-critical set, P3 membership, availability) | Yes: equivalent routability (§2) |
| Failure behaviour | Incomplete evidence or unavailable node → OPEN | Same | Yes |
| Cost | Precomputation identical (same tool). Context is larger by P3 peers in 108 / 648 cases | Never larger than 4S | Yes; 4S is never cheaper. Maintenance cost not measured |

Every element maps. By §3.1's condition, the retrieval benefit of P3 is not specific to the 4-state controller.

**Provenance of the P3 units (`DECISION_LOG.md`, all dated 2026-09-30, in log order):**
1. D074: DOE-8P selects P3 as P*.
2. D075: the claim of "0 CALL edges" is found wrong (a field-query error).
3. D076: the DOE-7C-P1 pilot, using a different 4-program set.
4. D077: DOE-8P-R1. The CALL weights (w_CALL 5, w_COPYBOOK 1) were fixed before running, and the cause is the factual error of D075. Cluster membership changes; D074's script is kept unmodified.
5. D078–D084: DOE-7C-F and DOE-7C-NC pre-registered and run on the corrected units.

So the R1 units were fixed **before** the D079–D084 results. They were fixed after the D076 pilot, but they do not use its set, and the correction is attributed to a factual error, not to the pilot outcome.

The four fixture P3 sets equal the regenerated units (`LOCAL_P3_SPEC_V1.json`), so no per-fixture hand-tuning is present.

**Not verified:** the exact time order within 2026-09-30 beyond the log order.
## 7. Addendum (2026-11-18, second consultation): pre-closure record checks

**Basis.** The integrated conclusion of the second external consultation lists checks to make before step 8. These are record and code checks only: no model and no new arm. Nothing above is changed.

| Check | Finding | Effect on §2 |
|---|---|---|
| **`available_for_closure` circularity** | It is a static field in `validation_scenarios.jsonl`, authored in commit `6f7636d` (2026-10-01) with evidence references to D079 / D080 / D084 / N15. It is set True for every fixture node. The controller reads it and never writes it, and it does not depend on any controller state | None: not circular |
| **LOCAL ⊆ P3** | **A fact, not an assumption.** The 14 P3 units partition the 25 source programs: 25 memberships, 25 distinct, each program in exactly one unit. The LP-v1 target therefore always lies in its own unit. P3 holds no copybooks, so copybook sharing across units does not arise at the routing level | None |
| **Size generalisation (4 nodes)** | The equivalences in §2 are set identities that hold for any finite sets once LOCAL ⊆ P3 (§5 argument). The controller has no numeric threshold besides `bc == 1.0` and an optional byte-cost comparison. The cost branch can only switch the CLOSURE base to P3; the extra nodes are still a subset of P3 \ deps, and routability does not change. The enumeration did not supply cost fields; under LP-v1, cost is monotone and the branch never fires | Holds beyond 4 nodes at this abstraction |
| **Independence of "not decision-critical" (108 cases)** | **Not independent.** "Decision-critical" is the scenario input; "not needed" means "not in that input". No separate judgement exists | Recorded as a limit: the peers are unneeded *relative to the scenario's dependency set* only |
| **Information dropped by the abstraction** | Not modelled: multiple paths to a shared dependency, COPY cycles, same-name nodes across units, alias or order-dependent resolution, budget overflow and truncation, cache version and freshness, copybook-level sharing. In this corpus, nested COPY, REPLACING, dynamic CALL and unresolved COPY are all 0 (`FIXTURE_LOCAL_INVENTORY.md`). The rest are out of scope | §2 is limited to this abstraction and this corpus |
| **Cost accounting boundary** | P3 was treated as precomputed: its generation cost is outside the comparison and identical for both routers. Maintenance cost: not measured | Recorded |
| **18,225 general-regime cases** | Reference only, read under the DOE-7C definitions. They do not widen the LP-v1 conclusion | — |
| **Does the state label change downstream behaviour?** | **Yes, at an interface; no implemented behaviour.** `x22_portfolio.route_specialists` (SRSM-X22, D086) maps `context_mode` to a context specialist: LOCAL → X01, CLOSURE → X02, P3_BUNDLED → X03, OPEN → X21. So D080 would select X03 rather than X02. X01–X03 are registered as "deterministic policy wrapper". No wrapper body exists in code: they are IDs in the registry and the router, and no context they produce differs from §2's contexts | See below |

**Classification of the last finding** (integrated conclusion, step-7 branch table):
- The label is consumed by a component outside the controller, and that use is not in LP-v1 or CT-v1.
- Today it changes only which specialist ID is listed. No context, contract, retry or escalation differs.
- It is therefore recorded as **an unspecified, state-dependent interface**, not as a benefit.
- Under the table, it may not be used to rescue the controller. Whether X22 context specialists are evaluated as a separate hypothesis is the owner's decision.
- §2's statement about routing and decision-critical coverage stands. Any statement about downstream equivalence is limited to "no implemented difference".