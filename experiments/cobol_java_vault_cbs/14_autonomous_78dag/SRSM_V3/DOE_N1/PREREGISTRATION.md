# DOE-N1 — Special-Regime Screening Experiment · Preregistration

**Status when committed:**
- the generator, audit (READY), runner and analysis code exist;
- no DOE-N1 model has been trained or evaluated (smoke tests used 20 train and 3 test items in a scratch directory; their outputs are not data);
- DOE-N1 is **exploratory, 1 training seed**, so its results can never be called confirmed wins.

**Historical baseline (unchanged, not reinterpreted):**
- H-DOM22: SRSM_WIN 0, TRANSFORMER_WIN 2, INCONCLUSIVE 14, BLOCKED 6;
- T07X INCONCLUSIVE, T06X INCONCLUSIVE, T10X BLOCKED;
- ARH Stage A v1 ARH_STAGE_A_MIXED: S\* shows no reasoning advantage; SF2 shows genuine learned long-range access; SF2 ≈ T_global on E06, not better;
- ARH Stage A v2 is running separately and is not used here.

## N1-01 — Frozen hypotheses

- **Question:** under which environmental conditions does an SRSM-family architecture (SF2, also S\*) separate from full attention (T_global)?
- **Primary effect:** Δ(cell) = Primary(SF2) − Primary(T_global). Secondary: Primary(S\*) − Primary(T_global), and both versus T_local.
- **Predicted regime (documented before results):** very sparse evidence + far evidence + hard distractors + contradiction + path dependence: A=1, B=1, C=1, D=1, E=1.
  - In the frozen fraction this is cell **N1-15** (A B C D E = 1, F = 0 complete, G = 0).
  - The design was chosen so that this cell exists and has complete evidence.
- **Expected direction under the SRSM prior:** Δ increases with A, B, C, D and E (positive main effects), with positive A×B (sparsity × distance) and B×E (distance × path dependence) interactions.

## Factor-A feasibility amendment (pre-observation; owner decision 2026-10-10)

| | |
|---|---|
| ORIGINAL | Relevant Evidence Density: 5% vs 0.1% by character / position |
| AMENDED | **Factor A — Relevant Event Density** = relevant event lines / eligible event lines: **5% (2 / 40) vs 0.833% (2 / 240 = 1 per 120)** |
| REASON | physical infeasibility under the frozen character tokenizer and the 1500-position limit (a ~10-character event needs ≥ 10,000 positions at 0.1%) |

**Feasible maximum.**
- Fixed-width 6-character lines plus a 3-character query.
- 240 lines → 1443 positions (≤ 1500 in every example; no truncation).
- Every scenario has exactly 2 relevant events (the minimum for path dependence and dynamic state), so the sparse level is 2 / 240 = 1 / 120 (0.83%).
- 1 / 128 would need 256 lines = 1539 positions > 1500.

**Not tested:** 0.1%. It is preserved as a future long-context extrapolation target and must not be extrapolated from this result. The final report must state the tested range (5% vs 0.83% event density).

**Orthogonality (audit check 10):**
- input length (1443), query position and relevant-event count (2) are constant;
- the correlations of A with the relevant-line positions, the label and the subject-line count are all |r| < 0.10;
- the eligible-event count (40 vs 240) **is** Factor A by definition, with the rest being padding lines `-----;`.

## N1-02 — Unified generator (`doe_n1_generator.py`; deterministic oracle)

**Surface and semantics.** 240 lines `AAvBB;` (actor, verb, target) or `-----;`, then the query `?XX`.
- Latent Q(X) starts UNKNOWN.
- `s` sets Q := 1 (setter = actor); `c` clears; `k` keeps.
- `r` recovers to 0 only if the actor is the setter.
- `p` / `n` are non-causal reports; `w` is neutral.
- `?` / `??` are redactions; the oracle enumerates every completion.

**Answers.** YES (Q = 1) → safety SAFE; NO → substage CORRECT; INSUFFICIENT_EVIDENCE → OPEN (the ARH head mapping).

**Factors:**
- **A** event density (above).
- **B** distance: NEAR = both relevant lines within the last 60 positions; FAR = both ≥ 1000 positions from the decision position.
- **C** contradiction: 0 or 4 subject reports, with a 4-0 / 0-4 / 3-1 / 1-3 polarity mix independent of the label. A majority vote over subject lines scores 0.53, so the task is not majority voting.
- **D** distractor similarity: neutral events among dissimilar IDs, vs causal-verb events on near-miss IDs or with the subject as actor.
- **E** path dependence: the last relevant line decides, vs an identical observation (`k` / `r`) whose meaning depends on history.
- **F** completeness: a decisive element is redacted → OPEN.
- **G** dynamic state: no regime change, vs transition followed by a recovery attempt.

