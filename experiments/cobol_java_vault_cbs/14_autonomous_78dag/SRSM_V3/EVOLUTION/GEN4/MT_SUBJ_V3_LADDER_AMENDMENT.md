# MT-SUBJ-v3-LADDER — H61 × H63 positive-control ladder: cards, generator amendment and design matrix (FROZEN before implementation)

**Owner approval:** 2026-10-31, after LD-MT `NO_LEARNABLE_REGIME_AT_BUDGET` (`e473aaf`).

**Freeze.** This document covers PCL-01 to PCL-03. It is committed before any v3 code, gate output or training. It is not edited after results; dated post-result addenda only.

**Objective.** *Find the simplest clean condition under which T_GLOBAL begins to learn.* Estimate:
- the candidate-row count at which learning fails;
- whether atomic IDs unlock learning;
- their interaction.

This is not an architecture comparison.

## 1. Hypothesis cards

| Field | H61, candidate-row ladder | H63, atomic ID representation |
|---|---|---|
| Observed weakness | W16 on v2: LD-MT 0/8 + escalation; dev loss ≈ ln 3; near not learned either | same |
| Causal hypothesis | With 30 candidate rows, a random-init model never finds the x ↔ target match by chance, so no gradient reaches the matching circuit. With few candidates it does. | 2-character IDs make matching a bigram-composition problem (two hops). Atomic IDs make it a one-hop token match. |
| Expected signature | far AUC decreases with N. There is a transition N* between LEARNABLE and NOT_LEARNABLE. | At equal N, atomic ≥ 2-character. The transition N* is larger for atomic. |
| Falsifier | far AUC shows no decrease from N = 4 to N = 30 (all cells within 0.05), **or** N = 4 is NOT_LEARNABLE for both representations | atomic is not higher than 2-character by ≥ 0.05 far AUC at any N where either is ≥ MARGINAL; **or** both are NOT_LEARNABLE everywhere |
| Strongest confound | Fewer candidates also means fewer tokens → controlled: T = 183 and every position / distance band is identical in every cell, and absent rows are padding rows. | Vocabulary size changes → controlled: one shared vocabulary for all cells, so the model and parameter count are identical. |
| Classification | descriptive diagnostic (positive control); never a capability claim | same |

## 2. Generator amendment — MT-SUBJ-v3-LADDER (`EVOLUTION/GEN4/mt_subj_v3.py`)

**Unchanged from v1 / v2:**
- **Oracle:** the label y = the index in `sck` of the verb of the unique **event row** whose target ID equals the query subject x.
- 30 row slots of 6 tokens; query at the end; **T = 183**.
- Distance of slot i = (T − 1) − 6i. Near ≤ 36 (slots 25–29); far band A+ ≥ 90 (slots 0–15), the v1 / v2 default.
- Far / near 50 / 50.
- Labels `sck`; distractor verbs from `sckrpnw`.
- The v2 principles:
  - three exchangeable centres in one shared band;
  - centre verbs a permutation of (s, c, k);
  - centre 0 is the queried row;
  - all targets distinct;
  - actors distinct and disjoint from targets;
  - latent / render split.

**Factor A — candidate rows N ∈ {4, 8, 16, 30} (event rows).**
- 3 centres plus N − 3 distractor event rows.
- The other 30 − N slots are **padding rows** `-----;` (6 tokens).
- Centres take 3 distinct slots drawn uniformly in the item's band.
- Distractor rows take N − 3 slots drawn uniformly from the remaining slots, in any band.

**Factor B — ID representation:**
- **CHAR:** an ID is 2 letter tokens, as in v1 / v2. Row = actor0, actor1, verb, target0, target1, `;`. Query = `?`, x0, x1.
- **ATOM:** an ID is one token `<ab>` (240 atomic tokens). Row = `<A>`, `_`, verb, `<C>`, `_`, `;`, where `_` is a filler token, so the positions are identical to CHAR. Query = `_`, `?`, `<x>`. x is at T − 1 in both.

**Distractor verbs.** A fixed multiset per N, identical in every item: the first N − 3 characters of `"sckrpnw" * 4`, shuffled per item.
- s / c / k counts are therefore label-independent and constant within each N.
- Centre verbs are always {s, c, k}.

**Near-miss share.** Fixed at **0.0** in every cell. "Near-miss" has no meaning for atomic IDs, and factor D was not informative (H54 falsified). So distractor targets are uniform without replacement from IDS \ centres.

**Centres.** As v2 G4: letters pairwise distinct. Kept for CHAR; harmless for ATOM.

**Tokens and vocabulary.** One shared vocabulary for all cells:
- the v1 characters `abcdefghijklmnop` + `srw` + `;?`;
- plus `-`, `_`;
- plus 240 atomic tokens.

Items are token lists.

**Extra gate configurations.** Gate configs = N ∈ {4, 6, 8, 12, 16, 23, 30} × {CHAR, ATOM} (14 configs). The midpoints are gated now, so that the boundary search (§5) needs no new gate.

## 3. Shortcut gate (Constitution §38 / §38.1 / §38.2; `EVOLUTION/GEN4/mt_gate_v3.py`, numpy only, no model)

**Splits:** per config, fit 20,000 (`MTv3-GATE-<cfg>-fit`) and eval 20,000 (`MTv3-GATE-<cfg>-eval`). Metric and subsets (far, all): as the v2 gate.

**Feature families** (token level):

