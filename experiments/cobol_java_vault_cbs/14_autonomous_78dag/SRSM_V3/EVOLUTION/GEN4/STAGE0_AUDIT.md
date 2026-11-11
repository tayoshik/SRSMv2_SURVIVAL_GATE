# Stage-0 audit (no compute budget part): facts, re-tabulation, shortcut table

**Basis.** Owner-forwarded `SF2_next_series_direction_discussion.md` (2026-11-11), integrated conclusion, "Claudeが自律実行してよい事項" items 1–4. No training.

**Forward used.** `stage0_audit.py` (517 s, CPU). It ran forward passes on the existing S1 checkpoints for the near re-tabulation (item 2), because no per-item near predictions were saved. This is disclosed here. The forward-only items 5–8 of the conclusion (E2 query switch, counterfactual harness, PC-SHIFT1 unit tests, row-side probes, profiling) wait for the stage-0 budget approval (owner item 5).

**Results.** `RESULTS_STAGE0/STAGE0_AUDIT.json`.

## 1. Facts checked in code and logs

| Question | Answer | Source |
|---|---|---|
| Bypass implementation: are the forced weights fixed? | **No.** Forced positions enter the top-k via a +1e9 candidate bonus (selection only). Their attention weight is still computed from q·k plus the salience bias, like any selected key, then multiplied by 1 instead of σ(gate). | `h99_prep.py` `fwd` |
| E2 weights | Same as above: the two forced rows get q·k-dependent weights. **The 50 / 50 in E2 is not forced by the implementation.** | as above |
| Are the 3 centre verbs always distinct? | **Yes.** Centre slot k carries verb lab[k], and lab is a permutation of s/c/k. So a query-independent answer gives triple = 0 exactly. | `mt_subj_v3.py` `render`, `mt_subj_v3d2l.latent` |
| Local window unit | Tokens: the window is 16 positions, so the local band is distance 0–15. The near band (distance 8–32) extends past it. SF2's near route, with the gate closed, is 2-layer local relay plus the state channel. | `mt_subj.py`, `srsm_sf2_attention.py` |
| TG position code | Learned absolute position embedding (`nn.Embedding(T, d)`); causal full softmax. | `mt_subj.py` `Net` |
| TG past runs vs planned conditions | Same generator (2L, gated hash), data names `MTv3d2l-train-D3-d<seed>`, and recipe (`ld_h68` with `OPT["BASE"]`: bs 16, lr 3e-4, betas (0.9, 0.95), wd 0, clip 1.0, λ = 1). Seeds 6–10. H85 ran 24k; **H86 already ran 48k**. | `ld_h85.py`, `ld_h86.py`, `ld_h6064.py` |
| Oq-m near: was forcing used in near evaluation? Was near mixed into training? | Near evaluation is natural (no forcing). Training mixed near and far items, and near items were also forced to their queried row (oq: `centre_slots[0]` in the NEAR band). | `s1_eval.py`, `s1_train.py` |

## 2. Re-tabulation of existing logs

### TG near letter use (H90, fresh near contexts, H86 48k checkpoints)

| TG seed | L1 pair (H & P2) | L2 pair (H & P1) | Triple | Accuracy H / P1 / P2 |
|---|---|---|---|---|
| 6 | 0.001 | 0.367 | 0.001 | 0.47 / 0.77 / 0.50 |
| 7 | 0.007 | 0.488 | 0.007 | 0.51 / 0.97 / 0.49 |
| 8 | 0.002 | 0.470 | 0.002 | 0.48 / 0.97 / 0.51 |
| 9 | 0.000 | 0.448 | 0.000 | 0.47 / 0.95 / 0.52 |
| 10 | 0.001 | 0.085 | 0.000 | at chance |

SF2 H88 for reference: L1 0.50–0.52, L2 0.50–0.52, triple 0.34–0.38.

