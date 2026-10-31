# MT-SUBJ-v2-CLEAN — generator amendment (FROZEN before implementation)

**Owner approval:** 2026-10-31 (after `879ce1b`), §1–§5.

**Freeze.** This document is committed before:
- any v2 generator code;
- any gate code;
- any audit output.

It is not edited after results are seen. Later corrections are appended as dated addenda that are marked as post-result.

## 1. Why: the v1 shortcuts

**v1** = `EVOLUTION/GEN3/mt_subj.py`, `example()`, sha256 `c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9`, introduced in `ae13763`. It is frozen as **MT-SUBJ-v1**, status **SHORTCUT_CONTAMINATED**, and is never modified.

**S1, global verb-count shortcut (W25, measured).**
- Distractor verbs are uniform over `sckrpnw`. The relevant row's verb is always the label verb, which is in `sck`.
- So the label class has one extra expected occurrence among the 30 verbs.
- The COUNT rule gives far AUC 0.682 and far acc 0.488 (`GEN3/A3B_READOUT_ANALYSIS.json`).

**S2, query bypass in "hard" items (H59; design review, not yet measured).**
- In hard items, all 29 distractor targets are near-misses of x: each shares exactly one positional letter with x.
- So x = (the modal first letter of the targets, the modal second letter of the targets). The evidence row can be found **without the query**.
- This also means the A3b query-shuffle probe could not detect retrieval on half of the items.
- The gate (§6) measures S2 on v1 as part of its positive control.

**S3, subset-conditioned candidate leak (design review of a naive fix).**
- A naive fix for S2 adds decoy "centres", targets that also have near-miss distractors.
- If their distance bands are drawn independently of x's band, then within the far subset the centre in the far band is more often x.
- A model with a positional prior would then gain far AUC and lose near AUC. Far AUC is the primary metric of LD-MT, so this is a metric-level shortcut.
- v2 prevents it by construction (rule G3).

**Also noted (minor, v1):**
- Distractor targets and actors are drawn with replacement. x is the only target guaranteed unique, which is a weak cue for identifying candidates.
- Actors exclude only x.

## 2. Experiments affected by v1

All of these keep their frozen records. Their interpretation is **SHORTCUT_CONTAMINATED**.

| Experiment | Record |
|---|---|
| MT-SUBJ run 1 | `0ffae80`; already INVALID_IMPLEMENTATION_RUN |
| MT-SUBJ run 2b, all 8 arms incl. the query-first diagnostic H46 | `82b584d` |
| READOUT stability audit, READOUT / SF2 seeds 1–6 | `9b1df2a` |
| A3 / A3b READOUT analyses | `5549067`, `6b5156b`, `879ce1b` |
| H54 near-miss split | `6b5156b` |

Later checkpoint analyses on v1 (H51 / H54 style) are allowed only as **CONTAMINATED_BENCHMARK_DIAGNOSTIC**.

**Superseded clauses in `GEN4_HYPOTHESES.md` (`a8c1572`):**
- The LD-MT "strongest confound" clause says "distractor verbs are uniform over 7 letters, and x appears only in the relevant event and the query". It is superseded by this amendment.
- LD-MT, H45 and H52 use **MT-SUBJ-v2-CLEAN** only.
- The LD-MT anchor (+−−+) is the v2 anchor. It is not comparable to MT-SUBJ v1 numbers.
- LEARNABLE, NON_TRIVIAL, the selection rule, VALID_MT_REGIME, the escalation and all H45 / H52 falsifiers are **unchanged**.
- LD-MT data names become `GEN4-LDv2-{train,dev,test}-<cell>`.

## 3. What does NOT change

**Oracle and target definition.** The label y ∈ {0, 1, 2} = the index in `sck` of the verb of **the unique row whose target ID equals the query subject x**.

**Format:**
- 30 rows of 6 characters, actor ID (2), verb (1), target ID (2), `;`;
- then `?` and x;
- T = 183.

**Alphabet:**
- letters `abcdefghijklmnop`;
- IDS = the 240 ordered pairs of distinct letters;
- verbs `sckrpnw`;
- labels `sck`;
- the vocabulary is identical, so the models in `mt_subj.py` run unchanged.

**Distance:**
- the relevant row i has distance (T − 1) − 6i;
- near ≤ 36;
- far band as configured: A+ ≥ 90, which is the v1 default; A− ∈ [42, 84] (LD-MT factor A).

Far / near 50 / 50.

**Near-miss share:** p_hard; 0.5 is the v1 default, and 0.0 is LD-MT factor D−.

## 4. v2 generation rules (`EVOLUTION/GEN4/mt_subj_v2.py`)

The generator is split into `latent(rng, cfg)` and `render(latent, y)`. `example_v2(rng, cfg)` = draw y uniformly, then `render(latent(rng, cfg), y)`. Every rule below except the y-draw lives in `latent`.

**G1, fixed verb multiset.** Every item has exactly
- s × 6, c × 6, k × 6;
- r × 3, p × 3, n × 3, w × 3;

