# DOE-X22-COMP — SoftmaxFree Failure-Region Complementarity Screening

## Research thesis

The target is **multiple non-redundant rescuers**, not one winning
SoftmaxFree formula. The experiment asks whether X06-X12 rescue different,
reproducible parts of the X05 Softmax control's failure region.

```text
F05 = {x | X05 fails on x}
Ri  = {x in F05 | Xi succeeds on x}
```

`|Ri| > 0` is useful but insufficient. The central hypothesis
`H-X22-COMP` requires distinct rescue regions (`Ri != Rj`) to survive a
matched dynamic semantic benchmark.

## Frozen comparison group

- Control: X05 Softmax Baseline
- Candidates: X06 Positive ReLU-L1, X07 Signed Evidence, X08 Dual-Channel,
  X09 Centered Position-Control, X10 Near/Far Quota, X11 Local-Global
  Length-Robust, and X12 Top-k Distractor-Resistant

Their names are falsifiable design hypotheses. They are not performance
claims.

## Primary metrics

1. `FRR_i`: fraction of X05 failures rescued by Xi.
2. `UR_i`: count of X05 failures rescued only by Xi among X06-X12.
3. `C(i,j) = P(Xi succeeds | Xj fails)`: the 7x7 complementarity matrix.
4. `rho(i,j)`: correlation between candidate failure vectors.
5. Incremental ensemble gain: changes in SafeCoverage, false-accept rate,
   and hard-case recall when Xi is added.

Overall accuracy remains a secondary diagnostic. A lower-ranked candidate
stays eligible when it supplies stable unique rescue without violating a
critical safety or cost bound.

## Four stages

1. **Static stress screening:** X05-X12 across 22 shared stress families.
2. **Dynamic semantic benchmark:** X05 and every static survivor under the
   same data, capacity, heads, optimization budget, seeds, and safety policy.
3. **Pairwise/subset ensemble evaluation:** measure incremental value and
   redundancy.
4. **Router evaluation:** choose a complementary subset per query and pass
   the admitted outputs to the X22 Arbiter.

Stage 1 is complete. Stages 2-4 remain open. Static results cannot establish
semantic safety, predictive superiority, dynamic reproducibility, or
deployable ensemble value.

## Outcome patterns

- **A — redundant family:** error correlations approach one and rescue
  regions substantially coincide.
- **B — X05 sufficient:** all candidate FRR values approach zero.
- **C — dominant single candidate:** one type covers almost all X05 failures
  and the others have no unique rescue.
- **D — complementary specialists:** multiple candidates retain distinct,
  reproducible rescue regions.

The router's final target is a complementary subset such as
`{X07, X10, X11, X05-control}`, followed by X22 Arbiter integration.
