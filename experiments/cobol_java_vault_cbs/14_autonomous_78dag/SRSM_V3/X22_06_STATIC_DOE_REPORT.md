# X22-06 Static Complementarity DOE Report

**Evidence class:** mechanism diagnostic

**Pre-registration commit:** `41ea353`

**Cells:** 8 variants x 22 fixed conditions = 176

**Predictive claim:** none

## Result

| Type | Static passes | Pass rate | X05-failure rescues | Strict unique rescues | Declared cost | Median runtime, n=256 |
|---|---:|---:|---:|---:|---|---:|
| X05 | 14/22 | 63.6% | control | 0 | O(n) | 2.91 us |
| X06 | 18/22 | 81.8% | 5 | 0 | O(n) | 1.67 us |
| X07 | 20/22 | 90.9% | 6 | 1: S15 | O(n) | 1.34 us |
| X08 | 19/22 | 86.4% | 5 | 0 | O(n) | 4.39 us |
| X09 | 20/22 | 90.9% | 6 | 1: S11 | O(n) | 3.40 us |
| X10 | 16/22 | 72.7% | 5 | 0 | O(n) | 13.93 us |
| X11 | 15/22 | 68.2% | 5 | 0 | O(n) | 7.01 us |
| X12 | 17/22 | 77.3% | 5 | 0 | O(n log n) | 3.70 us |

All seven SoftmaxFree candidates passed more static conditions than X05. This
does not establish predictive superiority because the conditions inspect
formula behavior without learning or semantic labels.

## Complementarity matrix

Rows are rescuers `i`; columns are failing candidates `j`. Each value is
`P(i passes | j fails)`. The denominator is the column candidate's failed
conditions, so values with only two or three failures have low raw support.

| i \\ j | X06 | X07 | X08 | X09 | X10 | X11 | X12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| X06 | 0.000 | 0.500 | 0.333 | 0.000 | 0.333 | 0.429 | 0.200 |
| X07 | 0.750 | 0.000 | 0.333 | 1.000 | 0.833 | 0.857 | 0.800 |
| X08 | 0.500 | 0.000 | 0.000 | 0.500 | 0.667 | 0.714 | 0.600 |
| X09 | 0.500 | 1.000 | 0.667 | 0.000 | 0.667 | 0.714 | 0.600 |
| X10 | 0.000 | 0.500 | 0.333 | 0.000 | 0.000 | 0.143 | 0.200 |
| X11 | 0.000 | 0.500 | 0.333 | 0.000 | 0.000 | 0.000 | 0.200 |
| X12 | 0.000 | 0.500 | 0.333 | 0.000 | 0.333 | 0.429 | 0.000 |

The strongest static relationship is X07/X09: each passes every condition the
other fails. The raw support is two failed conditions per column. It is a
useful finalist signal, not a population estimate.

## Strict unique rescues

- **X07 uniquely passes S15**, the positive-versus-negative conflict. It keeps
  both signs at approximately `+0.5/-0.5`.
- **X09 uniquely passes S11**, irrelevant-distractor injection. Its centered
  formula retains essentially all target mass as 240 low-score distractors are
  added.

X08's S15 negative-channel weight is `-0.249999999999975`, immediately below
the pre-registered absolute threshold of `0.25` because of denominator epsilon.
Its S15 failure therefore sits exactly at a numerical boundary. X07's strict
unique-rescue result is valid under the frozen rule, but it should not be
described as a large practical separation from X08.

X09 was evaluated as the registered SF12 centered-formula proxy. Its required
position-control adapter is still unimplemented, so this result does not verify
the complete X09 role or position neutrality.

## Role checks

- X07 supplies the expected signed-evidence behavior and the only strict S15
  rescue.
- X09 supplies the only S11 distractor rescue, although distractor resistance
  was originally assigned primarily to X12.
- X12 fails S11: top-quarter sparsity still admits many weak positive
  distractors as sequence length grows. Its role name remains a hypothesis.
- X10 retains its explicit far quota but fails position-relocation invariance,
  which is expected from a deliberately asymmetric 70/30 near/far budget.
- X11 has no strict unique rescue in these 22 conditions.
- X06, X08, X10, X11, and X12 each rescue five X05 failures, mostly scale and
  length/sparsity conditions, but those rescues are shared.

## Kill Rule

**No candidate is excluded.** None meets all five pre-registered conditions.
X12 has higher declared complexity and zero strict unique rescue, but its pass
rate exceeds X05 and its maximum error correlation is below 0.90. X10 and X11
are slower in this Python harness, but their declared complexity remains O(n),
so the frozen higher-complexity condition is false.

## Limits and next gate

S17 verifies the causal-prefix harness by excluding future positions before
normalization; it is not an end-to-end SRSM causality test. S22 verifies the
formula interface, not integration into a trained K41/Leray-Hopf block. Runtime
numbers are local Python/NumPy diagnostics and are not deployment benchmarks.

The static DOE supports prioritizing X07 and X09 for a small dynamic DOE. It
does not justify choosing the remaining two finalists after inspecting these
results without a separately frozen down-selection rule. X05 remains mandatory
in every dynamic comparison.

### D089 scope amendment

The later user-approved `DOE-X22-COMP` charter supersedes the proposed
four-finalist down-selection. Because the frozen Kill Rule excluded no
candidate, Stage 2 carries X05 plus all seven X06-X12 survivors. The raw
result, thresholds, and static interpretation above are unchanged. See
`DOE_X22_COMP_RESEARCH_CHARTER.md` and
`DOE_X22_COMP_STAGE1_DERIVED.json`.

## Reproducibility

- Pre-registration SHA256:
  `a24774c0ce66e37d2a5fb696dd8a9e5317c63c1a25de2c1ff6e4b365e66ac5cd`
- Runner SHA256:
  `ae9c6a58aee08c29324f518a6eb75a45208c0b4faa572ed994af2b016529b916`
- Result SHA256:
  `24039851ac447eabd736ed595163a2881f9df9f990128064e887173aed614a9d`
- Regression suite: 18/18 PASS.
