# DOE-22LEVEL — generator invalidated before run (2026-10-31, owner decision; append-only)

**Status:** **DESIGN_FROZEN_BUT_GENERATOR_INVALIDATED_BEFORE_RUN** (`GENERATOR_INVALIDATED_BEFORE_RUN`).

**Reason.**
- The planned generator is the DOE-L lineage (N2 + N2.1) plus continuous placement.
- It inherits:
  - the E1G1 `??s` twin pair shortcut (W27);
  - the YES / NO verb-count shortcut (W28).
- Its audit plan A3 is multiset-based and would not detect either.
- Source: `EVOLUTION/BENCH_GATE/CROSS_GENERATOR_SHORTCUT_AUDIT_REPORT.md` §4.

**Preserved historically, unchanged:**
- the frozen configuration (`c1b2f17`): 22 distance levels, 6 seeds, 224 pairs, MES 0.05, ≥ 4 / 6, both comparators, joint power 0.794;
- `PREREGISTRATION_DRAFT.md`, `GENERATOR_AUDIT_PLAN.md`, the power simulations.

**This design must not be run with the current generator lineage.** A clean version needs all of:
- a **new experiment ID / amendment lineage**;
- an explicit generator change;
- a re-freeze.

**Minimum generator corrections** (owner-approved direction):
- **Pair shortcut:** in E1G1, the structure around M must not reveal present / missing. Present / missing must not be predictable from any single bigram or trigram.
- **Training-label counts:** the verb histogram per distance band must match across YES / NO / OPEN.
- **Label-conditioned invariants and audits over:** unigrams, bigrams, selected trigrams, verb counts, class-specific verb counts, local-window counts and distance-band counts.

**Order (owner).** LD-MT → clean learnability regime → DOE-L-CLEAN → cross-architecture learnability → clean 22-level DOE. The 22-level design is not rebuilt now.
