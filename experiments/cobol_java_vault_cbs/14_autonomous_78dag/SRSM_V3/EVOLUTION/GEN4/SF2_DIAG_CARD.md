# SF2 diagnosis card (FROZEN before any SF2 port run result is opened)

**Purpose.** Interpret the SF2 port runs (`SF2_PORT_CARD.md`, B / a / b × seeds 40, 41) beyond the primary criteria.
- Are their far answers a target match, or a position, query-ignoring, one-letter or T5-type shortcut?
- What does SF2's selection do at the decision position?

The battery does **not** change the development label of the port card. It narrows or qualifies its reading.

**Code.** `sf2_diag.py`; it reuses the constructions and statistics of `e0_battery.py` (frozen `06b94a9`).

**Self-check.** `RESULTS_SF2P/SF2_DIAG_SELFCHECK.json`, run while the port training ran. It uses only synthetic policies; no port model has been evaluated.

## 1. Items

New RNG `MTv3d2l-SF2P-diag`: 1,000 far and 500 near contexts. They differ from the port development set (`MTv3d2l-SF2P-dev-eval`) and from every earlier set. The tests T1–T5 are built exactly as in `E0_CARD.md` §1.

## 2. Thresholds re-derived for SF2 (procedure fixed in code before any model output)

**Procedure.** For each test, the threshold is the midpoint between two point values, computed on this item set:
- the near-ceiling random-error policy `noise_0.15`;
- the 50 % context-level mixture of the test's designed shortcut.

The threshold is applied to the same bound side as E0. All values are far.

| Test | Bound | Pass reference (noise 0.15) | Fail reference | **Derived threshold** | E0 value (for comparison) |
|---|---|---|---|---|---|
| T1 RowMove CF_cond | LB ≥ | from noise | position ×0.5 | **0.786** | 0.75 |
| T2 QuerySwap accuracy | LB ≥ | from noise | query-ignore ×0.5 | **0.800** | 0.70 |
| T3 RowPerm diff | LB ≥ | from noise | position ×0.5 | **−0.164** | −0.05 |
| T4 Decoy diff (a and b) | LB ≥ | from noise | letter 1 ×0.5 | **−0.052** | −0.05 |
| T4 Decoy capture (a and b) | UB ≤ | from noise | letter 1 ×0.5 | **0.142** | 0.10 |
| T5 NoEvidence leak | UB ≤ | from noise | position ×0.5 | **0.497** | 0.50 |

The reference values are in `derivation` in the JSON. `DIAG_PASS` per run iff every far test meets its derived bound.

**Why re-derive rather than copy E0.** The owner asked for thresholds from SF2's task structure. The task and test constructions are unchanged, so the operating characteristics of the synthetic policies are what ties the bounds to the structure. T3's bound comes out looser than E0's: a position shortcut moves T3 by about −0.33 at 50 %, so a midpoint of −0.16 still separates it.

## 3. Self-check result (before freezing)

**`SELFCHECK_PASS = True`** with the derived thresholds:
- pass controls: `match2`, `noise_0.05`, `noise_0.15`;
- every pure shortcut fails, and fails its designed test;
- every 0.05 mixture passes;
- every 0.50 mixture fails.

**Descriptive 0.25 cells:**
- every 0.25 cell fails the battery, except `queryignore` at the **context** level, which passes;
- in E0's self-check the passing cell was `queryignore` at the **query** level. Both are about partial query-ignoring.

**Complementarity with the primary criteria** (synthetic policies run through the L1 addendum-A statistics):

| | Primary pass | Primary fail |
|---|---|---|
| **Battery pass** | `match2` and the 8 mixtures at 0.05 | `noise_0.05`, `noise_0.15`, `queryignore` context ×0.25 |
| **Battery fail** | **pure `position` and all `position` mixtures (0.25, 0.5, context and query)** | the remaining 14 policies |

**Reading:**
- The primary criteria cannot see the position shortcut. In the permutation diagnostic the verbs move within the same slots, so reading the queried row's original slot is always right. The battery (T1, T3, T5) catches it.
- The battery misses context-level partial query-ignoring at 0.25. The primary criteria catch it (min_q / triple).
- The primary criteria are strict: even `noise_0.05` fails, because 3 % random errors over 18 predictions bring the triple below 0.80.
- So the two are complementary, and a run must be read with both.

## 4. Runs, outputs and outcome table (fixed now)

**Runs.** All 6 port runs (B, a, b × 40, 41), far (verdict) and near (reported).

**Selection diagnostics** (descriptive, no threshold). At the decision position 182, per layer, on 300 far and 300 near contexts × 3 queries:
- `sel_any` / `sel_both`: the share of cases where 1 or 2 of the queried row's target positions (6s+3, 6s+4) are among the selected far keys;
- `mass_on_row`: the mean attention mass on the queried row's 6 tokens;
- `gate`: sigmoid(far_gate).

| Port label for a condition | `DIAG_PASS` in all its runs | Wording |
|---|---|---|
| passes (2 / 2) | yes | 「主判定と診断の両方で、照合という解釈と矛盾しない」 |
| passes (2 / 2) | no | 「主判定は満たしたが、診断で <failed tests> を検出。照合という解釈は当該 run で支持されない」. T1 / T3 / T5 → position; T2 → query following; T4 → one-letter competitors |
| fails | any | The diagnosis is descriptive only; the selection diagnostics locate where far access stops (selected or not, mass, gate) |

## 5. Not covered

- Template leakage beyond the T5 type.
- Distance extrapolation.
- Mechanism.
- The selection diagnostics are descriptive and have no threshold.
- Primary-blind position shortcuts are covered only by T1, T3 and T5.

## 6. Opening

This card's freeze commit creates `RESULTS_SF2P/DIAG_FROZEN`. The port chain evaluates only if that marker exists. The battery (`sf2_diag.py models`) is run after the port development evaluation.

**Seen before freezing:** the self-check outputs; the port implementation checks; the chain log lines (validity only). No port model output has been seen.
