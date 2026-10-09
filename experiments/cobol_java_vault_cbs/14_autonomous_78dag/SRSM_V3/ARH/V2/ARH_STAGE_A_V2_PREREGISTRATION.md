# ARH Stage A v2 — Preregistration (convergence control + E04 shortcut removal)

**Owner decision (2026-10-10):** ARH Stage A v1 is preserved unchanged (`b231c29`; all v1 files in `SRSM_V3/ARH/` stay untouched). Stage A v2 is a **new** preregistration, executed autonomously. **Stage B does not start before v2 results exist.**

**Status when committed:** the v2 corpus has not been generated and no v2 model has been trained. Dry runs exist only for the generator, the audit and the runner smoke test.

**Program context (owner framing):** this is the *final value-determination phase*.
1. Complete v2 cleanly.
2. Search narrowly for regimes where SRSM beats **full-attention** T_global.
3. If no such regime appears, freeze independent SRSM and pivot to transplanting its mechanisms (renewal, signed evidence, dual channel, semantic salience) into a Transformer.

## Changes from v1 (all decided before any v2 data or model exists)

| Change | Reason (v1 evidence) | v2 rule |
|---|---|---|
| **Convergence control** | v1's fixed 5-epoch budget left many (task, arm) pairs unlearned; differences measured learning speed, not capability | The validation set is 10% of the train split (sha256(unit) % 10 == 0, unit = E04 set or scenario). After each epoch, 3-way validation accuracy is measured; the best epoch is kept (ties → earlier); training stops after **3** epochs without improvement or at **12** epochs. The rule is **identical for every arm**. The test split is evaluated once with the best weights (`arh_run_v2.py`). |
| **E04 shortcut removal** | All v1 arms answered E04 from sequence length (BETRAYAL 8 characters vs HELP / WALK 4) | The history words are **BETRAYAL / SHOPPING / COMMUTED, all 8 characters**, so every rendering of a set has identical length. Labels are YES / NO / NO for ANGER ≥ 2. |
| **Audit strengthened** | The v1 audit could not see within-set length cues | New BLOCK checks: (7) an exact-length lookup classifier must not beat the majority by more than 0.10; (8) every E04 set must have identical length. Applying check 8 to the v1 data flags 428 of 428 sets, so it would have blocked v1. |
| **Fresh data** | the v1 test splits have been seen | Seeds `ARH-STAGEA-V2-<task>-<split>` and train order `ARH-STAGEA-V2-<task>-train-order`. |
| **Execution** | wall-clock | Two concurrent lanes. Lane A: S_STAR over all tasks. Lane B: T_LOCAL and T_GLOBAL over all tasks, then SF2 heaviest-first, so that E09 S_STAR and E09 SF2 are not scheduled together (peak RSS about 3.1 GB each; WSL limit 7.8 GB). |
| **Cost measurement** | concurrent load perturbs latency | Latency from the concurrent runs is not used. After all runs, `arh_latency_v2.py` re-measures latency **sequentially**: best checkpoints, 1 thread, 50 test items after 5 warm-up items. |

## Unchanged from v1 (frozen)

- **Model:** the state model, transition rules, and the YES / NO / INSUFFICIENT_EVIDENCE mapping.
- **Tasks and levels:** E01, E02, E04, E05, E06, E09; MAX_LEN 1500, with the same BLOCKED levels.
- **Split:** identity-pool split (train A–M, test N–Z).
- **Arms:** S_STAR (frozen SRSM), **SF2 v1** (`dd5e6bd`, sha `d4a44e12…`), T_LOCAL, T_GLOBAL. Optimizer settings are those of NICHE-D2 (lr 1e-4, wd 0, betas (0.9, 0.95), GRAD_CLIP 1.0), with seed 20261008.
- **Units, metrics, comparisons and labels:**
  - comparisons Q1, Q2, Q1-SF2, Q2-SF2;
  - strong level = Δ ≥ 0.10 and bootstrap 95% CI lower bound > 0, with B 10000 and seed 20261008;
  - labels PROMISING / PROMISING_WITH_TRADEOFF / REVERSE / NO_DIFFERENCE_DETECTED / NEUTRAL / UNINFORMATIVE;
  - the scenario-family gate and renewal / reachability strata;
  - patterns A–D and the overall classification.
- **Analyzer:** the **unchanged** v1 analyzer `../arh_analyze.py`, run once on `V2/RESULTS`.
- **Hostile review:** mandatory. It includes the v1 probe battery: length-swap (E04), content-swap (E06 and the far levels of any PROMISING task) and identity-pool probes. **Parameter-matched T_global** is required before any SF2 > T_global claim is promoted.
- **Stage B promotion rule:** unchanged. A reasoning claim requires Q2 against T_global.

## Reporting

`V2/ARH_STAGE_A_V2_FINAL_REPORT.md` follows the same 25 sections, with the v1-versus-v2 changes stated explicitly, plus plots in `V2/PLOTS/`.

## Stopping

- **Hard stops:** non-finite values, OOM, an audit BLOCK, provenance failure.
- **Infrastructure failures:** rerun under the same rule; never scored.
- **No changes after results exist:** the stopping rule, metrics, thresholds, arms and task meaning stay fixed. Any change requires a new version.
