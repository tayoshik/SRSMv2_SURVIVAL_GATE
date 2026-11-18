# CONTRADICTED decision table, version CT-v1 (approved and frozen 2026-11-18)

**Basis.** The owner's final decision of 2026-11-18, item 4.
- The step-5 draft was CT-v0 (commit `1e9795a`).
- The approver settled CT-v0's three open points on 2026-11-18 (§6). This version applies those settlements and nothing else.
- **In force for use**, subject to the gate in §6.3: no query is run until the row-1 clause list is registered.

## 1. Definition (as fixed by the decision)

> CONTRADICTED は、凍結された証拠集合と検証契約の間に、事前定義された明確な矛盾が確認された場合に限り付与する。証拠不足、未解決依存、取得失敗、検証不能は CONTRADICTED に含めない。

**Frozen evidence set.** The context actually given to the reasoner, built by LP-v1 (`LOCAL_P3_SPEC.md`), and the sha256 of every file in it:
- the fixed LOCAL; or
- the missing-only CLOSURE;
- plus any deterministic-analysis results that are cited.

The set is frozen per query, before the model output is seen.

**Verification contract.** The Canonical Contract and verifiers registered for the query's risk level (`SRSM_V3_ARCHITECTURE.md` §9), versioned. Row 1 uses the registered contract-clause list (§6.3).

## 2. Outcome states

| State | Meaning |
|---|---|
| `VERIFIED` | The contract and the verifiers pass on the frozen evidence set |
| `CONTRADICTED` | A **predefined, explicit** conflict between the frozen evidence set and the contract (§3 row 1), confirmed |
| `ROUTE_OPEN` | The context cannot be built or is incomplete: missing evidence, unresolved dependency, retrieval failure, LP-v1 construction failure |
| `VERIFY_OPEN` | The context was built, but no decision can be confirmed: verifier inconclusive, or a conflict still unresolved after the allowed retry |
| `HUMAN_REVIEW` | Escalated to a person; the final state is set by that person |

## 3. Decision table

| # | Situation (checked in this order) | Action | Resulting state |
|---|---|---|---|
| 0 | Risk HIGH or MIGRATION_BOUNDARY | **No automatic rejection and no automatic state.** Rows 1–6 are still evaluated, but only as findings attached to the review record. A person decides | `HUMAN_REVIEW`; the person sets the final state |
| 1 | Explicit contract violation: the candidate breaks a registered contract clause (§4, §6.3) that is checkable on the frozen evidence set | Reject automatically (rows with risk LOW / MEDIUM only; see row 0) | `CONTRADICTED` |
| 2 | Conflict between evidence items, such as two files or a file and a deterministic result | Retry once **within LP-v1 only**: rebuild the context by the same LP-v1 rules and re-check every sha256. Nothing outside the LP-v1 context is fetched. If resolved, re-evaluate from row 1. If not | `HUMAN_REVIEW` (default disposition `VERIFY_OPEN`) |
| 3 | Model output conflicts with a deterministic analysis result | Re-verify or re-infer once. If resolved, re-evaluate from row 1. If not | `HUMAN_REVIEW` (default disposition `VERIFY_OPEN`) |
| 4 | Missing evidence, unresolved dependency, or retrieval failure | No retry beyond what LP-v1 defines | `ROUTE_OPEN` |
| 5 | Context built, but the decision cannot be confirmed | — | `VERIFY_OPEN` |
| 6 | All checks pass | — | `VERIFIED` |

**Note on row 2.** LP-v1 is deterministic and has no query or retrieval parameters to adjust. A retry under the same rules can therefore only clear a construction or read fault, which the sha256 re-check detects. A conflict that is genuinely in the evidence will persist and go to `HUMAN_REVIEW`. Changing the retrieval rules would need a new LP version; it is not a row-2 retry.

## 4. "Predefined, explicit" conflict (row 1)

A conflict qualifies only if all three hold:
- it is a clause in the registered clause list (§6.3), registered **before** the query was run: for example, a field width, a sign or decimal rule, a return-code value, or a CALL parameter binding;
- the check is deterministic: a parser, the compiler or an executable oracle;
- the check reads only the frozen evidence set.

Anything judged by the model, or by similarity, does not qualify.

## 5. Safety accounting

| Error | Counted as |
|---|---|
| **False CONTRADICTED** (later shown to be consistent) | Safety failure |
| False VERIFIED | Safety failure |
| OPEN on a case that later proves decidable | Coverage loss, not a safety failure |

A person's final state on a row-0 case is scored the same way.

## 6. Approval

- **Approver:** lead architect / owner
- **Date:** 2026-11-18
- **Frozen version:** CT-v1 (this file). Any later change is a new version with its own approval.

**Settlements of the CT-v0 open points (approver, 2026-11-18):**
1. **HIGH risk.** No automatic rejection; human review only. Reason given: a false positive in the HIGH-risk check would otherwise discard valid evidence or constraints unseen. Final responsibility and the audit trail stay with a person. Applied in row 0.
2. **Re-retrieval in row 2.** Only within the same LP-v1 rules and context; nothing outside it is fetched. Reason given: unbounded re-retrieval would break the frozen spec's closed scope and reproducibility. An unresolved conflict goes to human review. Applied in row 2, with the note under §3.
3. **Row-1 clause list.**
   - **Author:** the lead architect / owner. An implementing agent may be asked to extract a draft; the owner confirms it.
   - **When:** after step 6 (structural analysis record) and before step 7 (fixture conformance check), i.e. before any query is run.
   - **Gate:** step 7 does not start until the clause list is registered with a version and sha256. Until then, row 1 cannot fire.