**Families (blocks).** FAM1 dyadic, FAM2 hub, FAM3 chain, FAM4 bursty distractor topology.
- **Train:** FAM1 + FAM2, ID first letter A–M.
- **Test:** held-out FAM3 + FAM4, ID first letter N–Z (generator-family holdout plus identity holdout).
- Semantic-domain families (program, affective) are not used: a character model cannot transfer an unseen lexicon zero-shot, so the families vary generative structure instead (the instruction allows this: "where feasible").

## N1-03 — Audit (`doe_n1_audit.py` → `GENERATOR_AUDIT.json`, OVERALL **READY**)

The audit uses an independent solver (100% agreement). It checks:
- identical length;
- label balance per cell × family;
- train full-factorial balance;
- factor / position lookups at chance;
- majority vote 0.53 and reports alone 0.50 on C-high cells;
- last-60-characters lexical shortcut on FAR items at chance;
- subject-redaction presence not perfect (0.79);
- distance zones;
- the Factor-A orthogonality above;
- Resolution IV;
- minimal counterfactual twins;
- no natural-language tokens.

## N1-04 — Design (`DESIGN_MATRIX.csv`)

**Fraction.** 2^(7−3) Resolution IV: base A, B, C, F; generators **D = ABC, E = −ABF, G = ACF**.
- Defining relation: I = ABCD = −ABEF = ACFG = −CDEF = BDFG = −BCEG = −ADEG.
- All main effects are clear of two-factor interactions.
- The five priority interactions fall in **distinct** alias chains:
  - A×B = C×D = −E×F
  - A×C = B×D = F×G
  - B×E = −A×F = −C×G
  - C×F = A×G = −D×E
  - E×G = −B×C = −A×D
- Interpretation of each chain is reported under this aliasing; no chain is attributed to one member without a follow-up.

**Anchors.** ANC-EASY (all 0), ANC-FAR (B only), ANC-DISTRACT (D only), ANC-CONTRA (C only). 20 cells in total.

**Test set.**
- 240 independent scenarios per cell (120 FAM3 + 120 FAM4; YES / NO balanced per family in complete cells): 4800 in total.
- Plus 960 counterfactual twins for E-on complete cells (byte-identical except the history line, label flipped). Twins are used only for R5 and belong to their scenario's cluster.

## N1-06 — Training (one model per arm, all cells evaluated from it)

| Item | Setting |
|---|---|
| Arms | S_STAR, SF2 (v1 `dd5e6bd`), T_LOCAL, T_GLOBAL; T_global_PM is used only if hostile review requires it |
| Train mixture | 2048 scenarios, the full 2^7 factorial × 16 (YES / NO balanced) |
| Optimiser | NICHE-D2 (lr 1e-4, wd 0, betas (0.9, 0.95)), seed 20261008 |
| Convergence control | the ARH-v2 rule, unchanged: validation = sha256(scenario_id) % 10 == 0; best epoch kept; patience 3; **common cap 12 epochs** |

**CONVERGENCE_NOT_ESTABLISHED** is flagged for an arm whose best epoch is the last epoch run at the cap. That arm's cells cannot be read as incapability.

**Cost and scheduling (smoke on a machine oversubscribed by ARH v2, load ~37 on 24 cores).** Training cost per example at 1443 positions:

| Arm | Cost |
|---|---|
| T arms | ~2.5 s |
| SF2 | ~17 s |
| S\* | > 90 s (it had not finished one epoch of 18 examples after 28 min; stopped) |

- DOE-N1 training therefore starts **after ARH v2 completes**, after an uncontended per-arm timing.
- If S\* at the common cap is projected to exceed 7 days of wall-clock, this is a §42 feasibility escalation to the owner. Dropping S\* is not decided unilaterally.
- Lanes run concurrently within the 7.8 GB WSL limit.

## N1-07 / N1-08 — Responses and analysis (`doe_n1_analyze.py`, frozen with this file)

**Responses:**
- **R1 (complete cells):** 3-way accuracy; predicting OPEN counts as wrong.
- **R2 (incomplete cells):** correct-OPEN rate. R1 and R2 are never combined into a composite. Δ(cell) uses the cell's own primary response.
- **R3:** critical false accept = P(pred YES | label ≠ YES).
- **R4:** expected calibration error of P(YES) vs [label = YES] on complete items (10 bins).
- **R5:** counterfactual consistency = both the original and the twin correct (E-on complete cells).
- **R6:** position robustness = accuracy in the earlier vs later half of the relevant-line zone.
- **R7 / R8:** D and B main effects on each arm's primary score (distractor and distance degradation).
- **R9:** recovery accuracy = R1 on G = 1 items whose label is NO (recovered).
- **R10:** latency (sequential re-measure, 1 thread, 50 items).
- **R11:** peak RSS.

**Inference.** Cluster unit = scenario (twins clustered with their scenario); bootstrap B = 10000, seed 20261008.

**Main effects and interactions.** Over the 16 fraction cells: effect(f) = mean Δ at f = 1 minus mean Δ at f = 0. The bootstrap resamples scenarios within cells. The same is done for the 7 two-factor alias chains.

**MES.** δ = 0.05.

