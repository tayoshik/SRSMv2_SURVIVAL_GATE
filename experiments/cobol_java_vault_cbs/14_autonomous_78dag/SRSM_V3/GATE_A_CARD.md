# Gate A analysis-plan card (frozen 2026-11-19)

**Name.** This is a **verification plan with known findings stated**, not a pre-registration. The structural results (648 / 18,225 enumerations, the fixture routes) were known before this card. The card fixes the definitions, the rules and the verdicts of the remaining work.

**Basis.**
- The integrated conclusion of the third external consultation.
- `GATE_A_DEFINITIONS.md` (definitions read, with line references).
- Owner decisions of 2026-11-19, below.

## 1. Owner decisions (2026-11-19: 「推奨でよい、おまかせする」)

| # | Decision |
|---|---|
| D1 | **Deadlines** (JST, end of day): clause list registered by **2026-11-25**; step 7 verdict and record by **2026-12-02**; owner review on **2026-12-09** if the work is stopped |
| D2 | **End-condition change, approved before step 7 starts.** If step 7 cannot reach a verdict by 12-02, the structural analysis may be closed within the stated scope, with the reference implementation marked "conformance unconfirmed". No conformance, effectiveness or cost claim is then made for it |
| D3 | **Gate A is reduced to three items:** freezing this card; writing the layer-1 derivation; step 7. Gate B (X22 bodies and history, D086–D098, series inventory, name decisions, IR22 counting) is separate and is not a condition of step 7 |
| D4 | **Clause list.** CL-v1 is drafted by the agent, with confirmation delegated (`CONTRACT_CLAUSES_CL1.md`) |
| D5 | **Step-8 closing sentence.** It may state that the context-cost claim of D085 is also unsupported against the 2-state router with cache (this is in the original scope; `GATE_A_DEFINITIONS.md` §1, §6) |

## 2. Frozen inputs

sha256 prefixes of the on-disk working copy:

| File | sha256 |
|---|---|
| `context_controller.py` | `ec30b4ab0b022a64` |
| `validation_scenarios.jsonl` | `62ede303e7ee81ee` |
| `test_context_controller.py` | `b8a9ed5daeb124e2` |
| `LOCAL_P3_SPEC_V1.json` (LP-v1) | `5694267a6f7cc3a3` |
| `STRUCTURAL_ANALYSIS_V1.json` | `4b4bb453103cc9c3` |
| `GATE_A_DEFINITIONS.md` | `9147cc7c12205d4c` |
| `CONTRACT_CLAUSES_CL1.json` (CL-v1) | `b306cafda09d3d8f` |
| `contract_clauses.py` | `93e1aa819150054f` |

The abstract specification is `GATE_A_DEFINITIONS.md` §2–§4 together with this card. Any later change to it starts a new plan; results obtained before the change are not carried over.

## 3. Definitions fixed (from `GATE_A_DEFINITIONS.md`)

**Universe V.** Program file names `*.cob` in `src/`. Copybooks are not controller nodes.

**Inputs.** x = (LOCAL, P3, N, a, evidence_complete, byte costs). Here a = `available_for_closure`, one boolean per node of N. No cache, no state.

**4S router.** `route()` as implemented (L75–191). 2S+cache router:
- OPEN if not evidence_complete;
- otherwise NONOPEN with context LOCAL ∪ N if N \ LOCAL ⊆ a ∪ P3;
- otherwise OPEN.

**Projection π.** OPEN maps to OPEN; LOCAL, CLOSURE and P3_BUNDLED map to NONOPEN. The deterministic bypass is outside the comparison.

**Quantification Q.**
- All finite LOCAL ⊆ P3 ⊆ V (LP-v1 regime).
- All N ⊆ V, including the empty set (`bc` = 1.0 by L124).
- All a.
- Both cost-branch arms.
- Single query.

## 4. Claims and reporting levels

