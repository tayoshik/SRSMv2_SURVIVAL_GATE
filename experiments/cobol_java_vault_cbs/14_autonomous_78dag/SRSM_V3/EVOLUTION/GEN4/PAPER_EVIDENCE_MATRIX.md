# Paper evidence matrix: two-letter far matching (PC-SHIFT1 positive, SF2 negative)

Date: 2026-11-24. Owner approval 2026-11-24: read, compare and organise existing evidence; add this file; append one ledger row.
Not allowed and not done: changing results, DOEs, thresholds, verdicts; new training; SF2 restart; (a+b) runs; filling in numbers without a source; calling anything "reproduced".

Ledger read: `EVOLUTION/RESEARCH_LEDGER.md`, sha256 `7389c5598ef35d24…`, at commit `9243185`.
This file supersedes the "Claude report only" status of the external kit `SRSM_Ledger_Evidence_Audit_20261124.zip` (`PAPER_EVIDENCE_MATRIX_JA.md`, `CLAIM_REGISTER.json`). The kit's own script was not run (execution of the downloaded script was refused by the tool policy); the equivalent row and path check was done with local commands.

## 1. Evidence levels used here

| Level | Meaning |
|---|---|
| **J** | Numbers re-read in this audit from the result JSON named in the row; they agree with the ledger. |
| **L** | Ledger row present, referenced result `.md` and result directory present; numbers taken from the ledger, not re-read from JSON in this audit. |
| none of the above | Not claimed. |

No result was recomputed, no model was re-run. "J" means "the stored evaluation output says this", not "independently reproduced".

## 2. Claim matrix

| # | Paper chapter | Claim (scope as registered) | RL | Level | Source (sha256 prefix) | Numbers |
|---|---|---|---|---|---|---|
| C1 | Task | MT-SUBJ-v3-DIST-2L: centre ids share letters, so one query letter does not identify the row; one-letter matching is capped at 2/3 | RL-029 | L | `mt_subj_v3d2l.py` (`6bd6734e`), `H85_VERDICT.md` | one-letter ceiling 2/3 (RL-029) |
| C2 | Plain TG fails | TG reaches LEARNABLE but not TWO_LETTER; every learner matches query letter 2 only | RL-029, RL-030 | L | `H85_VERDICT.md`, `H86_VERDICT.md` | D3 TWO_LETTER 0/5 at 24k and 0/5 at 48k; D5 same. **Same five seeds (s6–s10) at two budgets, not ten independent runs.** Two D3/D5 learners exceed the ceiling at 48k (full 0.78) but stay below the 0.80 bar |
| C3 | Positive control, development | Causal one-token shift on TG (PC-SHIFT1) produces far two-letter matching on 2L D3 | RL-050 | J | `RESULTS_L1/L1_DEV_EVAL.json` (`b20547e0`) | outcome `D1_PROMISING`. Far min_q C_m [95 % CI]: shiftqkv s20 0.980 [0.969, 0.986], s21 0.974 [0.964, 0.984]; shiftq s21 1.000; **shiftq s20 0.156 [0.105, 0.169] (labelled PROMISING by the dev rule but far-partial; near 0.026)**; TG s20 −0.022. So "4/4" is the dev-label count, not "4/4 far two-letter" |
| C4 | Positive control, confirmation | shiftqkv reaches the registered far criteria on new seeds | RL-051 | J | `RESULTS_L1C/L1_CONFIRM_EVAL_A.json` (`e1671e89`) | `k_far_pass` = 3 of 4. Far min_q C_m [LB]: s30 0.998 [0.996], s31 0.999 [0.997], s33 0.977 [0.964]; s32 0.460 [0.434], triple 0.003. TG s30 −0.006, s31 −0.030 (disc H/P2 ≈ 0.50) |
| C5 | Shortcut checks | The passing shiftqkv runs follow row content and query, not position, extra one-letter competitors or T5-type leakage | RL-053 | J | `RESULTS_E0/E0_RESULT.json` (`b739c278`) | E0_PASS far and near: s20, s21, s30, s31, s33 (5/5). Fail: shiftqkv s32 (T2, T4a, T4b), TG s30, s31, s20. Reload repeat identical; code hashes in the file match current `l1_model.py` (`ab548d2d`) and `mt_subj_v3d2l.py` |
| C6 | SF2 far path silent | SF2's far keys carry little weight at the decision position; selection inconsistent | RL-033, RL-037 | L | `H88_VERDICT.md`, `H91_VERDICT.md`, `RESULTS_H91/H91_ANALYSIS.json` (`0c840840`) | H88: SF2 TWO_LETTER 0/4, NOT_LEARNABLE 0/4 (far AUC 0.487–0.500). H91: far-key weight share 0.023–0.037 (layer 1), band share moves inconsistently |
| C7 | SF2 readout | Far content does not reach the decision in usable form, even when an inference oracle supplies the selection | RL-042 | L | `H97_RESULT.md`, `RESULTS_H97/H97_ANALYSIS.json` (`3f03301f`) | unstable 1.00 in 8/8 models with and without oracle. **Exploratory, inference-time only; not a training-time claim** |
| C8 | Query-conditioned selector | (a) query-conditioned selector + separate far normalisation, (b) q/k/v shift, B frozen: none reach the far criteria at 48k | RL-057 | J | `RESULTS_SF2P/SF2P_DEV_EVAL.json` (`ac1f7667`) | far min_q C_m −0.018 to −0.002 in all 6 runs; FAR_PASS 0/6. Near: B / (a) 0.46–0.48, (b) 0.81. (a+b) untested |
| C9 | SF2 C1 development | C1 ((b) shift + unified softmax, no gate) meets the far criteria on one development seed | RL-060 | J | `RESULTS_SF2C1/SF2C1_DEV_EVAL.json` (`49924de0`) | s40 far 0.992 [LB 0.987], triple 0.961, FAR_PASS; s41 0.710 [0.676], fail |
| C10 | SF2 C1 confirmation | C1 does not reproduce on new seeds; line closed | RL-062 | J | `RESULTS_SF2C1_CONF/SF2C1_CONFIRM_EVAL.json` (`cc6ced42`) | FAR_PASS 0/4: s50 0.378, s51 0.833 (triple 0.565 fails), s52 −0.016, s53 −0.036; `E0_ALL_PASSING` false |
| C11 | SF2 closing audit | No position shortcut, no order dependence, initial-inclusion lottery not supported | RL-064 | L | `SF2_C1_CLOSE_AUDIT_RESULT.md`, `RESULTS_SF2C1_CONF/SF2C1_CLOSE_AUDIT.json` (`e733044a`) | descriptive only |

