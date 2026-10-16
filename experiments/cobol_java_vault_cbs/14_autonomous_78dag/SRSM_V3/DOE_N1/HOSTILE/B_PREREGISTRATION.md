# DOE-N1 Hostile Review B — Preregistration

**Status when committed:** no B model has been trained or evaluated. The only B-related runs before this commit were:
- a wiring smoke test of `b_run.py` (20 train / 3 eval items, 1 epoch, written to a scratch directory; not data);
- the generation and audit of the fresh corpus (no model involved).

**Authority:** owner instruction 2026-10-17 (hostile review A first, then conditional B; two heavy-compute items this cycle). Review A (`4f86567`) left one surviving far-evidence candidate: far × no-contradiction (informative R2 cells N1-06, N1-14) plus far-region threshold-free detection.

**Not changed:**
- the frozen N1 results (`127fdee`), analysis, test set, oracle, metrics and decision rules;
- SF2 and T_GLOBAL architectures and hyperparameters;
- the training protocol (lr 1e-4, patience 3, cap 12, best-epoch weights, 10% validation by hash, data order).

## Arms

| Arm | Definition | Seed | Purpose |
|---|---|---|---|
| **B1 T_GLOBAL_PM** | `DOE_N2/n2_arms.make_pm`, frozen in `f06eadb` before any N1 result: T_GLOBAL with FFN width widened to match SF2's parameter count. Smoke: 4,441,394 parameters vs SF2 4,440,398 (+0.02%) | 20261008 | capacity confound (SF2 +13% vs T_GLOBAL) |
| **B2 SF2_S2, T_GLOBAL_S2** | unchanged architectures; `niche_run.SEED` 20261008 → **20261018** (initialisation + dropout RNG); everything else identical | 20261018 | single-seed instability, paired |
| fresh-corpus evaluation | original SF2, T_GLOBAL, T_LOCAL checkpoints (sha256 verified against their train metas), then T_GLOBAL_PM, SF2_S2, T_GLOBAL_S2 | — | tie to the generated sample |

**Fresh corpus FRESH1 (`fresh_gen.py`):**
- frozen generator rules and cells, 240 items per cell, FAM3 + FAM4, test identity pool;
- seeds `DOE-N1-FRESH1-test` / `DOE-N1-FRESH1-test-twins`;
- audit **READY**: 4800 test + 960 twins, 0 overlap with any original split, 0 duplicates, all length 1443, no character outside the training vocabulary;
- `N1_train.jsonl` is a byte-identical copy, used only for the tokenizer vocabulary.

## Survival criteria (frozen in `HOSTILE_REVIEW_A.md` §7 and coded in `b_analysis.py`)

| | Corpus | Comparison | Pass condition |
|---|---|---|---|
| C1 | original test | SF2 − T_GLOBAL_PM, primary | Δ > 0 in N1-06 **and** N1-14 |
| C2 | original test | SF2 − T_GLOBAL_PM, far-region (all B = 1) threshold-free ΔAUC | 95% CI lower bound > 0 (paired bootstrap stratified by cell, 2000, seed 20261017) |
| C3 | FRESH1 | SF2 − T_GLOBAL **and** SF2 − T_GLOBAL_PM | Δ > 0 in N1-06 and N1-14, far ΔAUC > 0 (direction) |
| C4 | original test | SF2_S2 − T_GLOBAL_S2 | Δ > 0 in N1-06 and N1-14, far ΔAUC > 0 (direction) |
| context | both | T_LOCAL far AUC | reported; expected near chance (far evidence required) |

**Verdicts:**
- C1 or C2 fails → `PARAMETER_MATCH_CONFOUNDED`;
- C3 or C4 fails → `NICHE_NOT_SUPPORTED`;
- all pass → `DOE_N1_SURVIVING_FAR_EVIDENCE_NICHE`.

Every verdict stops for the owner. Any of them is still exploratory (no 3-seed confirmation) and makes no general SF2 > Transformer claim.

## Execution (`run_b.sh`, detached in WSL)

1. Lane 1: T_GLOBAL_PM train (12 threads) → evaluate on the original test, then on FRESH1.
   Lane 2, in parallel: FRESH1 evaluation of the original T_GLOBAL, T_LOCAL and SF2 at 1 thread each.
2. **Gate** (`b_analysis.py --gate-b1`): if C1 or C2 fails, stop before B2 (do not spend days confirming a parameter-confounded effect).
3. B2: SF2_S2 and T_GLOBAL_S2 train in parallel (8 threads each) → evaluate on the original test and FRESH1.
4. `b_analysis.py` once on the complete set → `HOSTILE_B_RESULTS.json`.

The latency figures in B eval metas are measured under contention and are **not** used (§29).

No tuning of any arm against candidate cells. Nothing in N1 or B is changed after observation. New ideas go to DOE-N2 design candidates.

## Provenance (sha256)

| File | sha256 |
|---|---|
| HOSTILE/b_run.py | 6414a5572fa87dc87b92f1c09db114f9648e364f24baf7dbc14d24ace17cfd9e |
| HOSTILE/b_analysis.py | dd09ba2abe802585f31e71de39f6d99621c7b964f470e2ebcdbaa4a2e8764010 |
| HOSTILE/hostile_a.py | c93fc9df78a1127c6ad52141c2331c72cba29c8a6861817a9b6a903a81c628a5 |
| HOSTILE/fresh_gen.py | dff37aa121ebc2f146e0e8b2242a7fcc4f2b5b41216392ddf7330c53ad65300e |
| HOSTILE/run_b.sh | b4f0c9088fedbef97a3dc94c2a0713b2c013a493dd8085e0d319c138e17f710b |
| doe_n1_run.py (unchanged) | c51bab5488d3916dafcbf7e01871326f597a3b14fcdc64f14db5e858f8a697d3 |
| doe_n1_generator.py (unchanged) | 622f55cedfb720979177d007b78eef2bb5d8d33b8877d9ac5a20e17397781738 |
| DOE_N2/n2_arms.py (unchanged since f06eadb) | 3bbd732f24f28ad8ab9eb1e0161f140da9cc9ebca60340ad5d3a733e276b781c |
| ARH/V2/arh_run_v2.py (unchanged) | a81a875b6e2e8061662563edc56520bcaef5eded7cb81b923fe9e7cdce0c9c5a |
| FRESH1/DATA/N1_test.jsonl | d1798306dc22f0c9833b16b6dc63f9f7d7ce6f99d7419be26fdcb49bf6f38119 |
| FRESH1/DATA/N1_test_twins.jsonl | 83f0697f90e2b25cfa9a4d4a02a5da7b9db2f2eb0bdcdebe6faa2be9b98cfeb9 |
| FRESH1/DATA/N1_train.jsonl (copy of DATA/N1_train.jsonl) | ce1e0d3293b49532b7c701e2b2b124b1f0f6b7138b04b365b815fae78699a4d1 |
