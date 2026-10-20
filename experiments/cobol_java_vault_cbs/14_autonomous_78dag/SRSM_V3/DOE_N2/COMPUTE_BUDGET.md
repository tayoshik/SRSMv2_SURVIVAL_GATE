# DOE-N2 — Compute Budget (DRAFT)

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

**Evaluation:**
- Per arm × seed: TEST 9,600 + 2,400 twins = 12,000 items, and HOLDOUT the same. Total 24,000 items.
- SF2: 24,000 × 2.9 s ≈ 19 h per seed → 58 h.
- T_GLOBAL, T_GLOBAL_PM: about 3.7 h per seed each → 22 h.
- T_LOCAL: 3.7 h.
- **Evaluation total ≈ 84 job-hours.** These are 1-thread jobs, run in up to 3 extra lanes beside training.

## 3. Schedule (two 8-thread training lanes plus 1-thread evaluation lanes)

| Lane | Sequence | Wall-clock |
|---|---|---|
| L1 | SF2 s1 → SF2 s2 → SF2 s3 | ≈ 150 h (critical path) |
| L2 | T_GLOBAL s1 → PM s1 → T_GLOBAL s2 → PM s2 → T_GLOBAL s3 → PM s3 → T_LOCAL | ≈ 140 h |
| E1–E3 | each arm × seed evaluated as soon as its training ends | overlaps; the last SF2 evaluation adds about 19 h |

**N2-A wall-clock ≈ 7 days** (range 5.5–9.5 days, depending on epoch counts). Then the TEST analysis, the sealed-HOLDOUT analysis, and the hostile review: under 1 day, zero-compute.

**Before training:** generator plus audit implementation and data generation, about 0.5 day, no model compute.

## 4. N2-B (conditional)

- TG+M1 × 3 seeds: about 20 job-hours each, so ≈ 1.3 days on 2 lanes.
- Evaluation: 3 × 3.7 h.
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

## 6. Options to reduce cost (owner decision, before data)

| Option | Saving | Cost to inference |
|---|---|---|
| Drop twins (secondary only) | about 20% of evaluation (≈ 17 h) | loses content-following secondary |
| T_LOCAL already at 1 seed | — | — |
| 96 instead of 120 items per cell | about 20% of evaluation | item SE +12%; the primary is seed-limited anyway (SAP §9) |
| Run SF2 training alone (8 threads) while the others queue | SF2 about 30% faster per epoch | longer total wall-clock |

**The dominant cost is SF2 training: ≈ 52% of training job-hours, ≈ 40% of all job-hours.** No option changes it, short of an efficient SF2 kernel. That kernel is not allowed in N2: it is not the frozen SF2.