**TG does not use letter 1 even on near items**, inside or close to its own receptive field. This is the letter-2-only pattern (P1 high; H and P2 ≈ 0.5). The TG gap is therefore on the query side and is **not distance-specific**. SF2 does use both letters on near items.

### TG far learning curve (H86, D3, far AUC)

| Seed | 8k | 16k | 24k | 32k | 40k | 48k | Class at 48k |
|---|---|---|---|---|---|---|---|
| 6 | 0.486 | 0.508 | 0.546 | 0.606 | 0.623 | 0.689 | LEARNABLE |
| 7 | 0.662 | 0.868 | 0.880 | 0.900 | 0.943 | 0.940 | LEARNABLE |
| 8 | 0.485 | 0.505 | 0.721 | 0.874 | 0.885 | 0.869 | LEARNABLE |
| 9 | 0.510 | 0.504 | 0.873 | 0.872 | 0.870 | 0.881 | LEARNABLE |
| 10 | 0.499 | 0.511 | 0.504 | 0.506 | 0.512 | 0.518 | NOT_LEARNABLE |

At 24k the far score was still rising in s6 and s8. But the **48k extension already exists (H86)**: TWO_LETTER 0 / 5, and every learner is on the one-letter plateau (RL-030).

### Oq-m near collapse (S1 checkpoints, 500 near contexts, natural condition)

| Model | Same answer for all 3 queries | Near C_m (mean / min_q) | Triple (single) | Role-balanced accuracy |
|---|---|---|---|---|
| Oq s10 | **0.546** | −0.025 / −0.069 | 0.002 | 0.465 |
| Oq s11 | **0.528** | −0.028 / −0.062 | 0.000 | 0.467 |
| sham s10 | 0.056 | 0.511 / 0.481 | 0.384 | 0.746 |
| sham s11 | 0.060 | 0.516 / 0.502 | 0.366 | 0.741 |

Oq-m gives the same answer to all three queries in about half of the near contexts, and its near C_m is about 0 (slightly negative). This fits a **largely query-insensitive** output on near items (the ChatGPT reading). The exact cause is not established. It is recorded as "near ability lost (cause not established)".

## 3. Shortcut table (real D3 far items, 1,000 contexts; no model)

| Policy | Mean C_m | **min_q C_m** | Triple (single eval) | Triple (all 6 permutations) | L1 pair | L2 pair | Same answer for 3 queries |
|---|---|---|---|---|---|---|---|
| Perfect 2-letter matcher | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| Letter 1 only, random tie | 0.336 | 0.003 | 0.259 | 0.001 | 0.533 | 0.259 | 0.000 |
| Letter 1 only, fixed tie | 0.333 | −0.008 | 0.000 | 0.000 | 0.496 | 0.000 | 0.000 |
| Letter 2 only, random tie | 0.335 | −0.007 | 0.257 | 0.000 | 0.257 | 0.518 | 0.000 |
| Letter 2 only, fixed tie | 0.333 | −0.024 | 0.000 | 0.000 | 0.000 | 0.512 | 0.000 |
| Query-ignoring (always row H) | −0.333 | −1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| Fixed label | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |

**Consequences for the next card:**
- **Mean C_m is not a valid primary metric.** One-letter policies score 0.33 on it, above the earlier δ = 0.10.
- **min_q C_m separates them.** All shortcuts score ≤ 0.003; the matcher scores 1.0.
- **Single-eval triple is not sufficient alone.** One-letter policies with a random tie-break score about 0.26, far above the 1/27 null.
- **Triple over all 6 permutations is also near 0 for every shortcut.** It is a candidate second primary measure.
- **Copying a supplied row** applies only in forced conditions. In the natural condition it is not a policy, so it is covered by the E1 / E2 checks, not by this table.
- For reference, SF2 sham near shows min_q C_m 0.48–0.50 and triple-over-permutations 0.26–0.32: genuine two-letter use at near distance.

