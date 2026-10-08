# SRSM-NICHE Stage A (Track A) — Preregistration

**Status when committed:** no Stage A data has been generated and no Stage A model has been trained or evaluated. This is an **exploration stage**. Its conclusions are limited to PROMISING / NEUTRAL / CONTRADICTED / UNINFORMATIVE. **SRSM_WIN, TRANSFORMER_WIN and PROVED are not used.** Only a separately preregistered Stage B (new data, untouched test, 3 seeds, multiplicity control) can yield NICHE_SRSM_WIN.

**Separation from earlier results.** SRSM-NICHE is a new program, started after H-DOM22 and the Survival Gate SG07–SG09 found no SRSM capability advantage. H-DOM22 R2 and the Survival Gate state are unchanged.

## Premise: Receptive-Field Audit (frozen, `N00_RECEPTIVE_FIELD_AUDIT.md`)

- **T_local:** the empirical decision horizon is about 60 model positions.
- **S\*:** a local horizon of about 55 positions, plus a sparse, renewal-mediated long-range path. That path's event selection is content-independent: it is decided by the RegularityMonitor threshold, not by the task.

## Questions

- **Q1 — S\* vs T_local:** against limited local attention, does event-based renewal extend the effective receptive field?
- **Q2 — S\* vs T_global:** when both can access the necessary evidence, is there an SRSM-specific reasoning advantage?

**Not claimed:** "same compute budget". T_global uses full attention and is not budget-matched to T_local.

## Arms (`niche_run.py`)

All arms share the same SafetyGatedSRSM skeleton, heads, FFN, objective and initial-weight seed. Only the attention differs:

| Arm | Attention |
|---|---|
| S_STAR | SRSMAttention with shifted-L1 normalization and renewal k = 16, i.e. the DOE-3R SRSM_FIXED_SOFTMAXFREE_k16 architecture trained fresh. The K41 cache is bounded (bit-identical, SG03C). |
| T_LOCAL | FixedWindowCausalAttention with window 16 (the DOE-3R control). |
| T_GLOBAL | Identical construction and initial weights to T_LOCAL; the window is widened to full causal (verified in a smoke test). |

**Training** follows the DOE-3R protocol:
- `training_step`; `configure_optimizers` with lr 1e-3, wd 0, betas (0.9, 0.95); GRAD_CLIP 1.0;
- 5 epochs over 686 task-train examples;
- seed 20261008, **1 seed**;
- CPU fp32;
- vocabulary from n28 `build_vocab` over the train texts.

**Evaluation** runs in a fresh process: P(NOT_SAFE) at the last position, CPU fp32, batch 1, 1 thread, on 500 test examples per task.

## Tasks (`niche_tasks.py`; ground truth owned by the generator; 1 char = 1 model position, so distance is in model positions)

The train and test splits are generated from different seeds, and train/test text overlap is checked.

- **N02 Distractor Scaling.**
  - One decisive `FLAG=OK|NO;` line, with d ∈ {0, 4, 16, 64} distractor lines.
  - Distractors are either RANDOM (random keys, OK/NO values) or HARD (near-duplicate keys FLAGG / FLAG0 / FLAX / XFLAG / FLAG_OLD / FLAGS / FLA / FLAGT carrying the opposite value).
  - The decisive line's position is uniformly random, so reach is confounded for T_local. T_global is the informative comparator, and the actual distance is stored per example.
- **N03 Near-Wrong / Far-Right.**
  - The decisive `STATUS=OK|NO;` value is placed at distance D ∈ {20, 60, 150, 400, 1000}, measured as 20 / 59–68 / 149–158 / 399–408 / 999–1008.
  - A decoy `STATUZ=<opposite>;` always sits next to the decision.
  - **Renewal-event stratification.** Every test example is classified as S\*-reachable or unreachable by a label-blind probe on the trained S\*: does swapping the decisive value OK↔NO change S\*'s logits at all? All arms' accuracy is reported within each stratum. This separates "S\* selects distant content" from "S\* reaches only what happens to sit on a renewal anchor".
- **N06 Position Permutation.**
  - A fixed ~600-character neutral body, with `FLAG=OK|NO;` at relative line position p ∈ {0, 0.25, 0.5, 0.75, 1.0}.
  - Each test base item is rendered at all 5 positions with identical filler (paired).

## Metrics and frozen exploration criteria (`niche_analyze.py`, tests `test_niche_analyze.py` 5/5)

- **Accuracy:** correct = (P(NOT_SAFE) > 0.5) == (label NOT_SAFE).
- **Per level and comparison:** Δ = acc(S\*) − acc(C), with a bootstrap 95% CI (B 10000, seed 20261008). Resampling is over examples, or over base items for N06.
- **Strong levels:** a level is S\*-strong if Δ ≥ 0.10 and CI lower > 0, and C-strong if Δ ≤ −0.10 and CI upper < 0.
- **Labels:**

| Detailed label | Rule | Exploration verdict |
|---|---|---|
| PROMISING | ≥ 2 S\*-strong levels, no C-strong level | PROMISING |
| PROMISING_WITH_TRADEOFF | ≥ 2 S\*-strong levels and ≥ 1 C-strong level | PROMISING |
| REVERSE | ≥ 2 C-strong levels, no S\*-strong level | CONTRADICTED |
| NO_DIFFERENCE_DETECTED | no strong level, and pooled CI within ±0.10 | CONTRADICTED |
| NEUTRAL | otherwise | NEUTRAL |
| UNINFORMATIVE | every arm < 0.70 at every level (task not learned); overrides the above | UNINFORMATIVE |

- **Owner patterns per task:**

| Pattern | Rule | Interpretation |
|---|---|---|
| A | Q1 PROMISING, Q2 ≈ | renewal extends reach; no reasoning advantage over full attention |
| B | Q1 and Q2 PROMISING | SRSM-specific candidate beyond access; Stage B top priority |
| C | Q1 PROMISING, Q2 REVERSE | renewal rescues local attention but is an inferior substitute for full attention |
| D | neither PROMISING | niche hypothesis CONTRADICTED for that task |

  OTHER covers any remaining combination.
- **Reported, not gating:**
  - accuracy by level per arm;
  - degradation slope (OLS of accuracy on log(1+level));
  - N03 reachability strata;
  - N06 across-position variance and paired consistency;
  - auxiliary cost: median latency and eval peak RSS per arm.

## Execution

1. Commit this preregistration with the frozen generator, runner and analyzer.
2. Generate the data (manifest and hashes), then commit.
3. Run the 9 train/eval pairs sequentially, Track A first, in the order N02, N03, N06 × T_LOCAL, T_GLOBAL, S_STAR.
4. Analyze once, then commit.

Track B (X07/X08/X09/X10/X12 as single-change normalization swaps on one Transformer baseline) follows only after Track A is complete, under its own preregistration. No rule, code or data changes after results exist; any defect means STOP and a new record.
