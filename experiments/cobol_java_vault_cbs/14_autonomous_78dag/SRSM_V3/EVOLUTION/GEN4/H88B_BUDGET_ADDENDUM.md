# H88b: budget addendum to the H88 card (dated 2026-11-08; FROZEN before any main run)

**Trigger.** The H88 speed trial gave `NOT_STARTED` (`5918770`, `GEN4/H88_NOT_STARTED.md`): per-run estimate 102.5 min > 80, and max RSS 1,405 MB > 1,400.

**Authority.** The owner delegated this kind of change on 2026-11-08: "この程度の判断は、推奨に任せる、自律的に判断してよい". This covers re-registering a changed card for an approved experiment, and compute moderately above 6 h. The recommendation taken is "same design, wider time and memory caps".

**This is a new registration.** The H88 card (`dd44629`) is not edited. Everything in it stays as frozen, except the two items below:
- seeds 6–9; D3; frozen SF2; H60 ON λ = 1.0; 24,000 updates; 2 threads; the H85 TG control;
- measures and TWO_LETTER;
- branches S1 / S2 / S3 / INVALID_ROUTE / INCOMPLETE and the claim limits.

| Item | H88 card | **H88b** |
|---|---|---|
| Total cap | 360 min from the trial start | **480 min from the start of the first main run**. The trial is not repeated; its measurement (102.5 min per run) is the basis |
| Per-run start condition | estimate ≤ 80 min | **measured estimate 102.5 min; the main runs start.** If a run overruns, the 480-min cap applies (`INCOMPLETE`, no branch) |
| RSS guard | `mt_subj.RSS_LIMIT_MB` = 1,400 | **1,800 MB**, set in memory by `ld_h88b.py` (`mt_subj.py` unchanged). 1 lane only, `ulimit -v` 6 GB, well inside the 7.8 GB shared WSL memory |
| H87 secondary measures | only if the estimate leaves room | **not run in H88b** (no room inside the cap). They may be run later as a separate inference-only step; they never change the branch |

**Expected compute.** 4 × (86 min training + 0.6 min fixed) + analysis about 62 min (4 × 15.5) ≈ 408 min, inside the 480-min cap.

**Disclosure.** The pre-registration speed estimate (about 72 min, from GEN3 timings) was low. This addendum is written after the trial timings and before any main-run result. No accuracy from the trial model was read.