in total 30. V is a uniformly random permutation of this multiset. It is resampled until **both** the near band and the far band contain at least one each of s, c and k. The acceptance test does not involve y.

**G2, label placement without changing verbs.**
- Three **candidate rows** ("centres") j = 0, 1, 2. Their label verbs ℓ_j are a uniformly random permutation of (s, c, k).
- Centre 0 is the queried row: x = its target, y = index(ℓ_0).
- Each centre's row is chosen uniformly among the rows in the item's band whose verb in V is ℓ_j.
- **The verb sequence never depends on y.** For a fixed latent, changing y changes only which rows the centres occupy.
- Implementation detail: the latent stores, for each centre, a uniform u_j ∈ [0, 1) and the index into the sorted row list floor(u_j · n).

**G3, shared band.** All three centres lie in the **same** band: far with probability 0.5, otherwise near. Centres are therefore exchangeable within the far and the near subsets (fixes S3).

**G4, centre IDs.**
- x is drawn uniformly from IDS.
- Centres 1 and 2 are drawn uniformly from IDS so that the six letters of the three centres are pairwise distinct.

**G5, distractor targets.** 27 distinct IDs, none equal to a centre, drawn without replacement:
- hard (probability p_hard): 9 near-misses of each centre j, drawn without replacement from {ID : (ID[0] = c_j[0]) xor (ID[1] = c_j[1])}, excluding any ID that shares a positional letter with another centre. They are pooled and shuffled.
- not hard: uniformly from IDS \ centres.

**G6, fill.** The 27 shuffled distractor targets fill the non-centre rows in row order.

**G7, actors.** 30 distinct IDs drawn without replacement from IDS \ {all 30 targets}, assigned in row order.

**G8, output.** As v1: `(text, y, rel, far)`, with rel = centre 0's row. `meta` additionally carries hard, the centre rows and the configuration.

**Consequences (to be verified by §5 and §6, not assumed):**
- **(a)** The verb sequence, the character unigram histogram, the target multiset, the actor sequence, the set of IDs, the length and the format are **exactly identical** for one latent across y = 0, 1, 2.
- **(b)** Hence every statistic that does not match targets against x is independent of y.
- **(c)** In hard items, the three centres are exchangeable, and their verbs are always {s, c, k}. So a query-free identification of the candidate set gives chance.

## 5. Deterministic invariant tests (`EVOLUTION/GEN4/test_mt_subj_v2_invariants.py`)

Run with `python -m pytest`, or the file's `__main__`. For each of the 4 configurations (A± × p_hard ∈ {0.5, 0.0}): 300 latents (seeded `MTv2-INV-<cfg>`); render y = 0, 1, 2. **Exact** assertions:

**Format and oracle:**
- length 183;
- `;` at 6r + 5;
- `?` at T − 3;
- `;` count 30, `?` count 1;
- every verb position in `sckrpnw`;
- the oracle (the verb of the unique row whose target = x) equals y;
- exactly one row has target x.

**Identical across y** (same latent):
- the verb sequence;
- s / c / k counts = 6, 6, 6; r / p / n / w = 3 each; 30 verbs in total;
- the character unigram histogram;
- the target multiset;
- the actor sequence;
- the number of distinct IDs;
- the query string;
- far / hard;
- the set of label verbs at the centre rows = {s, c, k}.

**Structure:**
- all 30 targets distinct;
- actors distinct and disjoint from targets;
- all centres in the item's band;
- band membership of rel: far ⇔ (T − 1) − 6·rel within the far band; otherwise ≤ 36;
- the centres' 6 letters distinct;
- hard ⇒ every non-centre target is a near-miss of exactly one centre and shares no positional letter with the others.

**Determinism and stability of v1:**
- the same seed gives the same text;
- `example_v2` equals `render(latent, y)` for the drawn y;
- `mt_subj.py` sha256 equals the frozen v1 hash.

**Any failure → IMPLEMENTATION_BUG.** The code is fixed to match this document, the failure is recorded, and the tests are rerun. The design in §4 is not changed.

## 6. GENERATOR_SHORTCUT_GATE (architecture-independent, data only, no model)

**Code:**
- `EVOLUTION/BENCH_GATE/gate_core.py`: generic AUC, logistic regression, CART tree and PASS / BLOCK logic;
- `EVOLUTION/GEN4/mt_gate.py`: MT features.

**Splits.** For each configuration, a fit split of 20,000 items (`MTv2-GATE-<cfg>-fit`) and an eval split of 20,000 items (`MTv2-GATE-<cfg>-eval`). The v1 control uses `mt_subj.example(random.Random("MTv1-GATE-fit" / "MTv1-GATE-eval"), False)`.

**Metric.** Macro one-vs-rest AUC over the 3 classes on the **eval** split. Scores are s_c = score_c − logsumexp(the other scores), with the same definition as FAR-EVIDENCE AUC; ties count 1/2. Subsets: **far**, **all**, and **hard** (the hard subset only when p_hard > 0).

**Feature families** (each computed from the text only):

