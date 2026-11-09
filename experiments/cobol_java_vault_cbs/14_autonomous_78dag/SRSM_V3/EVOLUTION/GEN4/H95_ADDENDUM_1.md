# H95 addendum 1 (written after C1 and C3 finished, before any C1 / C3 / C2 result was opened)

**Context.**
- The owner forwarded a second review round (ChatGPT and Claude, 2026-11-09) on the H94 verdict and the frozen H95 card.
- Its consensus asks for the following, before results are viewed:
  - an erratum;
  - one rule-D clarification;
  - fixed interpretation limits;
  - a fixed list of exploratory descriptors.
- **Nothing in the frozen card's thresholds, rules or code paths changes.**
- At the time of writing, `RESULTS_H95/H95_C1.json` and `H95_C3.json` exist but had not been opened; C2 was running (only its progress line for H94 s6 had been seen).

## 1. Erratum: one-letter bound

The card's §C1 text, the `bound` string in `h95_diag.py`, and my discussion prompt to the reviewers state the bound with the pair types swapped. The correct statement:

- A model whose output does not depend on query letter 1 cannot tell H (ab) from P2 (cb), so it scores exactly 0 on **L1 pairs** (H & P2).
- A model that ignores letter 2 cannot tell H (ab) from P1 (ad), so it scores exactly 0 on **L2 pairs** (H & P1).

The computations follow the H90 definitions and are unaffected: L1 = H·P2, L2 = H·P1 (`h95_diag.score`). The pooled bound (≤ 0.5) and "min(L1, L2) > 0 requires both letters" are also unaffected.

## 2. Rule D: rows 1 and 3 both firing

Row 2 is conditioned on row 1 not firing; row 3 is not. If rows 1 and 3 both fire:
- both are reported;
- no proposal is selected automatically;
- the owner decides.

Thresholds and each row's truth value are computed as frozen. If seed 8 fails the oracle criterion, the 3 / 4 rule needs all three other seeds; this is stated as logic only.

## 3. Interpretation limits (fixed before viewing)

- **Row 1** (A recovers near) supports separate softmax **specifically** only if A recovers and B (value-only zeroing) does not recover comparably. A − B is reported for every seed. If both A and B recover, row 1 may fire by the rule, but it is not read as normalisation competition.
- **Row 3** (oracle − sham, pooled pair). It shows only that forced insertion of the candidate positions raised the pooled pair rate over sham. The following are not separated:
  - letter-1 or letter-2 routes;
  - restored query sensitivity;
  - position prior (sham is not band-matched);
  - push-out.

  Oracle − vperm is "consistent vs inconsistent content", not pure content.
- An **oracle negative** is not read as "candidates cannot be used" if any of these holds:
  - oracle and sham are both below no-insertion;
  - many important positions were pushed out;
  - inserted mass is spread thin.
- **Near recovery:**
  - The 50 % share stays the decision rule; it is a conventional threshold.
  - Also reported: the recovery share with its interval, the 25 % / 75 % sensitivity (descriptive only), the absolute differences, and whether A is non-inferior to H88 (margin −0.05).
- **Equivalence and the H94 claim scope** are written as follows. The H94 card's equivalence holds for each fixed seed on the floor-level pooled metric. It is not a statement about two-letter ability, type-specific effects, higher performance ranges or the seed population.
- **C2:**
  - Sign convention: dL/dg > 0 means gradient descent lowers g and closes the gate.
  - The checkpoints contain no optimizer state (`ld_h68.py:84` saves model and aux head only). Adam one-step reproduction and `exp_avg` checks are therefore impossible.
  - C2 gives local gradient directions at init and at 24k (eval mode, unclipped, main + aux loss) and net changes only. Disagreement with the drift is listed as unresolved, not explained.

## 4. Exploratory descriptors (fixed now; outside rule D)

These are additional tabulations of the **same** forward conditions; no new intervention condition is added. They are run by `h95_explore.py` (cap 60 min) after this addendum is committed.

For SF2 H94, SF2 H88 and TG H86, far and near, actual condition:
- role-wise single accuracy (H, P1, P2);
- the within-pair **same-answer rate** for L1 and L2 pairs;
- the predicted-label distribution per role;
- correct-pair event counts L1 and L2.

For SF2 H94 (H88 reference), far:
- at the decision position, per layer, for oracle and sham:
  - forced positions already in the actual top-k;
  - effective new insertions;
  - attention mass on inserted positions;
- the no-insertion versus sham pooled pair difference.

For near (H94):
- A − B paired difference;
- recovery share (A − actual) / (H88 − actual), with bootstrap interval;
- the 25 % / 75 % sensitivity;
- A versus H88 non-inferiority (descriptive).

Gate: a layer × seed table of logits (init, 12k, 24k, slope), from the logs and the checkpoints.

## 5. Not done, owner

- TG path check (forward patching);
- position-mean value replacement;
- band-matched sham;
- next-arm primary (type-wise joint rule; whether 1/9 is a condition or a reference);
- budget accounting for the 6-min overrun;
- any training arm.
