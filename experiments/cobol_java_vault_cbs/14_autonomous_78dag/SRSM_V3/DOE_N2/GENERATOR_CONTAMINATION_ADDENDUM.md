# DOE-N2 — generator contamination addendum (2026-10-31; append-only)

**The historical verdict BLOCKED_INVALID is unchanged.**

**Additional interpretation:** **GENERATOR_SHORTCUT_CONTAMINATION.** Data-only audit `49a8787`; report `EVOLUTION/BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md`.

**Twin pair shortcut:**
- in E1G1 the missing twin shows `??s`;
- far pair-AUC on fresh N2-generator twins: BIN_LR_BIGRAM 0.612 [0.591, 0.633]; BIN_LR_ALL 0.621.

**YES / NO training-label count shortcut:**
- zone-count 0.716; TREE5 0.746;
- 0.748 on the actual `N2_train.jsonl`.

**What was and was not done:**
- N2 TEST was not read.
- FAM5 was neither read nor generated, and stays sealed.
- No re-analysis of N2 and no SF2 / T_GLOBAL win / loss statement will be made. No further N2 / FAM5 evaluation is needed (owner).
