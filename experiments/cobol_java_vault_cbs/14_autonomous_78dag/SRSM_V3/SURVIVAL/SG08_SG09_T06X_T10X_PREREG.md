# SG08 T06X / SG09 T10X — Preregistration

**Committed while the SG07 T07X scoring runs are still in progress, before any T07X result has been read.** No T06X or T10X dataset or score exists. The rules in `SURVIVAL_GATE_RULES.md` apply unchanged.

**Relation to H-DOM22.** These are new Survival Gate experiments. H-DOM22 T06 and T10 stay BLOCKED_DATA_ABSENT as recorded; the N26 generator had sampled only 10% of eligible positives, which left zero held-out units. T06X and T10X do not replace those axes.

## Tasks (identical task family, same renderer, same models as SG07)

- **T06X (SAME_PARENT_WRONG_TARGET).** The N26 `make_wrong_target_negative` corruption, restricted to the D043/DOE-4F SAME_PARENT admission: the candidate target has the same N09 `parent` and the same `pic_category` as the true target, drawn uniformly over that admissible pool.
  - The rng is `random.Random("SG08-T06X-20261008|<positive id>")`.
  - An existing N26 WRONG_TARGET corruption of the positive is reused only if it satisfies the admission.
- **T10X (WRONG_OPCODE).** The N26 `make_wrong_opcode_negative` corruption: a different opcode of {DECIMAL_ADD, SUBTRACT, MULTIPLY, DIVIDE}.
  - The rng is `random.Random("SG09-T10X-20261008|<positive id>")`.
  - An existing N26 corruption is reused.
- **Rendering.** N28 `render_example`, the NEAR/SHORT/CLEAN baseline, with one rendering per base unit. Fidelity was verified: all 46 existing held-out WRONG_TARGET pairs and both WRONG_OPCODE pairs re-render byte-identically to N28 (`SG_T06X_FIDELITY.json`, `SG_T10X_FIDELITY.json`).
- **Shared with SG07:** the generator `sg08_sg09_dataset.py`; the exclusions (in order: MAX_LEN, identical rendering, duplicate positive text, negative equal to a corpus positive); and the 8-check leakage audit, where any failure means BLOCK_RUN.

## Expected scale (from an eligibility count, before generation)

| Axis | Split | Units | Programs |
|---|---|---|---|
| T06X | test | about 103 | 4 (EOMPROC0 about 58) |
| T06X | validation | about 70 | 4 |
| T10X | test | about 12 | 3 (EOMPROC0 about 9) |
| T10X | validation | about 8 | 3 |

**T10X is near the 10-unit minimum and concentrated in one program.** It is expected to have very low power. If removing EOMPROC0 leaves too few units, the dominant-program rule can only yield INCONCLUSIVE or PROGRAM_CONCENTRATION_DEPENDENT for a candidate win. This limitation is declared in advance.

## Scoring and analysis (identical to SG07)

- **Scoring:** `sg07_score.py` on the 6 frozen checkpoints.
- **Analysis:** `sg07_analyze.py AXIS …`. The Holm family is {T07X, T06X, T10X} at α = 0.05.
  - Each axis's interim classification enters the axes not yet run with p = 1.
  - **Final classifications** for all three axes are computed once all three screening p-values exist, by re-running the analyzer with `--family-p` for the other two axes. Holm can only relax relative to the interim Bonferroni levels.
- **Win rules:** screening Holm plus margin, 3-seed replication, and the dominant-program sign rule.
- **Reported, not gating:** LOPO, the program-cluster bootstrap, and validation as secondary corroboration.
