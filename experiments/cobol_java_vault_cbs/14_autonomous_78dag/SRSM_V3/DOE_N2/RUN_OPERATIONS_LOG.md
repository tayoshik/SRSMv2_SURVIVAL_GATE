# DOE-N2-A — Operations log (non-scientific changes only; owner rule: logging / monitoring / crash recovery, all recorded)

## O1 (2026-10-20 13:04Z) — memory-aware evaluation concurrency (`run_n2a.sh` → `run_n2a_v2.sh`)

**Observed.** Just after launch: SF2 training RSS 2.9 GB. The DOE-N1 metas show peaks of 3.4–3.5 GB for SF2 training, 1.35 GB for T_GLOBAL / T_GLOBAL_PM training, and 0.84 GB per SF2 evaluation worker. The WSL total is 7.8 GB.

**Risk.** With `run_n2a.sh`, the worst case is about 7.7 GB plus OS: SF2 training + T_GLOBAL / PM training + 2 SF2 evaluation workers, about 2 days into the run. That means swap thrash or an OOM kill.

**Change.** `run_n2a_v2.sh` is identical to `run_n2a.sh` except for the evaluation start condition. A further evaluation worker starts only if MemAvailable ≥ 2000 MB (one worker can always run), still at most 2 while any training runs and 6 after.

**Not changed:** models, seeds, data, training protocol, evaluation computation, metrics, thresholds, order.

**Handling of the first launch.**
- `run_n2a.sh` was started 13:01:04Z and stopped by the owner minutes later, before any epoch completed.
- Its partial files (empty epoch logs and `.out` files) are overwritten by the v2 launch.
- No result existed.
- **Executed:** the first run's session (SID 1226429) was stopped at about 13:04Z with no epoch logged. `run_n2a_v2.sh` started 13:04:31Z; its epoch logs were recreated at 13:04:45Z. No error output.

## E1 (2026-10-21 ~22:48Z) — exposure: one training-validation summary seen

**What was seen.** While grepping the `RESULTS/out/*.out` files for errors (pattern included "stop"), the T_GLOBAL_s20262001 training summary line was displayed: `epochs_run 4, best_epoch 0, best_val_acc 0.5013, stopped early`. This is the internal training-validation split (774 items, majority INSUFFICIENT_EVIDENCE = 388/774 = 0.5013), not TEST, not FAM5, and not a comparison.

**Diagnosis (no code change).**
- The training targets are correct: `decision` matches `label` exactly, with the same structure as N1.
- So this is not a target bug. T_GLOBAL seed 1 stayed at the majority rate (a constant-class collapse) on the corrected task.

**Consequences under the frozen rules.**
- Nothing is changed: no seed, threshold, metric, cell or hyperparameter.
- If comparators collapse to ≥ 90% one class on TEST, C-S0 gives BLOCKED_INVALID regardless of SF2.
- Owner informed for a continue / abort decision. Later monitoring prints epoch counts and elapsed time only (no `.out` grep).

## O2 (2026-10-21) — owner decision after E1: continue unchanged; display quarantine; irreversible-BLOCKED detector

**Decision.** DOE-N2-A continues unchanged:
- every seed of SF2 / T_GLOBAL / T_GLOBAL_PM runs as scheduled, plus T_LOCAL 1 seed;
- no new early-stopping rule;
- E1 is kept but is never a reason for a configuration change;
- existing logs are not edited or deleted.

**Stopping.** Only by the C-S0 clauses frozen in `bb0b82e`. Remaining computation may be stopped only when the final classification is **logically fixed** to BLOCKED_INVALID by an already-failed clause. `n2a_c0_gate.py` checks this mechanically (K1 audit READY, K2 checkpoint hashes, K3 T_LOCAL AUC_far ≤ 0.55, K4 no arm × seed ≥ 90% one class on TEST; frozen definitions imported from `doe_n2_analyze`).
- When a clause has failed, the detector writes `RESULTS/C0_IRREVERSIBLE_BLOCK.json` with the clause and the arm.
- Measured values go only to `RESULTS/quarantine/` (not displayed).
- Fixture-tested: normal → PASS; constant-class arm → K4; T_LOCAL leak → K3.

**Human monitoring.** `n2a_status.sh` shows only:
- process alive / dead;
- epoch index completed;
- elapsed time;
- checkpoint created;
- exit codes;
- OOM or exception (file names only);
- memory.

Accuracy, loss, prediction distribution and model comparison are quarantined until the preregistered analysis stage.

## B1 (2026-10-23 22:09Z) — frozen stopping condition met: final state logically fixed to BLOCKED_INVALID

**Detector run.** `n2a_c0_gate.py` was run on the existing artifacts. At that time 6 of 10 TEST score files were merged: SF2_s20262001, T_GLOBAL_s20262001–3, T_GLOBAL_PM_s20262001–2.

**Result.** Clause **K4** (SAP §3 C-S0 / §7, `bb0b82e`: "any arm with a constant output, ≥ 90% one class") **failed for all six**. `doe_n2_analyze.final_state` returns BLOCKED_INVALID whenever C-S0 is false, so remaining computation cannot change the outcome.

**Records.**
- `RESULTS/C0_IRREVERSIBLE_BLOCK.json`: clause and arm-seeds, no values.
- `RESULTS/C0_BLOCK_INPUT_HASHES.txt`: sha256 of the inputs.
- Measured values stay in `RESULTS/quarantine/C0_GATE_DETAIL.json`, not displayed.

**No scientific value has been read for this decision**, beyond the binary clause outcome.

**Per owner rule O2:**
- remaining computation may be stopped;
- FAM5 has never been evaluated, so no FAM5 prediction exists;
- the R1 learnability report follows.

## O3 (2026-10-24) — owner decision after B1: run to completion (option B)

**Decision.** The run continues unchanged to completion (SF2_s20262003 training and every remaining TEST evaluation), **solely to complete the R1 learnability report**. The final state stays BLOCKED_INVALID (fixed by B1).

**Not run:**
- `run_n2a_fam5.sh`: FAM5 stays sealed and unevaluated, preserved as a clean external holdout for a future experiment;
- no other change.

**When the launcher's automatic primary analysis has run:**
1. commit `PRIMARY_RESULTS.json` as is;
2. record FINAL_STATE = BLOCKED_INVALID from C-S0, which is independent of C-S3 by `final_state()`;
3. open the quarantine for the R1 report and the N2-A final report.
