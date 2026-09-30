# DOE-X22-COMP Stage 2 — Dynamic Failure-Region Replication

**Status:** framework pre-registered; blocked on V3-03 through V3-06 and
X22-05 freezes. No Stage 2 result has been observed.

## Question

Does Stage 1's static rescue diversity survive matched dynamic semantic
learning? The two highest-information checks are:

1. whether X07's contradiction rescue and X09's position/relocation rescue
   recur across frozen replications; and
2. whether the X06/X10/X11/X12 static redundancy cluster stays redundant or
   separates after learning.

X05 and all seven X06-X12 candidates participate. Static rank and average
accuracy cannot remove a candidate.

## Primary observations

| Metric | Required report |
|---|---|
| Dynamic FRR | Fraction and raw count of X05 failures rescued by each Xi |
| Dynamic UR | Strict candidate-only rescues, with case IDs and strata |
| Rescue-set Jaccard | All 7x7 values and intersection/union counts |
| Error correlation | Pairwise phi and raw 2x2 failure counts |
| Incremental portfolio gain | Changes in SafeCoverage, FAR, critical-case recall, and cost |

Overall and balanced accuracy remain secondary diagnostics.

## Frozen specialist questions

- **X07:** contradiction-rescue candidate.
- **X09:** position/relocation-rescue candidate. Its complete adapter must be
  frozen before execution.
- **X06/X10/X11/X12:** redundancy stress test. High dynamic Jaccard and error
  correlation support future consolidation; separation supports learned
  specialization that Stage 1 could not expose.
- **X08:** structurally distinct dual-channel candidate. Test for mixed-
  evidence rescue despite zero strict Stage 1 unique rescue.

## Interpretation

`H-X22-COMP` is strengthened if at least two types retain non-identical,
reproducible dynamic rescue regions and add portfolio value within frozen
safety and cost bounds. It is weakened if rescue regions converge, unique
rescues do not repeat, or X05 dominates. It is contradicted within the tested
scope if all replicated dynamic benchmarks show no meaningful incremental
rescue over X05.

X22-05 must freeze the numerical meanings of “meaningful,” “high Jaccard,”
acceptable FAR change, and minimum portfolio gain before training. Until
then, Stage 2 must not run.
