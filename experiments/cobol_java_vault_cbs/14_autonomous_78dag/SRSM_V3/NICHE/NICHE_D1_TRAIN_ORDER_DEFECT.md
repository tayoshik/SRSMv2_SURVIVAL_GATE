# NICHE-D1 — 2026-10-08 — Stage A training-order defect: STOP, fix, clean rerun

## Defect

`niche_tasks.py` (Stage A prereg `e734326`, data `017691a`) wrote the **train** split in generator order. Labels alternated in blocks of 8 (N02) or 5 (N03, N06), e.g. `AAAAAAAACCCCCCCC…`. The frozen protocol is the DOE-3R training procedure, whose smoke set is **shuffled** (`doe3r_frozen_runner.smoke_and_vocab`: `random.Random(SEED).shuffle(train)`). With batch-1 training, label-blocked order makes a model chase the current block's label.

## How it was found

The first three completed runs (N02 × T_LOCAL / T_GLOBAL / S\*) were all at chance on the trivial d = 0 level, whose input is just `FLAG=OK;` or `FLAG=NO;`. Accuracy was 0.49–0.51, with near-constant predictions. Their only above-chance cells were HARD distractor levels: 0.71–0.82 for T_GLOBAL and S\*. Those are consistent with an "opposite of the majority FLAG-like value" shortcut, not with reading the decisive line.

## Action

1. **STOP.** The running sequence was stopped during N03 / T_LOCAL training. No N03 or N06 result exists.
2. **Preserve.** The three N02 results, the partial log and the run log are moved unchanged to `RESULTS_INVALID_D1/` (checkpoints stay untracked). They are **invalid** and are excluded from all Stage A analysis.
3. **Fix (implementation only).** The train split is shuffled after generation with `random.Random("NICHE-STAGEA-<task>-train-order")`. The test splits are byte-identical to `017691a`, which the manifest shows.
4. **Unchanged:** no task, factor, level, metric, threshold, arm or criterion changed. **Specifically, the frozen learnability rule was not altered** after seeing this, although the rule ("any arm ≥ 0.70 at any level") would not by itself have flagged N02 as unlearned. That weakness is recorded for the hostile review and is not repaired post hoc.
5. **Clean rerun.** All 9 (task, arm) pairs are rerun from scratch.
