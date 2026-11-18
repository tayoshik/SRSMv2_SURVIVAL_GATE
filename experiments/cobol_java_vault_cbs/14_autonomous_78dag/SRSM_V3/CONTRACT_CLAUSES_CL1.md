# Contract-clause list CL-v1 (CT-v1 row 1)

**Status.** Registered on 2026-11-19, before step 7.
- **Drafted by the implementing agent.** On 2026-11-19 the owner delegated confirmation ("推奨でよい、おまかせする").
- CT-v1 §6.3 names the owner as author. This record discloses that the content was agent-drafted under that delegation.

**Generator.** `contract_clauses.py` → `CONTRACT_CLAUSES_CL1.json`. It is deterministic and records the sha256 of every source file involved.

## Scope

Every static `CALL` whose caller and callee both lie in one fixture's missing-only CLOSURE program set (LP-v1). There are 5 call sites:

| Call site | Callee | Fixture |
|---|---|---|
| ACHRECV0 | AUDTLOG0 | D079 |
| EODPROC0 | AUDTLOG0 | D079 |
| EOMPROC0 | AUDTLOG0 | D079 |
| EOMPROC0 | FEECALC0 | D080 |
| DISPMGT0 | DATEUTIL | D084 |

D082 (BSACTRO) has no call inside its context. ODMGMT0 (D080, `SHARED_CONTRACT`) is not called by EOMPROC0, so no CALL clause applies to it.

## Clause types

| Type | Clause | Deterministic check |
|---|---|---|
| **K1_ARITY** | The number of `USING` arguments at the call equals the number of `USING` parameters in the callee's `PROCEDURE DIVISION` | Source parse |
| **K2_SIZE** | For each position *i*, the byte size of the caller's argument *i* equals the byte size of the callee's parameter *i* | `cobc --tsymbols` (GnuCOBOL 3.1.2) symbol tables of caller and callee |

**Count.** 21 clauses: 5 of type K1 and 16 of type K2. Call-site line numbers follow `fixture_local_inventory.code()` (Python `str.splitlines`), the inventory's existing convention.

## Not in CL-v1

The following are possible later versions; each needs its own registration:
- sign and decimal rules;
- return-code values;
- `SHARED_CONTRACT` record-layout identity between programs that do not call each other.

## Use

- CT-v1 row 1 may fire only on these 21 clauses, and only on the LP-v1 frozen evidence set.
- **No query is run in this phase.** Step 7 checks only that every clause is deterministically decidable on the frozen evidence. Each clause's holds / violated value is recorded as a finding about the corpus.
- A violated clause is not an implementation non-conformance.
