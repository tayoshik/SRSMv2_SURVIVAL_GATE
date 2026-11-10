# A2 feasibility audit (after S1 = O1): registration

**Basis**
- `S1_VERDICT.md` (`6ffa018`): branch O1.
- The A2 feasibility audit was defined in the approval round (`Stage1_approval_judgment.md`, "O1の後に行うA2の成立監査"). A2 may be applied for only if all of these pass:
  1. both query letters are identifiable at the decision position 182 (letter 1 at 181 retained);
  2. a gradient route reaches a query-conditioned selector through hard top-k;
  3. there is a way to get Oq-m-level mass without the gate bypass (sets how the gate is handled).
- The owner approved the audit plus one copy-vs-match check (2026-11-11): "推奨に従う、この程度の判断は、自律的に進めてよい".

**Scope**
- No training and no parameter update. Forward passes, plus perturbation forwards for item 2.
- Code: `a2_audit.py`. Output: `RESULTS_A2/A2_AUDIT.json`.
- Budget: < 1 h. Cumulative use before this audit ≈ 16.9 h of the 19 h cap.
- Applying for A2 itself (a new arm) stays with the owner, whatever the outcome here.

**Models**
- S1 Oq-m s10 / s11 and S1 sham s10 / s11 (24k).
- H88 SF2 s6–9 (stock SF2, 24k).
- Fresh SF2 init with seeds 10 / 11 (the S1 inits; gate −4).

**Rules are fixed here, before any audit number is seen.**

**Layer naming.** "Layer 0" is `blocks[0]`. "Layer 1" is `blocks[1]`, the last layer, whose decision-position output feeds the head. "Block-1 input" is the residual stream after `blocks[0]`.

**Gradient method for 2a.** The unit check uses autograd on the per-key salience tensor after the hard top-k (backward only, no optimizer step). Top-k indices carry no gradient, so this is the derivative with the selection held fixed.

## Item 1: query identifiability at 182

- **Probe.** A linear probe (LBFGS, the H87 recipe), one per query letter.
- **Data.** Fit on 10,000 fresh D3 contexts (`MTv3d2l-A2-probe-fit`; far and near as generated). Test on 2,000 (`MTv3d2l-A2-probe-test`). No forcing.
- **Representations:**
  - block-1 input at 182 (primary; this is what a layer-1 query-conditioned selector at the decision position would see);
  - final z at 182;
  - block-1 input at 181 (descriptive).
- **Chance:** 1/16.
- **Rule:**
  - `PASS`: held-out accuracy ≥ 0.90 for both letters at block-1 input / 182, in all 8 trained models (H88 × 4, S1 × 4);
  - `PARTIAL`: letter 1 ≥ 0.90 in some but not all;
  - `FAIL`: letter 1 < 0.90 in all.

## Item 2: gradient route through hard top-k

- **2a, unit check (seed-10 init and H88 s6).** Pick one far key at the decision position that is selected and one that no position selects. Add ε = 1e-3 to that key's salience output (the per-key score that the hard top-k ranks; a query-conditioned score has the same top-k structure), with the selection fixed (straight perturbation, no reselection), and record the loss change.
  - Expected: non-zero for the selected key, exactly 0 for the unselected one.
  - This confirms that the selector gets signal only through selected keys (W30).
- **2b, reach rate.** r = share of 1,000 far contexts in which at least one of the queried row's 3 positions (verb, t1, t2) is in the far top-k at 182.
  - Measured per layer, at init (seeds 10, 11), H88 s6–9 and S1 sham (natural).
  - Random-selection reference: 1 − C(164, 16) / C(167, 16) ≈ 0.26.
- **Rule:**
  - `PASS`: 2a as expected, and r at init ≥ 0.20 in layer 1 for both init seeds. Signal reaches the correct row in at least one context in five from the start.
  - `SPARSE`: 2a as expected but the rate condition fails.
  - `FAIL`: 2a not as expected.

## Item 3: mass and gate without bypass (S1 Oq-m s10, s11)

- **Measures:**
  - the 24k gate values σ(far_gate) per layer;
  - mass at 182 on the forced queried positions, with and without bypass (first 200 far contexts);
  - far C_m with the queried row forced **without** bypass, on 500 far contexts (verb-permutation diagnostic).
- **Rule:**
  - `BYPASS_NOT_NEEDED`: no-bypass C_m ≥ 0.90 in both seeds;
  - `BYPASS_ESSENTIAL`: ≤ 0.10 in both;
  - `PARTIAL`: otherwise.
- This item feeds the gate decision of an A2 card. It is not a pass/fail of A2.

## Check C: copy vs match (approved add-on)

- **Setup.** S1 Oq-m s10, s11; 500 fresh far contexts (`MTv3d2l-A2-copy`); verb-permutation diagnostic (3 queries × 6 permutations); gate bypass on forced positions. For query role q, the alternative role is next(q) in the order H → P1 → P2 → H.
- **Conditions:**
  - E0: the queried row forced (reference; S1 primary condition);
  - E1: only the alternative (non-queried) centre row forced;
  - E2: the queried row and the alternative row forced (6 positions).
- **Measures:**
  - follow_q = share of predictions equal to the queried row's label;
  - follow_alt = the same for the alternative row's label.
- **Rule (both Oq-m seeds):**
  - `COPY`: E1 follow_alt ≥ 0.90;
  - `MATCH`: E1 follow_alt ≤ 0.50 **and** E2 follow_q ≥ 0.90;
  - `MIXED`: otherwise.
- Sham models are run in the same conditions, descriptively.

**What COPY means for A2.** COPY does not rule A2 out. A reader that copies the supplied row works if the selector itself picks the queried row. COPY therefore means that all query matching must sit in the selector, and that the S1 result says nothing about query-matched reading.

## Overall

- Recommend applying for an A2 card only if items 1 and 2 are both `PASS`. Item 3 and check C are written into the A2 card's design conditions.
- The near non-inferiority condition (S1 near-loss flag) is already required for any A2 card.
- Otherwise: report, no A2 application.