## 4. Applying the branch rule (owner item 6, pending approval)

| Condition in the rule | Finding |
|---|---|
| TG far clearly rising at 24k → extend TG to 48k | Rising at 24k in s6 and s8, **but the 48k extension was already run (H86): 0 / 5 TWO_LETTER, one-letter plateau.** A new 48k run would repeat H86. |
| TG not rising, and TG does not use letter 1 even near → PC-SHIFT1 | TG does not use letter 1 near (4 / 5; s10 at chance). |
| TG uses both letters near → re-examine direction | Not the case. |

**Reading.** The only new option the rule leaves is **PC-SHIFT1**. This is Claude's reading of the rule, and the owner approves the branch.

## 5. Stage-0 forward results (owner-approved budget; `stage0_fwd.py`, `RESULTS_STAGE0/STAGE0_FWD.json`, 693 s)

**Run note.** The first run stopped in its unit-test setup (a token-indexing bug in the test code). Nothing was written. It was fixed and rerun.

**PC-SHIFT1 unit tests: PASS.**
- Identity to TG at W_prev = 0: max difference 0.0.
- Causality: positions before a changed token are unchanged (0.0).
- The shift input is exactly x_{t−1}, with zeros at t = 0.
- W_prev gets a gradient at init (max 0.006 and 0.004).
- The init equals TG apart from the shift weights.

The qkv variant (added below) passed the same identity and causality checks in a separate smoke check.

**Profiling.**

| Model | Seconds per update | 24k estimate |
|---|---|---|
| TG | 0.048 | 0.32 h |
| PC-SHIFT1 | 0.050 | 0.33 h |

This is much faster than the 2 h per run assumed from SF2.

**Harness check on shortcut policies.**

| Policy | min_q C_m | disc_H_P1 | disc_H_P2 |
|---|---|---|---|
| Matcher | 1.0 | 1.0 | 1.0 |
| Letter 1 only | −0.002 | 0.50 | 1.0 |
| Letter 2 only | 0.003 | 1.0 | 0.50 |
| Query-ignoring | −1 | 0.5 | 0.5 |

**TG H85 at 24k, natural far (500 contexts).**
- Learners s7 and s9: disc_H_P1 0.98, disc_H_P2 0.50, L2 pair 0.47–0.50, L1 pair ≤ 0.004, triple over permutations 0.
- s6 and s8: partial.

This is exactly the letter-2-only pattern, so the harness identifies it.

**E2 query switch (S1 Oq-m; the same two centre rows forced while the query switches; 300 contexts).**
- The follow rate of the queried row is 0.48–0.52 for every pair (H+P1, H+P2, P1+P2) in both seeds.
- The switch effect is between −0.008 and +0.010.

So the reader does not respond to the query at all, not even through letter 2. COPY holds with the pair breakdown.

**Row-side probes (descriptive): from a D3-band row's D position, decode its C letter, D letter and verb.**

| Model | Block-1 input C / D / verb | Final C / D / verb |
|---|---|---|
| TG H85 s6–9 | **0.08–0.09** / 1.00 / 0.19–0.82 | 0.06–0.09 / 1.00 / 0.26–0.77 |
| SF2 H88 s6–9 | 0.29–0.72 / 1.00 / 0.41–0.56 | 0.16–0.29 / 1.00 / 0.51–0.58 |

Chance is 0.0625 for C and D, 0.14 for the verb.

**TG's key-side representation at the row's D position does not contain the row's first ID letter.** The two-letter gap in TG is on both sides:
- the query does not carry letter 1 (§2);
- the row key does not carry C.

A shift that reaches only the query might therefore not be enough.

**Design consequences for the development card:**
- Add a second variant whose one-token shift feeds q, k and v (`shiftqkv`).
- Run 48k instead of 24k: per-run cost is about 0.7 h, and TG onset was 8k–24k.
- Both changes stay inside the owner-approved development budget (about 5 h normal).
