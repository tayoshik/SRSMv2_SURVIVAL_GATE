# MT-SUBJ-v2-CLEAN — audit freeze (amendment §6–§7)

**Verdict.** `MT_SUBJ_V2_GATE_RESULTS.json` reports **MT-SUBJ-v2-CLEAN PASS**:
- all 4 configurations PASS;
- all controls behave as frozen.

It was produced by one run of `mt_gate.py` on the code committed in `c2905e1`.

## Results (eval split, N = 20,000 per configuration; threshold 0.52, frozen)

| Configuration | PASS | R_COUNT AUC (far / all / hard) | R_QFREE_MODE AUC (far / all / hard) | Largest AUC over all probes and subsets |
|---|---|---|---|---|
| Aplus_h50 (default, LD-MT anchor) | yes | 0.500 / 0.500 / 0.500 | 0.499 / 0.501 / 0.502 | 0.505 (LR_IDFREQ, hard) |
| Aplus_h00 | yes | 0.500 / 0.500 / — | 0.495 / 0.496 / — | 0.508 (LR_ALL, all) |
| Aminus_h50 | yes | 0.500 / 0.500 / 0.500 | 0.499 / 0.500 / 0.498 | 0.507 (LR_UNIGRAM, all) |
| Aminus_h00 | yes | 0.500 / 0.500 / — | 0.496 / 0.496 / — | 0.508 (LR_IDFREQ, far) |

R_COUNT is exactly 0.5: the verb counts are identical in every item (rule G1).

## Controls

**POSITIVE_CONTROL (v1): BLOCK, as required.** 27 failing probe × subset entries:
- R_COUNT: far 0.659, all 0.662, hard 0.664;
- R_QFREE_MODE: far 0.844, all 0.845, **hard 1.000**;
- also failing: LR on verb counts, unigrams, bigrams and positional verbs; LR_ALL; both label-free trees.

The QFREE result is the measurement of **S2 / H59**. It is confirmed: v1 hard items are solvable **without the query**, by finding x as the modal target letters.

**NULL_LABEL: PASS.** The largest AUC is 0.510.

**ORACLE: accuracy 1.0** on v1 and on every v2 configuration. The oracle is unchanged and the task is solvable.

## Disclosures

**A v1-only smoke run was made before the gate run** (N = 2,000, pipeline check). It looked at v1 only, never at v2. Its numbers are not used.

**Implementation conformance note (G2).**
- The amendment describes the centre labels as a random permutation ℓ with y = index(ℓ_0).
- The code draws y after the latent and swaps the label verb into centre 0 (`render`).
- Both give: centre 0's label uniform, and the decoys get the other two labels in uniformly random order. The distributions are identical.
- The invariant tests check the `example_v2` == `render(latent, y)` path.

## Hashes (sha256, working copy, LF line endings)

| Artifact | sha256 |
|---|---|
| `mt_subj_v2.py` | `451caf5c7696dbd256a2f52f1f895d7191c8a68bbab26cf999737f3bef5913a9` (git blob `818075e7`) |
| `test_mt_subj_v2_invariants.py` | `5b7a4968551f83268808f6b072f30cfa0d76eab5f80ed730af658eeebbf16245` |
| `BENCH_GATE/gate_core.py` | `e4a2235ef8f65eaf3da98e64cac0024bbb4a5167ed3c62a9b463823225ec0f3d` |
| `mt_gate.py` | `365ce16f36b74976027392d6ee9b80e3858d7aea4fa25a36cf8c70d89ae09b6d` |
| `MT_SUBJ_V2_GATE_RESULTS.json` | `98b24d66f73b21f85b553316ddacfc4e983803ddea0b73b2265ec8d123b9b068` |
| v1 `GEN3/mt_subj.py` (unchanged) | `c5e17555b397987dea85ea543e75c7886e5b595a9ff022144b6fb570476381b9` |

**Eval-split fingerprints** (text + TAB + y + NL):

| Configuration | Fingerprint |
|---|---|
| Aplus_h50 | `0c8a46316382e637a8e5d8feec147de60373cbc89c776f24a1cc993909c769a2` |
| Aplus_h00 | `2f4ee7b56391e0201de040166f553373eac400fabaec35baaf85cc7cd6ff91cf` |
| Aminus_h50 | `80741b4b9aac3c457876abcf7b047a8c0c9e95c2517dd61d2df856b4321538f5` |
| Aminus_h00 | `95f59a2bfb82c5f18d75d984db7f806d97871dba6dd69ce4b34bc738e6426dbe` |

**Freeze rule.** Any change to `mt_subj_v2.py` creates a new version string and requires a new gate run.

## What this does and does not establish

**It establishes:**
- No tested label-free statistic, and no query-free solver, predicts the v2 label: verb counts, unigrams, bigrams, structure, positional verbs, ID frequencies, query-ID positions, logistic regression and shallow trees.
- The oracle is unchanged.

**It does not establish:**
- that v2 is learnable. That is LD-MT (Priority 2).
- that no shortcut exists outside the tested probe classes. For example, deep non-linear combinations would be detected only through a T_LOCAL / model-level check. The LD-MT NON_TRIVIAL rule (the T_LOCAL control) remains in force.