| Level | Claim | Name |
|---|---|---|
| L1 | For all x in Q: π(State₄(x)) = State₂(x), and Ctx₄(x) = Ctx₂(x) | Lemma, strong form |
| L2 | For all x in Q: π(State₄) = State₂, and (N ⊆ Ctx₄ ⇔ N ⊆ Ctx₂) | Lemma, weak form |
| L3 | L2 on the registered fixture N only | Finite verification |
| L4 | Agreement on the 648 enumerated cases only | Finite check |
| L5 | Observed agreement, no proof | Observation |

**Targets, fixed from the definitions:**
- **Layer 1:** the OPEN equality for all x in Q.
- **Context:** not a target of equality. The P3 peers and the cost-branch arm are known; b₂ is not definable. The known relation to be proved instead is **Ctx₂(x) ⊆ Ctx₄(x) for every non-OPEN x**: the context-size axis.
- **Layer 2** is true by construction for both routers (`GATE_A_DEFINITIONS.md` §2). It is reported as such, not as a lemma.

Results are reported as "reached level …". No intermediate restricted claim is added afterwards. If the proof fails, the result is "undetermined (proof missing)".

## 5. Step 7: conformance check

**Cap.** Half a day.

**Mandatory clauses:**

| ID | Clause | Pass rule |
|---|---|---|
| S1 | Version: `context_controller.py` sha256 equals §2 | Exact |
| S2 | The existing unit tests `test_context_controller.py` pass, unchanged | All pass |
| S3 | Each of the 4 fixtures: `route()` mode equals `expected_context_mode`, and `p3_bc` equals `expected_p3_bc` | 4 / 4 |
| S4 | LP-v1 reproducibility: `local_p3_spec` regenerates, in memory, the same P3 units and fixture sets as `LOCAL_P3_SPEC_V1.json` | Equal |
| S5 | Structural reproducibility: the enumeration regenerated in memory gives the same counts as `STRUCTURAL_ANALYSIS_V1.json` | Equal |
| S6 | Every CL-v1 clause is decidable on the frozen evidence set: K1 by parse, K2 by `cobc --tsymbols` sizes | 21 / 21 decidable |
| S7 | No code path from X22 into controller inputs or state. `context_controller.py` imports nothing beyond the standard library, and no SRSM_V3 module writes `validation_scenarios.jsonl` or controller query fields | Static check |

**Non-mandatory clauses** (recorded only):
- N1: `test_x22_portfolio.py` passes.
- N2: CT-v1 has no implementation. This is recorded as "not applicable".

**Verdict:**

| Verdict | Condition |
|---|---|
| Conformant | All of S1–S7 pass |
| Non-conformant | Any of S1–S7 fails |
| Conformance unconfirmed | No failure, but a mandatory clause could not be decided |

Further rules:
- Clause-level values from S6 (holds or violated) are corpus findings and do not affect the verdict.
- Conflicting clauses are marked undecidable and referred to the owner.

## 6. Known findings stated before this card

- 648 / 18,225 enumeration results: OPEN agreement with 2S+cache; the 4S context is never smaller.
- The fixture N are result-derived (oracle condition).
- `available_for_closure` was set from D079 / D080 / D084 / N15.
- X22 consumes `context_mode` to choose specialist IDs, which have no bodies.
- The 108 "unneeded" peers are relative to the scenario N.
- The 18,225 cases are synthetic, not historical DOE-7C.

## 7. Terminal rules for step 8

**If step 7 is conformant and the layer-1 derivation reaches its target**, close the **controller-specific claims** in the stated scope:
- single query;
- oracle condition for fixture statements;
- program-node abstraction;
- LP-v1;
- version §2.

The closing sentence names:
- the level reached;
- layer 2 as true by construction;
- the context-size relation (D5);
- retrieval latency as unevaluated and a property of the cache;
- layer 3 (X22) as unconfirmed.

**SRSM-v3 name.** The X22 portfolio was committed as "SRSM-v3: add complementary X22 specialist portfolio" (`d64d12d`), so the record places X22 inside SRSM-v3. Under the integrated conclusion, the **SRSM-v3 name is held until Gate B**. Only the controller-specific claims close at step 8.

**Other cases:**
- Step 7 non-conformant → no closure of implementation claims. The derivation may still be recorded.
- Step 7 unconfirmed by 12-02 → D2 applies.
