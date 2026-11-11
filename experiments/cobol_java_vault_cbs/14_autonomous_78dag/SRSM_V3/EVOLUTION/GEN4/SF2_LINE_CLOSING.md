# Closing: current-specification SF2 improvement line (layers 1–3)

**Decision.** The owner approved closing the line at layer 3 (2026-11-11), with the wording "供給した行を迂回して写すことはできたが、問いとの照合と、gate を越える質量はどちらも成立しなかった".

**Basis:**
- layer 1: `H94_VERDICT.md`;
- layer 2: `H97_RESULT.md`;
- layer 3: `S1_VERDICT.md` (`6ffa018`, O1) and `A2_AUDIT_RESULT.md` (`655c0fa`).

**Relation to S1_VERDICT.** `S1_VERDICT.md` §6 says "not closed; the A2 audit waits for the owner". That verdict text is left unchanged. This document records the later owner decision, which followed the A2 audit result.

**Configuration in scope.** MT-SUBJ-v3-DIST-2L D3 (centre rows at distance 98–122), 24,000 updates. SF2 as frozen:
- hard top-k (k = 16) on a salience map shared by all positions;
- far-key mass scaled by σ(far_gate) inside the shared near/far normalisation;
- aux loss λ = 1, AdamW lr 3e-4, wd 0.

## Layer 1 (gate init; H94)

> On MT-SUBJ-v3-DIST-2L D3, seeds 6–9, 24k: changing the far-gate init from −4 to 0 did not meet the frozen improvement criterion. Far pair rates stayed at the floor by letter type in both arms. This closes the line that changes only the gate init in the current configuration.

## Layer 2 (registered diagnostics; H97)

> This matched the registered prediction "content does not reach the decision". In the far condition of 8 models (gate init −4 and 0), no consistent following of the centre-row verbs was detected (unstable 1.00, |C_m| ≤ 0.03), and forcing the selection at inference did not restore it. Whether this is a structural defect, non-selection during training, or an out-of-distribution insertion is not separated. S0 was not frozen before opening.

## Layer 3 (Stage 1 and the A2 feasibility audit)

> When the queried far row was supplied during training with the gate bypassed (Oq-m, seeds 10 and 11), the reader learned to copy the supplied row: far C_m 1.0 vs a distance-matched sham at ≈ 0 (frozen branch O1). The copy did not involve the query. The reader followed any supplied centre row (0.998–1.000), and split 50 / 50 when the queried row and another centre row were both supplied. It did not survive without the bypass: the gate stayed closed (σ ≈ 0.01), the supplied row received ≈ 1 % of the mass, and C_m was ≈ 0. The Oq-m models also lost near performance (natural near triple ≈ 0 vs 0.37–0.38).
>
> **Copying the supplied row through the bypass was achieved. Matching to the query and mass across the gate were not.**
>
> In addition, query letter 1 was carried to the decision position at ≥ 0.90 in only 3 of 8 trained models, although it was fully present at position 181. A gradient route to a selector exists only through the keys it already selects; at init that covers the queried row in about 0.30 of contexts, close to the random rate of 0.26.
>
> This closes **the current-specification SF2 improvement line**: changes to gate init, inference-time oracles, and training-time supply of the queried row with gate bypass, within the configuration above.

**Note to layer 3 (owner-approved 2026-11-11; the body above is unchanged).** The note comes from item 2 of the integrated conclusion of `SF2_next_series_direction_discussion.md`.
> In the Oq-m training distribution the supplied centre row was always the correct row, so matching was not needed. Ability under a training condition that requires matching was not tested. "COPY" names the behaviour of following the supplied row; the internal mechanism is not established.

Stage-0 additions (`STAGE0_AUDIT.md`):
- the bypass weights are q·k-dependent, so the E2 50 / 50 is not structural;
- the Oq-m near loss is "near ability lost (cause not established)", with query-insensitive output in about half of the near contexts.

## Limits

**Not claimed:**
- "SF2 cannot do far retrieval" in general;
- "selection is (or is not) the bottleneck";
- anything about SF3 / SF4, FAM5 or public SF2 claims.

**Untested:** two seeds per arm in Stage 1 (pilot). The 95 % upper bound for a mechanism that was never seen is a reference calculation only.

**Out of scope, open for a new card (owner) — a query-conditioned selector (A2) that:**
- reads positions 181 and 182;
- has a mass route past the gate;
- meets near non-inferiority.

Also out of scope: separate near/far normalisation (B2), and other value / readout changes. None is recommended or started by this closing.

## Budget

Cumulative ≈ 17.7 h of the 19 h normal cap (Stage 1 7.27 h, A2 audit 0.8 h). The O0 reserve was not used.
