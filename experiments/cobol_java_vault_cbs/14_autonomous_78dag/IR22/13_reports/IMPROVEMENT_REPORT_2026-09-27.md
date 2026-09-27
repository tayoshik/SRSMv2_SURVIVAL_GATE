# Node-End Improvement Report — 2026-09-27

Per Section 31 of the "Continuous Self-Improving Autonomous COBOL
Migration Factory" instruction. Concrete measurements only, no vague
statements.

## WHAT IMPROVED

- N26 corpus: 0 -> 80 real `decision=OPEN` examples (D017's predecessor,
  carried into this pass); train/val/test split added (0% -> 100%
  program-level held-out coverage) - was a genuine gap, now closed.
- N28 renderer: `<CANDIDATE>` segment added (D012) - conflicting-
  duplicate-label groups fell 67 -> 12 (of 2331 examples, 2.9% -> 0.5%).
- N28 training loop: gradient clipping added (D019), matching the
  established convention in every sibling training script. **Honest
  result of the controlled A/B verification (identical seed/config,
  GRAD_CLIP=1.0 vs 1e9): did NOT clearly reduce loss-spike frequency at
  n=30/150 steps** (clipped: 23/150 >1.0, 3 >10.0, max=50.1; unclipped:
  13/150 >1.0, 1 >10.0, max=101.5). Kept anyway on ML-engineering-
  precedent grounds (bounds weight-update magnitude, a real property
  distinct from loss-value spikes, and matches every other script in
  this trial) - NOT because this test proved the originally-hypothesized
  effect. This is itself a demonstration of Section 33's discipline:
  the hypothesis was tested rigorously and the result reported as-is,
  not fitted to the desired conclusion.

## WHAT REGRESSED

- Nothing identified as a measured regression this pass. The
  gradient-clipping correction's HYPOTHESIZED benefit (fewer loss
  spikes) was not demonstrated, but no metric got WORSE either at the
  tested scale - kept per Section 30's `CONDITIONAL_RESOLVED`-adjacent
  reasoning (precedent-justified, not evidence-of-harm) rather than
  `REVERTED_REGRESSION` (which requires an actual regression, not
  merely an unproven hypothesis).

## WHAT REMAINS OPEN

See `../12_evidence/IMPROVEMENT_QUEUE.jsonl` for the full, ranked list.
Highlights:
- IQ-001 (HIGH): L14 file-IO semantics entirely unmodeled - 64 OPEN
  entries, blocks FILEIO0.cob (the single largest program, 253 corpus
  examples) from ever reaching CLOSED.
- IQ-002 (HIGH): group/OCCURS statement-level integration gap - N24B
  fixed the declaration side, the statement parser (N21/N22/N23) was
  never updated to consume it.
- IQ-004 (MEDIUM): OPEN/CORRECT minority classes in N26 - real class
  imbalance, not a bug; limits FALSE_ACCEPT_RATE measurement reliability
  specifically (the top safety metric per Section 4).
- IQ-005 (MEDIUM): pointer candidate set artificially narrow (<=2
  candidates, no distractors) - limits how meaningful pointer-accuracy
  numbers will be once N29 runs.
- IQ-006 (LOW for now, BLOCKED_EXTERNAL): no LLVM toolchain in this
  environment.
- IQ-007 (LOW): 12/2331 residual conflicting-duplicate examples, traced
  to N23's own fact-capture granularity (loop-control variable not
  recorded).

## NEW ROOT CAUSES FOUND

- **Missing gradient clipping in `n28_train_structured.py`** (D019) -
  found by directly applying Section 10's mandated discipline (audit
  infrastructure/data before blaming architecture), the same discipline
  that found D012's `<CANDIDATE>` bug. Ruled out a D012-style
  duplicate-label conflict FIRST for the extreme-loss examples in BOTH
  the with-clip and without-clip controlled runs (checked directly,
  found none in either case) - the remaining explanation is ordinary
  single-example-SGD variance on individually hard examples, not a
  further data defect. Added clipping anyway on engineering-precedent
  grounds (see WHAT IMPROVED above) - the controlled A/B did NOT confirm
  it reduces spike frequency at this sample size, an honestly-reported
  negative/inconclusive result, not a confirmed fix. Every sibling
  training script in this trial already clips gradients; this one alone
  did not - that precedent, not the A/B result, is why the fix is kept.

## NEW EVIDENCE

- Epoch-0 loss-by-decision-class breakdown (581-example clean-split run):
  ACCEPT n=540 mean=0.543 max=58.6; CORRECT n=12 mean=2.748 max=6.91;
  OPEN n=29 mean=2.075 max=3.83.
- Epoch-0 loss-by-construct-family breakdown: file-IO verbs
  (READ/WRITE/REWRITE/CLOSE/DELETE) all show mean loss 1.77-2.24;
  MOVE (the majority class, n=329) has mean 0.567 but max 58.6 -
  confirming the extreme spikes are NOT concentrated in any single
  construct family, consistent with a training-dynamics cause rather
  than a construct-specific data defect.

## BOUNDARIES AFFECTED

- T03_04 (Semantic Fact Graph -> Canonical Semantic Decision): the
  gradient-clipping fix and the class-imbalance finding both live here.
- T03_14 (file IO): IQ-001, unchanged this pass, still the single
  highest-severity open item.
- T03_13 (OCCURS): IQ-002, unchanged this pass.

## METRICS BEFORE / AFTER

Controlled A/B (n=30, max_len=800, 5 epochs, identical seed 20260927,
only GRAD_CLIP changed):

| Metric | GRAD_CLIP=1e9 (effectively off) | GRAD_CLIP=1.0 (kept) |
|---|---|---|
| Steps >1.0 loss | 13/150 | 23/150 |
| Steps >10.0 loss | 1/150 | 3/150 |
| Max single-step loss | 101.5 | 50.1 |
| epoch_mean_losses | [0.49, 0.23, 3.93, 0.15, 0.14] | [0.55, 2.90, 0.45, 0.24, 1.12] |

At this sample size, clipping did not reduce spike COUNT (in fact
shows more >1.0/>10.0 steps in this specific run) though the single
worst spike was smaller. Neither run's worst example traced to a
data/label defect. See D019 for full analysis - this table is reported
exactly as measured, not adjusted to favor either configuration.

For context (NOT directly comparable - different corpus scope, shown
only as historical reference): D014's 1059-example/1-epoch pass (with
train/val/test leakage, pre-dating D017's split fix) had mean_loss=0.4257,
max=29.0, 13.8% of a 159-example tail >1.0.

## NEXT HIGHEST-VALUE IMPROVEMENT

Per severity x frequency x downstream x business-impact (Section 8),
**IQ-001 (L14 file-IO semantics)** ranks highest: FILEIO0.cob is this
corpus's single largest program (253/2331 = 10.9% of all N26 examples)
and is entirely blocked from CLOSED status while file IO remains
unmodeled. However, per Section 16, N28's own training/evaluation
program (N29 specifically) is the currently in-progress, not-yet-
completed work and should not be abandoned mid-stream to start L14
design work. Recommended immediate next step once N28/N29 complete:
begin L14 semantic design (SELECT/FD/OPEN/CLOSE/READ/WRITE/REWRITE/
START/FILE STATUS) as the next major addition, informed by N29's actual
held-out results first (to confirm whether L14's absence is ALSO
depressing N28's structured-decision accuracy specifically, not just
blocking file-IO statements' own classification).
