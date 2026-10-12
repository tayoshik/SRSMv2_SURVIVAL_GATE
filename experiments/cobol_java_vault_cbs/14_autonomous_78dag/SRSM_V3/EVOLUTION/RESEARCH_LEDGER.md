# Research Ledger (Autonomous Research Constitution §21)

**Governing documents, in order:**
1. Autonomous Research Constitution (2026-10-12);
2. SRSM Evolution Lab prompt;
3. Final Niche Advantage DOE Program (DOE-N1 / N2).

**Level-3 changes need the owner:** hypotheses, oracle, metrics or thresholds after observation, test-set meaning, S\* / SF2 semantics, deleting results, or git gc / prune.

**Status values:** OPEN / BLOCKED / PROMISING / CONTRADICTED / CLOSED. Closed results are never removed.

| Node | Question | Hypothesis | Input evidence | Experiment | Result | Interpretation | Status | Next action |
|---|---|---|---|---|---|---|---|---|
| RL-001 | Does S\* have a niche over Transformers? | — | H-DOM22 R2: nS 0 / nT 2 / nI 14 / nB 6 | H-DOM22 | no S\* win | historical; not reinterpreted | CLOSED | — |
| RL-002 | Does SRSM integrate affective state better? | ARH | ARH v1 | ARH Stage A v1 | MIXED: SF2 has far access (E06 100% content-following, = T_global), no Q2 win | access, not reasoning | CLOSED | v2 |
| RL-003 | Same, with convergence control and no E04 shortcut | ARH | v1 confounds | ARH Stage A v2 (`3e2e14c`, `fd4b2c2`, report `2b8f963`) | MIXED: no Q2; SF2 = T_global access on E04 / E06 (content-following 1.00 / 0.99); E05 PROMISING only at d = 0; SF2 fails to learn E01 / E02 / E09; SF2 2.3–5.4× T_global latency | access, not reasoning; no Stage B candidate | CLOSED | — |
| RL-004 | Where does SF2 separate from T_global? | prior regime A B C D E high (cell N1-15) | ARH, NICHE | DOE-N1 (`6fc91ac`) | not started (waits for ARH v2 and an S\* timing) | — | BLOCKED (compute) | uncontended timing → train 4 arms |
| RL-005 | Is any SRSM mechanism transferable to T_global? | M1–M4 transplant | SF2 mechanisms | DOE-N2 mechanism arms | arms being built | — | OPEN | implement + micro-test + preregister the design |
| RL-006 | Can SF2's sparse access be cheap? | H01 streaming | W04 (SF2 dense O(T²)) | CAND-001 equivalence + cost crossover (attention module, 1 thread) | equivalent (2.4e-7); crossover vs T_global at T* = 4096; at 8192 3.7× faster, 0.44× memory | the cost niche exists only from ~4096 positions; all current tasks are ≤ 1500 | PROMISING (cost) | long-context capability test, proposed at the synthesis review |
| RL-007 | Do gen-1 mechanisms activate and help? | H03, H05, H04 | W07, W08, W09 | EV discovery gen 1 (patience 3, cap 10) | SF2 showed no improvement after its first epoch (best epoch 0 = after 1 training epoch; val 0.46); T_global 0.56 | budget too short: **UNRESOLVED** (W15) | CLOSED (uninformative) | gen-1b |
| RL-008 | Same, under an adequate budget | H03, H05, H04 | gen-1 curves | EV discovery gen 1b (min 8 epochs, cap 20, fresh EV_PROMO2) | running | — | OPEN | probes + ablations → promote / reject |
| RL-009 | Is the DOE-N1 task learnable at all by these models? | the all-factor mixture is too hard to learn without a curriculum | EV gen-1b at 363 positions (same generator logic): T_global val 0.56, far content-following 0.09; SF2 val 0.46, fits train but not validation (W15) | learnability pilot: T_global, 363 positions, one-factor-at-a-time curriculum, same total examples (after the gen-1b candidates) | pending | if T_global learns far evidence → propose a DOE-N1 *training* amendment (pre-observation; test / oracle / factors / metrics unchanged) to the owner; if not → §42 feasibility escalation | OPEN (risk to RL-004) | pilot |

**Correction (2026-10-12).** "Best epoch 0" means the weights *after the first training epoch*: validation is measured after each epoch. It does not mean the initial weights. Earlier messages and the `ev_run.py` gen-1b comment said "initial weights". The comment is left unchanged so that the recorded runner sha256 of the gen-1b runs stays valid. The conclusions are unchanged: SF2 shows no improvement after epoch 0 on EV dev, ARH E09 and ARH E01, while on ARH E04 it reached 1.00 within its first epoch. The collapse is a state reached during the first epoch.
