# SRSM-v3 step 8: closure of the controller-specific claims (2026-11-19)

**Authority.**
- The owner's final decision of 2026-11-18, step 8.
- The terminal rules of `GATE_A_CARD.md` §7, frozen on 2026-11-19 under the owner's delegation ("推奨でよい、おまかせする").
- Decider: the lead architect / owner, through that delegation.
- **Self-review.** The work, the checks and this record were all prepared by the implementing agent. No independent reviewer was available.

## 1. End conditions met

| Condition (card §7) | Result | Record |
|---|---|---|
| Step 7 conformant | **CONFORMANT**: S1–S7 all pass. N1 (X22 tests) passes; N2 is not applicable | `STEP7_RESULT.json` |
| Layer-1 derivation reaches its target | **L2 reached.** The OPEN equality is proved for all inputs in Q; layer 2 holds by construction. L1 is not reached: contexts differ, as known beforehand | `LAYER1_DERIVATION.md` |

**Step 7 details:**
- S1: the version matches.
- S2: 6 / 6 unit tests pass.
- S3: 4 / 4 fixture modes and `p3_bc` values match.
- S4: LP-v1 regenerates identically.
- S5: both enumerations reproduce.
- S6: 21 / 21 CL-v1 clauses are decidable, and all hold (K2 sizes from `cobc --tsymbols`).
- S7: the controller imports only the standard library, and no module writes the scenario file.

**Disclosure.**
- Step-7 attempt 1 stopped before writing any result. `subprocess` decoded the compiler listing as cp932.
- The fix sets UTF-8 decoding in one line. No clause, rule or threshold changed.

## 2. Closing sentence

> Within LP-v1, the program-node abstraction, single-query routing, and the frozen controller version (`ec30b4ab…`), the 4-state controller's OPEN decision is identical, for every input, to that of a 2-state router (fixed LOCAL plus missing-only CLOSURE, with P3 membership counted as available). This is proved (Lemma 1) and checked by enumeration. "Required nodes are in the context" holds by construction in both routers. The 4-state context is never smaller than the 2-state context (Lemma 2), so the context-cost claim of D085 is also not supported against that router. Statements about the four fixtures hold under the oracle condition, because their required sets were derived from the D079–D084 results. Retrieval latency and cache maintenance were not evaluated; they belong to the cache, which the 2-state router also carries. Token capacity, truncation, copybook-level nodes and automated derivation of the required set are outside this result. **The controller-specific claims of SRSM-v3 are closed in this scope.**

## 3. What closes, what stays

| Item | Status |
|---|---|
| Controller-specific claims: routing benefit, coverage, context cost | **Closed** in the scope of §2 |
| Controller-specific product claims | **Closed.** They were already frozen by the owner's decision of 2026-11-18 |
| **SRSM-v3 name** | **Held until Gate B.** X22 was committed as part of SRSM-v3 (`d64d12d`, "SRSM-v3: add complementary X22 specialist portfolio"), so the name cannot close on the controller alone (card §7) |
| Layer 3: X22 specialist routing on `context_mode` | **Unconfirmed.** It is a separate hypothesis for Gate B. In the current version it selects IDs only, with no bodies |
| SRSM name as a whole | A separate owner decision after Gate B |
| Kept assets | `context_controller.py` (reference implementation, conformant), LP-v1, CT-v1, CL-v1, the 4 fixtures, the enumerations, the lemmas, and the negative structural result ("4-state reduces to 2-state with cache under LOCAL ⊆ P3") |
| IR22 / slicing | A separate candidate with its own name and stage 0. Not started |

## 4. Reopen criterion

**Reopening a closed controller claim** requires a new, separately registered hypothesis that names a mechanism the 2-state router with the same P3 information cannot reproduce. The same discipline as the SF2/D3 closure applies. Evidence for it must come from:
- a router version other than `ec30b4ab…`; or
- inputs outside LP-v1's abstraction, such as token capacity or copybook-level nodes.

**Not reopening evidence:** any result inside this scope.
