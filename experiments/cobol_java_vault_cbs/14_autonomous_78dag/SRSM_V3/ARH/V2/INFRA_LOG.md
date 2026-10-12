# ARH Stage A v2 — infrastructure log

- **2026-10-09 ~22:3x UTC.** The host session ended and WSL restarted; all lanes exited with code 4.
  - **Completed and kept:** E06 S_STAR / T_LOCAL / T_GLOBAL; E02 T_LOCAL (train + eval).
  - **Interrupted and rerun from scratch under the identical rule (never scored):** E02 S_STAR, E02 T_GLOBAL. Their partial logs are overwritten by the rerun.
  - **On relaunch:** lanes skip completed pairs. OMP_NUM_THREADS = 8 per lane (3 concurrent lanes on 24 cores). Threads affect speed only; the per-run thread count is recorded in train_meta.