## 3. Causality scope (RL-075)

RL-075 flags the SRSMv2 / physics / drug LM results. It does **not** cover C1–C11:

- The models in C1–C11 are defined in `GEN3/mt_subj.py` (`c5e17555`), `GEN4/l1_model.py` and `SRSM_V3/SF2/srsm_sf2_attention.py` (`d4a44e12`). No file in `EVOLUTION/GEN3`, `EVOLUTION/GEN4` or `SRSM_V3/SF2` imports `attention.py`, `regularity_monitor.py` or `leray_hopf.py` from those projects (grep, 2026-11-24).
- TG attention: mask `i[None,:] <= i[:,None]` (causal), softmax.
- PC-SHIFT1: `prev = cat([0, x[:, :-1]])`, added through a zero-initialised linear map to q (mode q) or to the q/k/v input (mode qkv). It uses x_{t-1} only; positions, labels and masks are unchanged.
- SF2: causal local and far masks; its regularity term is a causal EMA (`stream_regularity`), not the prefix-FFT monitor.
- Training target: 3-class cross-entropy on the last position. This is not next-token LM training, so the TRIAL `labels_are_next_tokens` issue does not apply.
- SF2 `peak_cap` overshoot: assessed in `SF2_PEAK_CAP_ADDENDUM.md` (analytic, no re-run): it does not change the SF2 closure.

## 4. Limits that must travel with the claims

1. C4 is "3 of 4 new seeds met a registered criterion", not a success rate (RL-051 wording).
2. C5: E0 has a known blind spot: a model that ignores the query on 25 % of queries can pass E0 alone (RL-053 self-check).
3. C4 runs: the resume test did not exercise a mid-run resume ("Resume test FAIL", RL-051); CPU float nondeterminism ≈ 1e-7; no run was interrupted. SF2 C1 development determinism was DIFF (RL-060), cause unidentified.
4. All runs: one CPU machine, one library stack per stage; no other hardware.
5. C7 is inference-time and exploratory.
6. No mechanism for PC-SHIFT1 is established; distance extrapolation was not run (RL-051).
7. s32 (shiftqkv) fails far but passes near; the repeat training was bit-identical (RL-053), so the failure is reproducible for that seed.

## 5. Open, owner-reserved

- Analysis of why the shift works, beyond what the existing checkpoints already allow, if it needs new training.
- (a+b) and any SF2 restart.
- Any public claim.
