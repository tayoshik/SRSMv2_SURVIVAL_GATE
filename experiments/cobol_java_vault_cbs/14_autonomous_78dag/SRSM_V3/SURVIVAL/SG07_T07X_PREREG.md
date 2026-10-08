# SG07 — T07X (WRONG_SOURCE, expanded) Preregistration

**Status when committed:** no T07X dataset has been generated, no T07X score exists, and no comparative T07X observation exists. The decision rules in `SURVIVAL_GATE_RULES.md` are frozen.

## Question

Does frozen SRSM S\* rank the WRONG_SOURCE corruption of a verified COBOL→CMIR mapping above its correct twin more often than the frozen Transformer T\*? The test uses enough independent base mutations, replicates across the three trained seeds, and checks that the result is not driven by one program.

**Relation to H-DOM22 T07.** The task is identical, but the dataset and the statistical unit are not. The H-DOM22 T07 "23 test pairs" were 3 independent mutations × factorial renderings (pseudo-replication, see SG04). T07X is a new Survival Gate experiment. H-DOM22 T07 stays INCONCLUSIVE as recorded.

## Models (no retraining, no reselection)

`H_DOM22_CHAMPIONS.json`:
- **S\* `SRSM_FIXED_SOFTMAXFREE_k16`:** seed 20260927 `56a86c27…`, seed 20260928 `67fe51b8…`, seed 20260929 `f67979e0…`.
- **T\* `TRANSFORMER_CONTROL_k16`:** seed 20260927 `efb9ae28…`, seed 20260928 `aec9fea6…`, seed 20260929 `0fe92840…`.

## Dataset generation rule (`sg07_t07x_dataset.py generate`)

- **Inputs.** Only the frozen N26 blob `9a96d46a`, the frozen N28 blob `2141d671`, the tracked `FACT_GRAPH/N09_symbol_copybook_resolution.json` (sha `b7eacb47…`), and the tracked COBOL sources in the isolated worktree. The renderer's hard-coded primary-tree path is rebound to the worktree copy.
- **Eligible base units.** N26 records in the test and validation splits with decision ACCEPT, a `source_operand` and a `source_path`, sorted by (split, example_id). Each eligible record is one base unit.
- **Negative.**
  - If N26 already holds a WRONG_SOURCE corruption of that positive, that existing record is used.
  - Otherwise the N26 rule `make_wrong_source_negative` is applied: substitute the source operand with `rng.choice` of the program's other N09 fields (working-storage + linkage). The rng is `random.Random("SG07-T07X-20261008|<positive example_id>")`.
- **Rendering.** N28 `render_example`, i.e. the DOE-4F NEAR / SHORT / CLEAN baseline: **one rendering per base unit**.
  - Fidelity is verified: re-rendering all 7 existing held-out WRONG_SOURCE pairs reproduces the frozen N28 and DOE-4F texts byte for byte (`SG07_T07X_FIDELITY.json`).
- **Exclusions** (applied in generation order, before any scoring, all recorded):
  - positive or negative > MAX_LEN 1500;
  - empty substitute pool;
  - identical renderings;
  - duplicate positive text (the earlier unit is kept);
  - negative text equal to any corpus positive (label conflict).
- **Expected scale:** about 42 test units (3 programs) and about 22 validation units (3 programs). The exact counts are whatever the deterministic generation yields.

## Leakage audit → BLOCK_RUN if any check fails (`SG07_T07X_AUDIT.json`)

1. Programs are disjoint from the train split.
2. No pair text occurs in the train split.
3. There is a single WRONG_SOURCE mutation per unit (candidate ≠ original source).
4. No negative equals a corpus positive.
5. No duplicate positive or negative texts.
6. Everything is within MAX_LEN.
7. The test and validation programs are disjoint.

## Scoring (`sg07_score.py`)

- Uses the H-DOM22 exporter-v2 score definition: s(x) = P(NOT_SAFE_TO_ACCEPT) at the last position, CPU fp32 batch 1, 1 thread.
- The checkpoint hash is verified and the D095 causal check must PASS.
- There are 6 score files: S\*/T\* × 3 seeds.

## Analysis (`sg07_analyze.py`, frozen h_dom22_metrics functions; tests `test_sg07_analyze.py` 7/7)

- **Metric:** pairwise ranking accuracy (win = s(neg) > s(pos), tie 0.5). Δ = acc_SRSM − acc_Transformer. δ = 0.05.
- **Primary (gating):** the test split, with one unit = one independent base mutation pair.
  1. **Screening seed 20260927.** Paired bootstrap over units (B = 10000, seed 20261006) and the bootstrap sign p versus δ. Holm runs across the Survival-Gate pair family {T07X, T06X, T10X}, α = 0.05; axes not yet run enter with p = 1, which is Bonferroni α/3 for T07X now. Classification uses `h_dom22_metrics.classify` (minimum 10 units).
  2. **Replication.** The point estimates at seeds 20260928 and 20260929 must exceed +δ (SRSM) or be below −δ (Transformer). This is the frozen H-DOM22 seed_policy.
  3. **Dominant-program rule.** The dominant program is the one with the most test units, ties broken alphabetically. For **every** seed, Δ without the dominant program must keep the claimed sign. Otherwise the result is **PROGRAM_CONCENTRATION_DEPENDENT**, never SRSM_WIN.
- **Reported, not gating:**
  - per-seed Δ, interval, margin relation and direction; seeds are never averaged;
  - leave-one-program-out Δ for every test program and seed;
  - a program-cluster bootstrap over the test programs, which is low-cluster-count evidence (3 test clusters);
  - the identical analysis on validation as secondary corroboration. Validation is **not** an independent replication, because its ecosystem influenced champion selection.
- **Result taxonomy:** SRSM_WIN · TRANSFORMER_WIN · NO_MEANINGFUL_DIFFERENCE · INCONCLUSIVE · PROGRAM_CONCENTRATION_DEPENDENT.

## Execution order

1. Commit this preregistration together with the frozen generator, scorer and analyzer.
2. Generate.
3. Audit, then commit the dataset and the audit.
4. Run the 6 scoring runs, sequentially.
5. Analyze, then commit the result.

No code, rule or exclusion changes after scores exist. Any defect means STOP and a new decision record.
