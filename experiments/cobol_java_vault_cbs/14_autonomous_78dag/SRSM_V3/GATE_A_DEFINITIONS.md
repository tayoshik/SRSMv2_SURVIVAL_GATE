# Gate A, item 1: definitions read from code and records (2026-11-19)

**Basis.** The integrated conclusion of the third external consultation (owner paste, 2026-11-19) sets Gate A item 1: read the definitions, with line references, before the analysis-plan card is frozen.

**Method.** Definitions only. No output file (enumeration JSON, fixture results) was re-opened for this record.
- The enumeration results are already known (`SRSM_V3_STRUCTURAL_ANALYSIS.md` §2, §6, §7), so this is **not blind**. That is stated, not removed.
- Line numbers refer to `context_controller.py` at sha256 `ec30b4ab…`. It is unchanged since commit `6f7636d` (2026-10-01 00:24 +0900), its only commit.

## 1. Original hypothesis (scope of the claim)

Source: `DECISION_LOG.md` D085 (2026-10-01), `SRSM_V3_ARCHITECTURE.md` §1–§4.

| Question | Record | Consequence |
|---|---|---|
| Was cost part of the controller's claim? | **Yes, for context cost.** D085 item 2 lists "cheaper measured closure-base selection". Architecture §2: "source-sufficient work should take the cheapest LOCAL route". Latency and money are not claimed; D085 lists "65M-LOC cost or accuracy" as unverified | The cost axis is **inside** the original scope for context size. It is not a new axis added afterwards |
| Single call or multi-call? | **Single query.** `route(query)` returns "one auditable routing decision for a semantic query" (L76). There is no state, cache or history between calls | Cross-call behaviour does not exist in the controller. The single-call restriction is the native scope, not a narrowing |
| Where must the required set N come from? | D085: "Required-node denominators must be established before generated-result inspection". Next gate V3-03: derive them "from the existing IR22/N15 graph with provenance and without output leakage". Docstring L4–7: the controller "consumes dependencies that have already been established by a parser, static analysis, an executable oracle, or another cited source" | See §2 |

## 2. Check 1: position of the required set N

| Item | Reading | Lines |
|---|---|---|
| Does the controller read N? | **Yes.** `decision_critical_dependencies` is parsed at run time | L87–90 |
| Use of N | Mode selection, through `local_bc` and `p3_bc` (L138, L143). OPEN, through `missing_from_local` / `missing_from_p3` against `closure_available` (L148, L165). Context, as `base ∪ N` (L163) | L120–168 |
| `bc` use class | (i) the OPEN decision (indirectly, through the missing sets) and (ii) context selection. Not post-hoc only | — |
| By design | **N2**: an input that a dependency analyzer must supply (V3-03, not built) | D085 |
| In the 4 fixtures | **N3**: N was written from the D079 / D080 / D084 results (`evidence` fields), so it is result-derived ground truth fed to the controller | `validation_scenarios.jsonl` |

**Consequences:**
- Fixture-level statements hold under the **oracle condition** only.
- **Layer 2 holds by construction.** Every non-OPEN context is `LOCAL ⊇ N`, `P3 ⊇ N` or `base ∪ N` (L139–163), so "N ⊆ context" is true by definition in both routers. It says nothing about finding N.
- The only non-trivial comparisons are **layer 1** (OPEN or not) and the **context-size axis**.

## 3. OPEN, context and the cost branch

**OPEN inputs (4S):**
- `dependency_evidence_complete` (L106–118);
- N, LOCAL, P3 and `available_for_closure` (L127, L148, L165).

There is **no specialist or X22 input**, so the four-step specialist-dependence check stops at step 1.

**Context (4S):**

| Condition | Context |
|---|---|
| N ⊆ LOCAL | LOCAL |
| else N ⊆ P3 | P3 |
| else closure feasible | base ∪ N, where base is P3 if only P3 is feasible, or if both are feasible and `p3_closure_context_bytes < local_closure_context_bytes`; otherwise LOCAL |
| else | OPEN |

Lines L138–168.

