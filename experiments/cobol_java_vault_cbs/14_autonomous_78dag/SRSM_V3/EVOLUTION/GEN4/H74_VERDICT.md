# H74 seed replication: frozen verdict

**Date:** 2026-11-02.

**Provenance:**
- card `c8bb281`; analysis and driver `55bb31e`; `ld_h68.py` unchanged; 20 / 20 runs exit 0, none repeated;
- results `GEN4/RESULTS_H74/H74_ANALYSIS.json`, checkpoints hashed in `RESULTS_H74/PT_SHA256.json`, run files in `RESULTS_H68/`;
- the analysis reproduced all 5 seed 1 cells of `H68_ANALYSIS.json` (asserted);
- Test splits are fingerprinted and not evaluated.

## Verdict

**Main case: R5, `NON_REPLICATED_DISCOVERY_SIGNAL`.** D2 and D3 are LEARNABLE on 0 of 4 new seeds each.

**Added flag: R3, `DISTANCE_PATTERN_NOT_REPLICATED`.** D1 is LEARNABLE on 2 of 4 new seeds.

**R4 not triggered.** D5 is LEARNABLE on 1 of 4 new seeds; the bar was 2.

| Cell | Distance | k / 5 LEARNABLE | n / 4 new seeds |
|---|---|---|---|
| D1 | 38–62 | 2 / 5 | 2 / 4 |
| D2 | 68–92 | **1 / 5** | **0 / 4** |
| D3 | 98–122 | **1 / 5** | **0 / 4** |
| D4 | 128–152 | 0 / 5 | 0 / 4 |
| D5 | 158–182 | 1 / 5 | 1 / 4 |

The H68 cell pattern (D2 and D3 learnable, D1, D4 and D5 not) does not replicate. The H68 seed 1 results stay on record as positive results and are not deleted. H52 and SFx are not entered.

## Cell × seed matrix

Each entry: target-band AUC, class (**L** LEARNABLE, N NOT_LEARNABLE), localization class (LOC, PAR, UNL). No run was MARGINAL.

| Cell | s1 | s2 | s3 | s4 | s5 |
|---|---|---|---|---|---|
| D1 | 0.512 N PAR | 0.475 N PAR | **0.960 L LOC** | **0.857 L LOC** | 0.505 N PAR |
| D2 | **0.987 L LOC** | 0.506 N PAR | 0.487 N PAR | 0.491 N LOC | 0.480 N UNL |
| D3 | **0.983 L LOC** | 0.507 N PAR | 0.513 N LOC | 0.499 N PAR | 0.500 N UNL |
| D4 | 0.508 N PAR | 0.484 N UNL | 0.513 N LOC | 0.501 N PAR | 0.492 N PAR |
| D5 | 0.528 N UNL | 0.520 N UNL | **0.941 L LOC** | 0.478 N UNL | 0.501 N UNL |
| LEARNABLE / LOCALIZED of 5 cells | 2 / 2 | 0 / 0 | 2 / 4 | 1 / 2 | 0 / 0 |

### Query switch: main accuracy against the variant's oracle (chance 1/3)

| Cell | s1 | s2 | s3 | s4 | s5 |
|---|---|---|---|---|---|
| D1 | 0.330 | 0.333 | **0.827** | **0.668** | 0.330 |
| D2 | **0.958** | 0.333 | 0.335 | 0.335 | 0.333 |
| D3 | **0.917** | 0.334 | 0.339 | 0.335 | 0.333 |
| D4 | 0.336 | 0.329 | 0.336 | 0.348 | 0.335 |
| D5 | 0.331 | 0.332 | **0.835** | 0.331 | 0.333 |

## Replication summary (5 seeds)

The CI is the preregistered seed bootstrap of the mean; with 5 seeds it is coarse. Outcomes are bimodal, so the mean describes no typical run.

| Cell | Mean AUC | SD | Median | Min | Max | Seed-boot 95% CI |
|---|---|---|---|---|---|---|
| D1 | 0.662 | 0.229 | 0.512 | 0.475 | 0.960 | [0.494, 0.842] |
| D2 | 0.590 | 0.222 | 0.491 | 0.480 | 0.987 | [0.485, 0.790] |
| D3 | 0.601 | 0.214 | 0.507 | 0.499 | 0.983 | [0.501, 0.792] |
| D4 | 0.499 | 0.012 | 0.501 | 0.484 | 0.513 | [0.490, 0.508] |
| D5 | 0.593 | 0.195 | 0.520 | 0.478 | 0.941 | [0.492, 0.769] |