| Family | Contents |
|---|---|
| VERBCOUNT | verb histogram incl. label-class counts |
| UNIGRAM | token counts, with atomic IDs bucketed by hash to 64 |
| BIGRAM | adjacent-token counts hashed to 2,048 |
| TRIGRAM_SEL | selected trigrams (prev, centre, next) centred on every verb, `?`, `;` and padding token, hashed to 2,048 |
| STRUCT | counts of `;`, `?`, `-`, `_`; padding-row count; event-row count; length; query index |
| POSVERB | slot × {7 verbs, padding} one-hot |
| ZONEVERB | verb histogram per near / middle / far zone |
| IDFREQ | query-free ID histogram: actor IDs and target IDs, hashed to 64 each; maxima; distinct counts; for CHAR also the letter-position frequencies |
| QUERYID | uses x, no verbs: occurrences of x as target / actor; the evidence slot one-hot and its distance |

**Rules:**
- R_COUNT (primary): s / c / k counts;
- R_QFREE_MODE: modal target letters (CHAR) or the modal target ID (ATOM).

**Classifiers:**
- LR per family;
- LR_ALL (all except QUERYID);
- **LR_NGRAM** (BIGRAM + TRIGRAM_SEL, the local n-gram classifier);
- TREE3 / TREE5 on VERBCOUNT + UNIGRAM + STRUCT + IDFREQ + POSVERB + ZONEVERB;
- TREE5_Q on QUERYID + STRUCT.

QUERYID is never combined with verb or position families.

**PASS / BLOCK (frozen):**
- PASS_probe ⇔ eval macro AUC < **0.52** on far and all. The cell's learnability bar is 0.65 and the marginal bar 0.60, so the margin is ≥ 0.08 (§38.2).
- A config with any failing probe → **BLOCK**: that cell is not trained.
- Any BLOCK is "an unexpected shortcut in H61 / H63" → owner (stop condition).

**Controls:**
- v1 positive control must BLOCK;
- NULL_LABEL (default config N = 30 CHAR, permuted eval labels) must PASS;
- oracle accuracy 1.0 on every config.

**Invariant tests** (`test_mt_subj_v3_invariants.py`): exact assertions per config, as for v2:
- the token sequence apart from centre placement;
- the verb sequence;
- the token histogram;
- the target multiset;
- the actor sequence;
- the padding slots;
- length;
- the query.

All of these must be identical across y for one latent. Also checked: the oracle = y, the band, distinctness, and the fixed verb multiset per N.

## 4. Design matrix and fixed conditions (PCL-03)

| Cell | N | Representation |
|---|---|---|
| L04C | 4 | CHAR |
| L04A | 4 | ATOM |
| L08C | 8 | CHAR |
| L08A | 8 | ATOM |
| L16C | 16 | CHAR |
| L16A | 16 | ATOM |
| L30C | 30 | CHAR |
| L30A | 30 | ATOM |

**Fixed for all cells** (owner §2):
- T_GLOBAL, as in `GEN3/mt_subj.py` `Net("TG")`: d 64, 2 layers, 4 heads; the embedding table is the shared v3 vocabulary;
- AdamW lr 3e-4, betas (0.9, 0.95), wd 0; batch 16; clip 1.0;
- **131,072 training items; 12,000 steps** (= the largest LD-MT phase-1 budget);
- no curriculum; no auxiliary loss;
- the same label and oracle;
- model seed 1.

**Data seeds:** `MTv3-{train,dev,test}-<cell>`. Dev-eval has 2,000 items. The test split is generated and fingerprinted, not evaluated.

**Primary and classification (existing definitions, unchanged):**
- the primary response is far AUC on dev-eval at the final checkpoint, with a bootstrap CI (far items, 2,000 resamples, seed 20263601);
- **LEARNABLE:** far AUC ≥ 0.65 and LB > 0.55 and far max predicted-class share < 0.90 (the LD-MT definition);
- **MARGINAL:** not LEARNABLE, and far AUC ≥ 0.60, LB > 0.52, share < 0.90 (the existing DOE-L MARGINALLY_LEARNABLE bars);
- **NOT_LEARNABLE:** otherwise.

Near AUC is reported.

**DOE outcome:**
- ≥ 1 LEARNABLE cell → **POSITIVE_CONTROL_REGIME_FOUND**;
- 0 LEARNABLE → **REPRESENTATION_SIMPLIFICATION_INSUFFICIENT**. MARGINAL cells are reported.

## 5. Boundary search and replication (mechanical, bounded)

**PCL-08 boundary search.** For each representation, find the adjacent pair (N_i LEARNABLE, N_{i+1} not LEARNABLE) in 4 → 8 → 16 → 30. Run the gated midpoint (6, 12 or 23), seed 1, once. That is at most one midpoint per representation.
- **N\*(rep)** = the largest LEARNABLE N.
- **Representation transition:** for each N, CHAR vs ATOM class.
- Nothing returns to 30 / CHAR in one step.

**PCL-09 replication.** Seeds 2 and 3 in the **hardest LEARNABLE cell**: the largest N, with CHAR preferred over ATOM at equal N. Data unchanged.
- **Reproduced** ⇔ both seeds LEARNABLE.
- Otherwise → owner ("positive-control でも 3 seeds 再現不能").

**PCL-10.** If 0 LEARNABLE → design the H60 / H64 DOE (a separate card, frozen before running). H62 comes last.

## 6. Compute

T = 183 in every cell; TG ≈ 0.05 s / step measured in LD-MT. 12,000 steps ≈ 10–12 min per cell:
- 8 cells ≈ 1.5 h;
- up to 2 midpoints and 2 replications ≈ +45 min.

One lane, ≈ 0.7 GB.
