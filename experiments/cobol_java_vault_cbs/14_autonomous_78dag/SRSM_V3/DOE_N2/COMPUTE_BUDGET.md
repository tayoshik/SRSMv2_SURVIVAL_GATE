# DOE-N2 — Compute Budget (FINALIZED, pre-training)

**Machine:** the current workstation (24 logical CPUs, WSL2). No training is started by this draft.

**Basis.** All rates below were measured in DOE-N1 stage 2 and hostile review B on the same machine, at the same input length (1443 positions) and N_TRAIN (8192). The protocol is unchanged: patience 3, cap 12, so 4–12 epochs.

## 1. Measured rates

| Arm | Seconds / epoch, 8 threads, 2 training jobs concurrent | Seconds / epoch, alone | Epochs observed in N1 / B | Eval latency per item (1 thread, contended) |
|---|---|---|---|---|
| SF2 | 21,800–24,400 | ≈ 17,000 | 7, 9 | 2.7–3.0 s |
| T_GLOBAL | 7,500–10,000 | 4,900 (12 threads) | 9, 8 | 0.54–0.56 s |
| T_GLOBAL_PM | ≈ 8,000–10,000 (est.) | 5,100–5,800 (12 threads) | 9 | 0.29–0.55 s |
| T_LOCAL | ≈ 6,900 | — | 10 | 0.57 s |

## 2. N2-A workload

**Training:** 3 seeds × {SF2, T_GLOBAL, T_GLOBAL_PM} + 1 seed T_LOCAL (diagnostic) = **10 trainings**.

| Arm × seeds | Job-hours each (central; range) | Total |
|---|---|---|
| SF2 × 3 | 50 (30–75) | 150 h |
| T_GLOBAL × 3 | 20 (12–30) | 60 h |
| T_GLOBAL_PM × 3 | 20 (12–30) | 60 h |
| T_LOCAL × 1 | 19 (12–25) | 19 h |
| **Training total** | | **≈ 290 job-hours** |

**Evaluation (finalised design).**
- Per arm × seed: TEST 38,400 items (240 latent twin pairs × 80 cells) + sealed FAM5 19,200 = **57,600 items**.
- Per-seed job-hours:
  - SF2: 57,600 × 2.9 s ≈ **46 h**, so 139 h for 3 seeds;
  - T_GLOBAL and T_GLOBAL_PM: 57,600 × 0.55 s ≈ 8.8 h each, so 53 h for 6 runs;
  - T_LOCAL: 8.8 h.
- **Evaluation total ≈ 200 job-hours.** These are 1-thread jobs. Each checkpoint's evaluation is **sharded into 4 deterministic item shards** run in parallel and merged. Batch-1 per-item scoring is identical whether sharded or not, so sharding changes wall-clock only. An SF2 checkpoint is then evaluated in ≈ 12 h of wall-clock.

## 3. Schedule (two 8-thread training lanes plus four 1-thread evaluation lanes ≈ 20 of 24 logical CPUs)

| Lane | Sequence | Wall-clock |
|---|---|---|
| L1 | SF2 s1 → SF2 s2 → SF2 s3 | ≈ 150 h (critical path) |
| L2 | T_GLOBAL s1 → PM s1 → T_GLOBAL s2 → PM s2 → T_GLOBAL s3 → PM s3 → T_LOCAL | ≈ 140 h |
| E | sharded TEST evaluation of each checkpoint as soon as its training ends. At most **2** concurrent evaluation workers while any training runs, **6** after (WSL memory 7.6 GiB: SF2 training ≈ 2.6 GB, other training ≤ 1.5 GB, SF2 evaluation ≈ 0.85 GB per worker) | overlaps; the last SF2 TEST evaluation adds ≈ 8 h |
| FAM5 | after the primary freeze only: 6 workers, all arms (≈ 66 job-hours) | ≈ 11 h |

**N2-A wall-clock ≈ 7–7.5 days** (TEST phase ≈ 6.6 days + FAM5 phase ≈ 0.5 day) (range 6–10 days, depending on epoch counts and on contention from the evaluation lanes). Then the TEST analysis, the FAM5 unsealing, and the hostile review: under 1 day, zero-compute.

**Before training (not compute-heavy):**
- the N2 runner (`doe_n2_run.py`: the N1 runner unchanged in protocol, plus sharded evaluation and FAM5 score sealing);
- the analysis script (`doe_n2_analyze.py`) and its fixture tests;
- the TG+M1 arm addition (needed only for N2-B).

All are written and committed before the first training job.

## 4. N2-B (conditional)

- TG+M1 × 3 seeds: about 20 job-hours each, so ≈ 1.3 days on 2 lanes.
- Evaluation: 3 × 8.8 h (sharded).
- **≈ 1.5 days.** It reuses the N2-A T_GLOBAL and SF2 checkpoints.

## 5. Budget authority

- Constitution §28 allows at most 2 expensive trainings per research cycle without the owner. N2-A has 10, and N2-B 3.
- **N2-A requires explicit owner authorisation of about 7 days of exclusive machine use**, plus N2-B (about 1.5 days) if N2-A confirms.
- **Risk controls:**
  - all jobs detached (setsid / nohup);
  - fail-closed gates;
  - Windows Update paused for the run;
  - one WSL window kept open;
  - a checkpoint after every training job (a restart loses at most one job).

## 6. Options to reduce cost (owner decision; the defaults above follow the owner's items 8–9)

| Option | Saving | Cost to inference |
|---|---|---|
| 120 instead of 240 latent pairs per TEST cell | about 33% of evaluation (≈ 65 h of job time) | item SE +41%; the primary is mostly seed-limited |
| FAM5 on the 48 far cells only (R_far + FFD) instead of all 80 | about 13% of evaluation | FAM5 secondaries outside the far region are lost |
| Reinstate the same-family HOLDOUT | adds ≈ 1.6 days of SF2 evaluation | — |

**The dominant costs are SF2 training (≈ 150 h) and SF2 evaluation (≈ 139 h), together ≈ 59% of ≈ 490 job-hours.** No option changes them, short of an efficient SF2 kernel. That kernel is not allowed in N2: it is not the frozen SF2.
