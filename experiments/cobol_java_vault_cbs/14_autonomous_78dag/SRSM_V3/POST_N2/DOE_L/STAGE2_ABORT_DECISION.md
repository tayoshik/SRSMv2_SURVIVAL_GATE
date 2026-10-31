# DOE-L Stage 2 — abort decision (owner decision 2026-10-31; committed BEFORE the processes are stopped)

**Status:** `DOE_L_STAGE2_ABORTED_GENERATOR_CONTAMINATION`

**Basis.**
- `GENERATOR_CONTAMINATION_RECORD.md` and `EVOLUTION/BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md` (`110b068`).
- **E1G1 pair shortcut:** a single bigram gives far pair-AUC ≈ 0.604. The MARGINALLY_LEARNABLE bar is L1 ≥ 0.60, so the shortcut alone reaches the primary threshold.
- **YES / NO training-label count shortcut:** AUC ≈ 0.71 (near ≈ 0.83). It can contaminate the optimisation itself. So the non-E1G1 evaluation cells cannot be rescued as clean evidence either.

**Decision (owner):**
1. Stage 2 ends. **No confirmatory verdict** is produced. COMMON_PROTOCOL_FOUND, the rescue and the branch are not evaluated.
2. The scientific metrics were **not opened** before this decision. They stay unopened until the abort / freeze artifacts are committed.
   - If they are ever opened, it is only as **CONTAMINATED_DIAGNOSTIC_ONLY**, under the header "THIS RUN IS GENERATOR-CONTAMINATED AND CANNOT SUPPORT LEARNABILITY OR ARCHITECTURE CLAIMS".
   - They are never used for threshold tuning.
3. Running processes are stopped gracefully. Every checkpoint, output and log is kept, and a hash manifest is saved after the processes exit (`STAGE2_ABORT_MANIFEST.json`).
4. **"L1 excluding E1G1"** may only ever be computed as EXPLORATORY_POST_HOC_CONTAMINATION_SENSITIVITY. It is never used for COMMON_PROTOCOL_FOUND, a DOE-L PASS, the 22-level entry gate or any SF2 / T_GLOBAL comparison.
5. DOE-L is **not** continued with a fixed generator. A clean redesign is a **new experiment ID** (DOE-L-CLEAN) with a new preregistration. Old thresholds are not inherited automatically. It is designed after LD-MT.

**Integrity note.** The contamination was identified before any scientific metric was opened.

**Interpretation.** DOE-L Stage 2 cannot support its intended learnability claim. A pair-level bigram shortcut alone reaches the marginal learnability threshold, and additional label-count shortcuts may contaminate training dynamics.
