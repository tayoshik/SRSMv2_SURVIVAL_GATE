# DOE-22LEVEL — Generator audit plan (DRAFT)

**Scope.** All audits run on generated text only, before any model is evaluated. **Any failure blocks the DOE.** The fix is committed before regeneration, and the audits are rerun in full.

**Generator.** It is built from the DOE-L generator lineage (N2 + N2.1 M-position fix). Its only new rule is the continuous placement of the decisive line (`PREREGISTRATION_DRAFT.md` §3).

## A. Generator shortcut audit

| ID | Check | Pass rule |
|---|---|---|
| A1 | Oracle correctness: the independent solver vs the label on every item | 100% |
| A2 | Identical redaction marks: 4 verb `?` + 1 actor `??` = 6 `?` in every item | 100% |
| A3 | Nuisance-only probes (N2 / DOE-L frozen rule): logistic probes on **non-evidence** features predicting present / missing within twin pairs. Features: `?` count and positions, mark-line positions, line-level character histograms, M position, length, distractor-verb counts. Trained on a training-distribution sample, tested on TEST. | every probe CI LB ≤ 0.52, overall and **per distance level** |
| A4 | Distance-label independence: the distance level is not predictable from nuisance features beyond its own definition (decisive-line position is masked) | CI LB ≤ 0.52 |
| A5 | Local-oracle uninformativeness: a solver that sees only the last 61 positions, on items with d > 61 | twin AUC CI includes 0.5 |
| A6 | Duplicates: no exact duplicate text within or across splits, or against any N1 / N2 / DOE-L corpus (FAM5 compared as text only, never decoded into labels) | 0 |
| A7 | Regeneration from seeds | bit-identical |

## B. Distance realisation audit

| ID | Check | Pass rule |
|---|---|---|
| B1 | Realised decisive line distance vs nominal level | \|error\| ≤ 3 on every item (design maximum 2) |
| B2 | Realised token distance recorded per item (verb: line − 2; actor: line − 1 / line) | present on every item |
| B3 | Other relevant line within 1–5 lines on the oracle-required side | 100% |
| B4 | No evidence leakage closer than the decisive line: no other line within the local window carries the decisive value, apart from M by design | 100% |
| B5 | Per level × cell counts | exactly 56 latent pairs; 7 per C × E × G combination |
| B6 | Density realised: 40 / 240 event lines | 100% |
| B7 | Hard distractors realised: similar-ID distractor share at D = 1, none at D = 0 (per the N2 definition) | 100% |

## C. Pair-equivalence audit

| ID | Check | Pass rule |
|---|---|---|
| C1 | Twins differ only by the swap (decisive element ↔ M) | 100% |
| C2 | Identical length, line count, `?` count and character multiset within each twin pair | 100% |
| C3 | M-position distribution identical for present / missing roles, per distance level | KS test p > 0.01 per level; mark-position probe CI LB ≤ 0.52 |
| C4 | One independent latent per pair; no latent shared across levels or cells | 100% |
| C5 | Present / missing role balance per cell | exactly 50 / 50 |

## Outputs

- `GENERATOR_AUDIT.json` with a READY / BLOCKED verdict and every statistic;
- the corpus SHA-256 hashes;
- the seeds.