| Cell | Near AUC mean (SD) | s mean (SD) | Query-switch main acc. mean (SD) |
|---|---|---|---|
| D1 | 0.645 (0.215) | 0.656 (0.265) | 0.498 (0.235) |
| D2 | 0.611 (0.215) | 0.564 (0.335) | 0.459 (0.279) |
| D3 | 0.614 (0.202) | 0.534 (0.305) | 0.452 (0.260) |
| D4 | 0.505 (0.037) | 0.482 (0.170) | 0.337 (0.007) |
| D5 | 0.594 (0.218) | 0.405 (0.280) | 0.432 (0.225) |

Values for a, m and every other field are in `H74_ANALYSIS.json`.

## Onset: secondary training-dynamics endpoint

Onset plays no part in the verdict.

| Run | Departure | First MARGINAL ckpt | First LEARNABLE ckpt | Aux onset | Main onset | Lag |
|---|---|---|---|---|---|---|
| D2 s1 | 6,500 | 6,500 | 7,000 | 7,500 | 7,000 | −500 |
| D3 s1 | 9,000 | 9,500 | 9,500 | 8,000 | 10,000 | 2,000 |
| D1 s3 | 10,000 | 10,500 | 10,500 | 8,500 | 10,500 | 2,000 |
| D1 s4 | 10,000 | 10,500 | 11,000 | 10,000 | 11,000 | 1,000 |
| D5 s3 | 10,500 | 11,000 | 11,500 | 10,000 | 11,000 | 1,000 |
| D2 s4 | > 12,000 | > 12,000 | > 12,000 | 11,500 | > 12,000 | censored |
| D3 s3 | > 12,000 | > 12,000 | > 12,000 | 11,500 | > 12,000 | censored |
| D4 s1 | > 12,000 | > 12,000 | > 12,000 | 12,000 | > 12,000 | censored |

The other 17 runs have no event by 12,000. The median of every endpoint in every cell is > 12,000.

## Descriptive observations (after the verdict; not frozen endpoints)

1. **No run is partly solved.** The 5 LEARNABLE runs all reach AUC ≥ 0.857 and near ≥ 0.755. All 20 others have far AUC ≤ 0.528 and near ≤ 0.571.
2. **A learned run exists in the longest band.** D5 s3 (158–182) has AUC 0.941 and query-switch main accuracy 0.835. It is one run, in a cell with 1 / 5, and is not promoted.
3. **All 5 LEARNABLE runs are LOCALIZED; 3 LOCALIZED runs are not LEARNABLE** (D2 s4 a 0.915, D3 s3 a 0.789, D4 s3 a 0.729; m ≈ 0.50). They may be stopped before main readout, or may be stable; a budget test is needed to tell.
4. **The success rate may vary by seed.** Seeds 2 and 5 are 0 / 5 LOCALIZED; seed 3 is 4 / 5. The code gives all cells of one seed the same initialisation (`torch.manual_seed(seed)` before `Net`), while data and batch order differ. So cells within a seed are not independent, and k / 5 per cell should not be pooled as 25 independent trials. With 5 seeds this pattern is a lead only.
5. **All aux events come late.** 8 of 25 runs show an aux onset, none before 7,500. The other 17 have no event by 12,000. The budget may censor many of them, but H74 cannot show it.

## Correction to earlier readings

- **H68 wording.** "Clean far-learnable regime found" (`H68_VERDICT.md`) described a single run. It does not hold as a property of the D3 cell at this budget. An addendum is added there.
- **Still valid, narrowly.** Individual clean runs can solve far evidence with query-conditioned behaviour: D3 s1 at 98–122 and D5 s3 at 158–182. That is existence, not reliability.
- **The H68 "D1 fails" reading was seed-specific.** D1 has the most LEARNABLE runs here (2 / 5). This is not evidence that shorter distance helps: the counts are 2, 1, 1, 0, 1 of 5, too few to rank.

## Case notes

- The frozen rule gives R5 because n(D2) = n(D3) = 0. The matrix also shows the seed sensitivity that R2 describes, but R2 is not the frozen label. The R2 diagnostics (onset distribution, seed-specific aux learning) are reported above as data, and the label stays R5.
- Under R3 the owner's order is H66 (budget / onset) or optimization stochasticity first. H75 and H76 stay behind that. R4 was not triggered.

## Disclosures

1. **Selection.** Seed 1 was reported because it was positive. The branch uses seeds 2–5 only, as frozen.
2. **Init sharing.** The card named initialisation as what a seed changes, but it did not say that cells share it within a seed. See observation 4.
3. **Post-hoc counts.** All counts in the observations are post hoc, and no significance test was run.
4. **Compute.** Training took 2 h 55 min (estimate 2.6 h), about 17 min per run. Analysis took 36 min (estimate 40 min). No OOM, reboot or container loss. No repeated run.

## Not entered

H52, SFx comparison, H62, FAM5, 22-level, budget extension, H75, H60 OFF. Stop for the owner.
