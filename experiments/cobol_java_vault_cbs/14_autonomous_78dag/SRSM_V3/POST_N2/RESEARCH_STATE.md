# POST_N2 — research state (opened 2026-10-24)

**Scientific status (unchanged; nothing below rewrites it):**
- **DOE-N1:** frozen historical result preserved; scientific interpretation **CONFOUNDED / SHORTCUT_CONTAMINATED** (`DOE_N1/HOSTILE_B/QCOUNT_ADDENDUM.md`).
- **DOE-N2-A:** **BLOCKED_INVALID**. It was logically fixed by frozen clause C-S0 / K4 on 2026-10-23 22:09Z (`88541f9`). The run completed and was frozen 2026-10-26 (`12c5757`, final report `7032d2f`): R1 = all 10 arm-seeds collapse, no exploratory signal. FAM5 is sealed and has never been evaluated.
- **Current claim: NO confirmed SF2 superiority over Transformer.** The public `sf2-attention` repository makes no performance claim and is not used for one.

**Program (owner, 2026-10-24): Learnability → Capability → Efficiency.** Three separate questions, never mixed in one experiment:

| Question | Experiment | Entry condition |
|---|---|---|
| Q1 LEARNABILITY: can the shortcut-free task be learned reliably? | DOE-L (`DOE_L/`) | preparation now; training only after the N2-A final freeze |
| Q2 CAPABILITY: once all primary architectures learn it, does SF2 beat full attention? | DOE-C (`DOE_C/`) | SF2, T_GLOBAL and T_GLOBAL_PM all LEARNABLE in DOE-L |
| Q3 EFFICIENCY: at long context, does an efficient SF2 have a latency / memory advantage? | DOE-E (`DOE_E/`) | independent; SF2_EFFICIENT must pass the equivalence gate first |
| Mechanism attribution | DOE-M (`DOE_M/`) | DOE-C confirms, or a strong diagnostic mechanism effect |

**Order:**
1. finish N2-A R1;
2. DOE-L preregistration;
3. DOE-L screening (T_GLOBAL sentinel);
4. DOE-L cross-architecture validation;
5. capability branch decision;
6. DOE-E;
7. DOE-C only if learnability passes;
8. DOE-M only if triggered.

**Integrity rules:**
- no threshold change after results;
- TEST and FAM5 are never used for protocol selection;
- FAM5 stays closed during DOE-L;
- no silent seed drops;
- no post-hoc budget increase for one model;
- BLOCKED is never reinterpreted as a win;
- negative evidence is never deleted.