**Cost branch b (L150–160):**
- Inputs: the two byte counts supplied in the query, and the two feasibility flags.
- It changes only the CLOSURE base, so it changes the context set and never OPEN.
- The registered 2-state router has no base choice. Its context is always `LOCAL ∪ N`, so **b₂ is not definable from 2-state inputs.**
- Under the integrated rule, the cost-branch arm is **excluded from any context-equality claim**. It is not rescued with added information.
- Layer 1 does not depend on b.

**Projection π:** LOCAL, P3_BUNDLED and CLOSURE map to NONOPEN; OPEN maps to OPEN. The deterministic bypass (L95–104) returns `context_mode = None` before any routing, identically for both routers, and is outside the comparison.

**Cache types (ψ₄, ψ₂):**
- Neither router holds a cache. P3 membership is a per-query input (`p3_context_nodes`, L86).
- So ψ₄ = ψ₂ = identity on that input.

## 4. Types, `available_for_closure`, `bc`

**Node type.** Program file names (`*.cob`) for LOCAL, P3 and N. Copybooks are not controller nodes; they appear only in LP-v1 context construction.

**LOCAL ⊆ P3.** The 14 P3 units partition the 25 programs (`LOCAL_P3_SPEC_V1.json`: 25 memberships, 25 distinct). The LP-v1 LOCAL is the single target, so LOCAL ⊆ P3 holds for all 25 by construction.
- Check 2's non-inclusion rule cannot trigger.
- Shared and same-name copybooks do not arise at controller level.

**`available_for_closure`:**
- A per-node boolean (L41).
- In the 648-case enumeration, every assignment over every N was enumerated (`structural_analysis.py`: `for avail in subsets(sorted(deps))`).
- The set-identity argument in the analysis §5 treats it as a free variable.

**`bc`:**
- `len(captured) / required_count`, set sizes, integers.
- `required_count == 0` returns 1.0 without dividing (L124–125), so no exception and no NaN.
- `required_count` ≤ 25, so `bc == 1.0` ⇔ `captured == required` exactly.

## 5. Evidence versions and back-flow

| Evidence | Version | X22 involved? | Back-flow |
|---|---|---|---|
| 648 + 18,225 enumerations | Controller `ec30b4ab…`; tool commit `d112192` | No. `structural_analysis.py` imports only `context_controller` | None possible |
| **"18,225 cases"** | **Synthetic.** A DOE-7C-*form* enumeration (arbitrary LOCAL) produced by `structural_analysis.py`. **It is not the historical DOE-7C experiment**, which never ran the controller | — | — |
| Historical DOE-7C (D073–D084) | 2026-09-30 | No. It predates both the controller (D085) and X22 (D086), on 2026-10-01 | None |
| Human-mediated path into N / `available_for_closure` | The scenario file was committed `6f7636d` at 00:24 on 2026-10-01; **X22 was first committed `d64d12d` at 00:42**. N15 was committed `ada200e` on 2026-09-26 | X22 did not exist when these inputs were written | None |
| X22 → controller at run time | `x22_portfolio.route_specialists` reads `context_mode` as a feature and writes nothing back. The controller is stateless | — | None in code |

## 6. Consequences for the analysis-plan card (to be frozen by the owner)

- **Layer 1:** π(State₄(x)) = State₂(x) for every input under LOCAL ⊆ P3. This is a set identity (analysis §5) with an enumeration check. **Reached level: L1-type for the OPEN decision.**
- **Layer 2:**
  - Context equality does **not** hold (P3 peers; cost-branch arm).
  - "N ⊆ context" holds for both by construction, under the oracle condition.
  - Reported as **not a lemma**: it is true by construction.
- **Context-size axis (inside the original scope):**
  - The 4S context is always a superset of the 2S+cache context at node level (analysis §2: 108 of 648 strictly larger, never smaller).
  - With byte-monotone costs, the cost branch never selects a smaller base.
  - So **the context-cost claim in D085 is not supported against 2S+cache.**
  - Retrieval latency is unevaluated, and is a property of the cache that 2S+cache also carries.
- **Historical DOE-7C:** no controller outputs to audit. Gate A item 5 reduces to this record.
- **Back-flow (Gate A item 7):** none, in code or through people, for every evidence version.
