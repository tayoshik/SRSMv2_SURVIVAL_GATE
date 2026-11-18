# CONTRADICTED decision table, version CT-v0 (DRAFT; not approved, not in use)

**Basis.** The owner's final decision of 2026-11-18, item 4. **This is the step-5 draft.**
- It is not in force until the responsible person approves it and the version is frozen.
- On approval it becomes CT-v1, with the approver and date in §6.

## 1. Definition (as fixed by the decision)

> CONTRADICTED は、凍結された証拠集合と検証契約の間に、事前定義された明確な矛盾が確認された場合に限り付与する。証拠不足、未解決依存、取得失敗、検証不能は CONTRADICTED に含めない。

**Frozen evidence set.** The context actually given to the reasoner, built by LP-v1 (`LOCAL_P3_SPEC.md`), and the sha256 of every file in it:
- the fixed LOCAL; or
- the missing-only CLOSURE;
- plus any deterministic-analysis results that are cited.

The set is frozen per query, before the model output is seen.

**Verification contract.** The Canonical Contract and verifiers registered for the query's risk level (`SRSM_V3_ARCHITECTURE.md` §9), versioned.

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
| 0 | Risk HIGH or MIGRATION_BOUNDARY | Human review, in addition to every row below | `HUMAN_REVIEW`; a person sets the final state |
| 1 | Explicit contract violation: the candidate breaks a predefined contract clause (see §4) that is checkable on the frozen evidence set | Reject automatically | `CONTRADICTED` |
| 2 | Conflict between evidence items, such as two files or a file and a deterministic result | Re-retrieve once with the same LP-v1 rules. If resolved, re-evaluate from row 1. If not | `HUMAN_REVIEW` (default disposition `VERIFY_OPEN`) |
| 3 | Model output conflicts with a deterministic analysis result | Re-verify or re-infer once. If resolved, re-evaluate from row 1. If not | `HUMAN_REVIEW` (default disposition `VERIFY_OPEN`) |
| 4 | Missing evidence, unresolved dependency, or retrieval failure | No retry beyond what LP-v1 defines | `ROUTE_OPEN` |
| 5 | Context built, but the decision cannot be confirmed | — | `VERIFY_OPEN` |
| 6 | All checks pass | — | `VERIFIED` |

## 4. "Predefined, explicit" conflict (row 1)

A conflict qualifies only if all three hold:
- it is a clause registered in the contract **before** the query was run: for example, a field width, a sign or decimal rule, a return-code value, or a CALL parameter binding;
- the check is deterministic: a parser, the compiler or an executable oracle;
- the check reads only the frozen evidence set.

Anything judged by the model, or by similarity, does not qualify.

## 5. Safety accounting

| Error | Counted as |
|---|---|
| **False CONTRADICTED** (later shown to be consistent) | Safety failure |
| False VERIFIED | Safety failure |
| OPEN on a case that later proves decidable | Coverage loss, not a safety failure |

## 6. Approval (blank until approved)

- **Approver:** ____
- **Date:** ____
- **Frozen version:** CT-v1 ____

**Open points for the approver:**
1. **Row 0 order.** Does HIGH risk bypass automatic rejection (row 1), or is rejection applied first and then reviewed?
2. **Re-retrieval in row 2.** Should it be allowed to extend beyond the LP-v1 context, or only retry the same rules?
3. **Row 1 clause list.** This corpus has no registered contract-clause list yet. It must exist before any query is run.