| Family | Contents | Taxonomy |
|---|---|---|
| VERBCOUNT | counts of the 7 verbs | global-count, class-frequency |
| UNIGRAM | counts of the 25 characters (whole text) | global-count, bag-of-symbol |
| BIGRAM | 25 × 25 adjacent-character counts | local, repeated-template |
| STRUCT | `;` count, `?` count, `?` index, length, row count, hard flag, far flag | formatting, length, metadata |
| POSVERB | one-hot of the verb at each row (30 × 7) | positional |
| IDFREQ | query-free: per letter, frequency as target-first / target-second / actor-first / actor-second (64); max of each; distinct-target count; distinct-actor count | ID |
| QUERYID | uses x, no verbs: number of times x occurs as target / actor; number of targets sharing x[0] in first position or x[1] in second; the evidence row index (one-hot 30) and its distance | ID-position, evidence-position |

**Probes:**
1. **R_COUNT (PRIMARY):** score_c = the count of verb c (c ∈ s, c, k).
2. **R_QFREE_MODE (S2):** x̂ = (the modal target first letter, the modal target second letter), ties broken by `random.Random("gate-tie")`. If a row has target x̂ and its verb is in `sck`, that class scores 1 and the others 0. Otherwise all scores are 0.
3. **LR_<family>:** multinomial logistic regression on each family separately (7 probes).
4. **LR_ALL:** logistic regression on VERBCOUNT + UNIGRAM + BIGRAM + STRUCT + POSVERB + IDFREQ.
5. **TREE3_LF / TREE5_LF:** CART on VERBCOUNT + UNIGRAM + STRUCT + IDFREQ + POSVERB, depth 3 and depth 5.
6. **TREE5_Q:** CART on QUERYID + STRUCT, depth 5.

QUERYID is never combined with POSVERB, because their interaction is the task itself (the verb at the evidence row).

- **Logistic regression:** features standardised on the fit split; L2 1e-3; Adam lr 0.05; 400 full-batch steps; numpy; deterministic.
- **CART:** Gini; min leaf 50; scores = log of the Laplace-smoothed leaf class frequencies.

**PASS / BLOCK (frozen):**
- **PASS_probe** ⇔ eval macro AUC < **0.52** on every subset (far, all, and hard where present).
- **Configuration PASS** ⇔ every probe passes. The **primary** condition is R_COUNT far AUC < 0.52.
- **Otherwise BLOCK_GENERATOR_SHORTCUT** for that configuration, listing the failing probes.
- **MT-SUBJ-v2-CLEAN PASS** ⇔ all 4 configurations PASS.
- **The threshold is never lowered.**

**Controls (frozen):**
- **POSITIVE_CONTROL:** the gate on v1 must give BLOCK through R_COUNT (expected from W25). If not → GATE_INSENSITIVE = IMPLEMENTATION_BUG; stop.
  - R_QFREE_MODE on v1 hard items is **reported**: it is the measurement of S2 and H59. It is not a gate condition.
- **NULL_LABEL control:** the default v2 configuration with eval labels randomly permuted (`random.Random("gate-null")`). Every probe must PASS. If not → a pipeline leak = IMPLEMENTATION_BUG.
- **ORACLE sanity:** the oracle rule must have accuracy 1.0 on every configuration and on v1, showing that the task is solvable and the oracle is unchanged.

**Outcomes:**
- **PASS** → `MT_SUBJ_V2_AUDIT_FREEZE.md` records the hashes (§7). Only then LD-MT / H45 preparation.
- **BLOCK caused by a design flaw** → stop and report to the owner (owner rule: "MT-SUBJ-v2でもshortcutを除去できない"). No threshold change and no silent v3.
- **BLOCK caused by code ≠ this document** → IMPLEMENTATION_BUG: fix, record, and rerun the whole gate. The old output is kept and renamed `*_INVALID_<reason>.json`.

The gate output `GEN4/MT_SUBJ_V2_GATE_RESULTS.json` is written once; the script refuses to overwrite.

## 7. Versions, seeds and hash artifacts

**Versions and seeds:**
- Generator version strings: `MT-SUBJ-v1` (frozen) and `MT-SUBJ-v2-CLEAN`.
- Generator seeds:
  - invariant tests: `MTv2-INV-<cfg>`;
  - gate: `MTv2-GATE-<cfg>-{fit,eval}`, plus `MTv1-GATE-{fit,eval}`, `gate-tie`, `gate-null`;
  - LD-MT data: `GEN4-LDv2-{train,dev,test}-<cell>`.
- Configuration names: `Aplus_h50` (default = the LD-MT anchor data), `Aplus_h00`, `Aminus_h50`, `Aminus_h00`.

**Recorded at the audit freeze** (sha256):
- `mt_subj_v2.py`;
- `test_mt_subj_v2_invariants.py`;
- `gate_core.py`;
- `mt_gate.py`;
- `MT_SUBJ_V2_GATE_RESULTS.json`;
- per configuration, the eval-split fingerprint: sha256 over `text + "\t" + str(y) + "\n"` for every item;
- the v1 `mt_subj.py` sha256, which must still be `c5e17555…`.

**Any change to `mt_subj_v2.py` after the freeze** creates a new version string and needs a new gate run.