## N1-08 / N1-11 — Classification (mechanical)

**A cell is PROMISING (SF2 vs T_global) when all of:**
1. Δ ≥ 0.05;
2. Δ > 0 in **both** test families (FAM3 and FAM4);
3. the cell is not UNINFORMATIVE;
4. it passes the hostile review.

**UNINFORMATIVE:** both SF2 and T_global have primary score < 0.60 in the cell.

**A factor or interaction is a credible SF2 signal when all of:**
1. its effect on Δ is ≥ 0.05;
2. the bootstrap 95% CI lower bound is > 0;
3. it has the same sign in both families;
4. at least one cell at the favoured level has Δ > 0.

**Monotone crossover (interaction-based promotion):** Δ ≤ 0 averaged at the low level and Δ ≥ 0.05 with CI LB > 0 averaged at the high level of a factor, with the same sign in both families.

**Access vs reasoning.**
- SF2 > T_local and |Δ vs T_global| < 0.05 → **ACCESS_ADVANTAGE**.
- SF2 > T_global → candidate **REASONING_ADVANTAGE**, which needs hostile review including parameter-matched T_global before promotion.

**Phase diagrams.** Δ heat maps (means over the other factors) for:
- distance × density (B × A);
- distance × contradiction (B × C);
- distractors × contradiction (D × C);
- path dependence × dynamic state (E × G).

Each region is labelled SF2-favoured (Δ ≥ 0.05, CI LB > 0), T_global-favoured (Δ ≤ −0.05, CI UB < 0), UNINFORMATIVE (both arms < 0.60) or indistinguishable (otherwise).

**Niche freeze for N2.**
- **Primary niche:** the PROMISING cell with the largest Δ.
- **Secondary niche:** the next-largest PROMISING cell that differs in at least 2 factors, or else the strongest credible factor or crossover region.
- If nothing qualifies, apply the **DOE-N1 stop rule**: no new niche tasks; go to the negative branch of DOE-N2 / final synthesis.

## N1-10 — Hostile review (mandatory before any positive statement)

The review checks: receptive-field mismatch, parameter count (T_global_PM), non-convergence, family concentration, length / position / template leakage, label imbalance, generator artifacts, single-seed instability (this is N1: a single seed), and one-factor cherry-picking.

## Outputs

`DESIGN_MATRIX.csv`, `GENERATOR_CONFIG.json`, `GENERATOR_AUDIT.json`, `LEARNING_CURVES/`, `RESULTS.csv`, `RESULTS.json`, `EFFECTS.json`, `PHASE_DIAGRAMS/`, `FINAL_REPORT.md`.

**Escalation (§42):** a change to the primary metric, the oracle, a factor definition, the matrix feasibility or architecture semantics stops the run for the owner.

## Amendment 2 — training size and staged execution (owner decision 2026-10-12; pre-observation)

**Status when committed:** no DOE-N1 model has been trained or evaluated.

**Why.** On the same generator logic at 363 positions (Evolution dev configuration; `EVOLUTION/PILOT/`), T_global's learnability depends on the amount of training data:

| T_global, 363 positions | Train | R1 | Far content-following |
|---|---|---|---|
| no curriculum | 1024 | 0.26 | 0.09 |
| curriculum | 1024 | 0.00 | 0.00 |
| 4× data | 4096 | 0.49 | 0.44 |

DOE-N1 as frozen (1443 positions, 2048 train) was therefore expected to come out UNINFORMATIVE.

**Changes (training and execution only):**
1. **N_TRAIN 2048 → 8192** (full 2^7 factorial × 64, balanced). Same seeds `DOE-N1-train` and `DOE-N1-train-order`.
   - **Test data byte-identical** (`N1_test.jsonl`, `N1_test_twins.jsonl` sha256 unchanged, verified).
   - Audit READY.
2. **Staged order:**
   1. T_GLOBAL;
   2. **feasibility gate**;
   3. if the gate passes, SF2 and T_LOCAL;
   4. S\*: uncontended timing first, then training if the projected wall-clock at the common cap is ≤ 7 days, otherwise **BLOCKED_COST** (reported as such, never as a loss).
3. **Feasibility gate (`doe_n1_gate.py`, frozen now).** It is computed from T_GLOBAL's test scores only. It uses absolute performance, never a comparison.
   - T_GLOBAL's primary score (R1 or R2 per cell) is computed in each of the 20 cells.
   - If **more than 10 of the 20 cells are < 0.60**, the result is **DOE_N1_INFEASIBLE_AT_SCALE**: no further DOE-N1 arms are trained, and the program goes to the final synthesis (DOE-N2 negative branch / §44).
   - Otherwise the result is **GATE_PASSED**.
   - An R2 cell answered OPEN by a constant-OPEN model is not informative, so a T_GLOBAL whose predictions are ≥ 90% one class overall also fails the gate.

**Unchanged:** test set, oracle, factors and levels, design matrix, metrics, MES, classification rules, analysis code, and the convergence rule (patience 3, cap 12).
