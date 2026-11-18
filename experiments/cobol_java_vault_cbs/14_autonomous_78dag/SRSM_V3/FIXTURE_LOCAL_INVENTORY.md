# Fixture asset inventory (step 4 input; owner final decision 2026-11-18, item 3)

**Tool.** `fixture_local_inventory.py`, deterministic, with its rules fixed in the docstring.

**Output.** `FIXTURE_LOCAL_INVENTORY.json`. It records the sha256 of every program and copybook, the Makefile, and `validation_scenarios.jsonl`.

**Source tree.** `01_cobol_original/cobol-banking-system-main`, built with GnuCOBOL `cobc -x -free -I copybooks`.

**Scope.** This is an inventory, not a specification. The LOCAL / P3 freeze waits on the owner decisions in §3.

## 1. Asset types present in the tree

| Type | Count |
|---|---|
| `.cob` (`src/` 25, `tests/` 30) | 55 |
| `.cpy` (`copybooks/`) | 18 |
| JCL, SQL (`EXEC SQL`), CICS (`EXEC CICS`) | **0** |

So the JCL, SQL and CICS clauses of the LOCAL specification cannot be exercised on these fixtures. They can only be written as rules.

Further results of the scan:
- 0 nested COPY;
- 0 unresolved COPY;
- 0 dynamic CALL;
- 0 `COPY … REPLACING`.

## 2. Per fixture (validation_scenarios.jsonl)

| Fixture (expected route) | LOCAL nodes | P3 nodes | Decision-critical | COPY members of the LOCAL program | Static CALLs of the LOCAL program |
|---|---|---|---|---|---|
| D082 source-sufficient (LOCAL) | BSACTRO | BSACTRO, CTRFIL0 | none | CPYCONST, CPYCTR | none |
| D079 partial bundling (CLOSURE) | ACHRECV0 | ACHRECV0, AUDTLOG0, REGDCHK0 | AUDTLOG0, EODPROC0, EOMPROC0 | CPYAUDT, CPYOFAC, CPYACCT | AUDTLOG0, OFACCHK0, REGDCHK0 |
| D080 complete bundling (P3_BUNDLED) | EOMPROC0 | EOMPROC0, FEECALC0, ODMGMT0 | FEECALC0, ODMGMT0 | CPYCONST, CPYFEE, CPYTXN, CPYGL, CPYAUDT, CPYACCT, CPYBATCH | AUDTLOG0, FEECALC0, TXNPOST0 |
| D084 low BC (CLOSURE) | DISPMGT0 | DISPMGT0, DORMANT0 | DATEUTIL | CPYDSP, CPYACCT | DATEUTIL |

**Notes.**
- The decision-critical nodes are not a CALL closure of the LOCAL program.
  - D079: EODPROC0 and EOMPROC0 are other callers of AUDTLOG0 (relation `CROSS_CALLER_CONSISTENCY`).
  - D080: ODMGMT0 is not called by EOMPROC0 (relation `SHARED_CONTRACT`).
- Every program has existing executable tests that CALL it (`tests_calling` in the JSON).

## 3. Discrepancies with the final decision (owner decision needed before the freeze)

### 3.1 P3 is a precomputed graph partition unit, not a dependency closure or cache

**Where P3 comes from.** DOE-8P, recorded as D074 in `DECISION_LOG.md`, selected `P3_SEMANTIC_WEIGHTED_BALANCED_GRAPH`:
- a size-constrained partition of the program↔copybook usage graph;
- shared copybooks are hub-discounted (each copybook contributes 1/degree);
- 14 units.

The DOE-7C fixtures use its units as "P3".

**How P3 differs from a dependency closure:**
- The P3 units contain **source programs only**, never copybooks.
- P3 can miss every decision-critical node: BC = 0 in D082 and in D084 (`DOE7C_PILOT/Block3_LowCoupling/block3_manifest.json`, `NonCeiling_LowBC/prereg_manifest.json`).
- P3 also includes non-required peers. Examples: CTRFIL0 in D082, DORMANT0 in D084, and REGDCHK0 in D079, which is called but not decision-critical.

**Consequence.** Freezing P3 as 「事前計算済みの依存閉包または依存キャッシュ」 would define a different object from the one DOE-7C measured.

**Options:**
- **(A) Recommended.** Freeze P3 as it is: the DOE-8P precomputed partition unit (version D074; membership as in the manifests). For item 3's attribution, treat P3's benefit as a **precomputed co-location** benefit, which belongs to the bundle / cache mechanism.
- **(B)** Define a new object, a "precomputed dependency closure". It would need its own construction rule and version, and it is not what the fixtures measured.

### 3.2 LOCAL in DOE-7C excludes copybooks; the scenario LOCAL differs from the DOE-7C SIZE unit

- **In DOE-7C, LOCAL is a SIZE partition unit made of source programs only.**
  - D082 `SIZE_LOCAL` = BSACTRO, CTRFIL0 and CIFMGMT: two target programs plus a SIZE peer.
  - The program's own COPY members are added **only** in the CLOSURE cells.
- **`validation_scenarios.jsonl` LOCAL is the single target program.** For D082 it is BSACTRO only, not the DOE-7C SIZE unit.

**For the fixed-LOCAL specification, these need deciding:**
1. **The unit.** Either the single target program (scenario form) or the SIZE partition unit (DOE-7C form).
2. **Own COPY members.** Are the program's own COPY members inside LOCAL? DOE-7C: no.
   - If no, a LOCAL context is not even compilable on its own, and COPY resolution must count as CLOSURE.
   - Recommendation: **include own COPY members, resolved recursively, in LOCAL**. Then, for the 0-0 main comparison, missing-only CLOSURE adds only cross-program nodes. In that case the DOE-7C cells are not reproduced by the new LOCAL, and that must be stated.
3. **Ordering, deduplication, tokenisation, input limit and truncation.** DOE-7C recorded only file lists and byte counts. No ordering or truncation rule is on record, so these are new definitions.
4. **OPEN on LOCAL construction failure.** Missing source, unresolved COPY or a dynamic CALL → `ROUTE_OPEN`. No such case occurs in these fixtures.
