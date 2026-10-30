# GEN3 MT-SUBJ Run 2b — PASS / FAIL verdict (FROZEN)

**Status: FROZEN at the commit that adds this file.**
- The verdicts below come only from the preregistered falsifiers in `../GEN3_HYPOTHESES.md` (EV-06 thresholds: far accuracy "+0.05", hit rate "2× chance").
- No threshold, metric, budget, seed, dataset or candidate was changed after results. No rescue.
- The EXPLORATORY_STABILITY_AUDIT (`STABILITY_AUDIT_PLAN.md`) may not change any verdict here.

**Run.**
- Run 2b, seed 1, 3,000 steps, batch 16, lr 3e-4. All 8 arms finished with rc = 0 (log `RESULTS/run_mt.log`, 2026-10-30T15:10Z–17:39Z).
- TEST: 2,000 items. 1,001 far-evidence items (982 for the query-first rendering).
- Run 1 is INVALID_IMPLEMENTATION_RUN and is not used.

## 1. TEST results (seed 1)

| Arm | acc | far acc | near acc | probe |
|---|---|---|---|---|
| TG (T_GLOBAL) | 0.5165 | 0.3786 | 0.6547 | — |
| TL (T_LOCAL) | 0.5065 | 0.3427 | 0.6707 | — |
| SF2 | 0.5130 | **0.3556** | 0.6707 | top-k hit 0.1237 / chance 0.0958 (1.29×) |
| QSAL (H27) | 0.5145 | 0.3786 | 0.6507 | top-k hit 0.1214 / chance 0.0958 (**1.27×**) |
| ASSOC (H38) | 0.5290 | 0.3956 | 0.6627 | acc with write clamped at the relevant line: 0.354 (unclamped 0.529) |
| READOUT (H28) | 0.5300 | **0.4176** | 0.6426 | readout mass on relevant line 0.1278 / uniform 0.0328 (3.9×) |
| TG, query first | 0.5100 | 0.3941 | 0.6218 | — |
| SF2, query first (H46) | 0.5015 | 0.3432 | 0.6542 | top-k hit 0.1451 / chance 0.0958 |

**Far-item class balance.** The label shares are 0.371 / 0.323 / 0.307, so the majority share is **0.371**; for the query-first set it is 0.351.

**Falsifier threshold.** SF2 far + 0.05 = 0.3556 + 0.05 = **0.4056**.

## 2. Verdicts (frozen rules, applied mechanically)

| ID | Frozen falsifier | Observed | Verdict |
|---|---|---|---|
| **H27 QSAL** (CAND_SF2_007) | hit ≤ 2× chance **or** far ≤ SF2 + 0.05 | 1.27× ≤ 2×; 0.3786 ≤ 0.4056 (both clauses) | **FAIL — FALSIFIED** |
| **H38 ASSOC** (CAND_SF2_006) | far ≤ SF2 + 0.05 **or** clamping the write at the relevant line does not reduce accuracy | 0.3956 ≤ 0.4056 (clause 1). The clamp does reduce accuracy (0.529 → 0.354), so clause 2 is not triggered. | **FAIL — FALSIFIED** |
| **H28 READOUT** (CAND_SF2_010) | readout mass ≤ uniform **or** far ≤ SF2 + 0.05 | 0.128 > 0.033; 0.4176 > 0.4056 | **PASS — not falsified** |
| **H46 QFIRST-DX** (diagnostic) | SF2 still at chance with the query first | far 0.3432 vs majority 0.351 → at chance | **Falsifier triggered**; interpretation INCONCLUSIVE (§3) |
| T_LOCAL positive control | must fail on far items | far 0.3427 ≤ majority 0.371 | **met** |
| T_GLOBAL "should learn it" (expectation; no numeric criterion was frozen) | — | far 0.3786 vs majority 0.371; query first 0.3941 vs 0.351 | **not met**: T_GLOBAL did not learn far retrieval |

**About READOUT's PASS:**
- It is the frozen verdict and stays PASS.
- **Hybrid promotion rule.** The card allows promotion only as a hybrid: "never as SRSM advantage".
- **Margin.** It clears the threshold by 0.012. That is less than 1 binomial SE (0.0156) of a single-seed far accuracy.
- **Paired references.** These were computed after the verdict and are not used for it. Differences in far accuracy on the same items, seed 1, with item-level SE (seed variance not included):

  | Comparison | Difference | SE | z |
  |---|---|---|---|
  | READOUT − SF2 | +0.062 | 0.013 | 4.7 |
  | READOUT − TG | +0.039 | 0.012 | 3.3 |

## 3. Failure classification

**The task is the main finding.** T_GLOBAL (0.379) is within 1 SE of the far-class majority (0.371); with the query first, it is 0.394 against 0.351. So at this budget, MT-SUBJ does **not** give the expected T_GLOBAL learnability reference for far retrieval. The DOE-L Stage 1 pattern (W16) appears again on a 183-token, 30-event micro-task. Consequences:

- **H27 QSAL:** HYPOTHESIS_NOT_SUPPORTED, sub-class **MECHANISM_NOT_ACTIVATED**. The query-conditioned selector does not pick the relevant line more than SF2's query-independent selector does (1.27× vs 1.29× chance). Because T_GLOBAL also fails far, TASK_UNINFORMATIVE cannot be excluded as the cause.
- **H38 ASSOC:** HYPOTHESIS_NOT_SUPPORTED, sub-class **MECHANISM_ACTIVE_INSUFFICIENT_GAIN**. The associative write is used: clamping it costs 0.175 accuracy. But the far gain over SF2 is +0.040, below the frozen +0.05. TASK_UNINFORMATIVE is also not excluded.
- **H46 QFIRST:** the falsifier is triggered, but the diagnostic needs a far-learning reference to separate "W17 is not the cause" from "nothing learns far here", and T_GLOBAL with the query first gives none. Classified **TASK_UNINFORMATIVE**. W17's status is unchanged (OPEN). It is neither supported nor refuted by this run.
- **H28 READOUT:** PASS. It is the only arm clearly above SF2 on far items, using a decision-position softmax readout, i.e. Transformer attention transferred to SF2. Its readout puts 3.9× uniform mass on the relevant line.

**Is this an SFx > T_GLOBAL strong candidate? No.** The reasons:
- single seed;
- a micro-task on which T_GLOBAL itself does not learn far retrieval;
- +0.039 above a near-chance comparator;
- a hybrid whose gain comes from softmax attention.

It is reported to the owner, not acted on. No SF3 / SF4 promotion.

## 4. Disclosed deviation (pre-run, not result-driven)

The MT-SUBJ card in `GEN3_HYPOTHESES.md` describes:
- 50 events, T 300, near ≤ 48, far ≥ 120;
- 4,000 steps, batch 32, 2 threads.

`mt_subj.py` / `run_mt.sh`, committed in the **same commit `ae13763`** before any run, implement:
- 30 events, T 183, near ≤ 36, far ≥ 90;
- 3,000 steps, batch 16, 3 threads.

The reason was memory and CPU beside DOE-L Stage 2 (O-L2). The falsifiers and thresholds are identical. The text mismatch was not recorded as an amendment at the time, and is recorded here. The executed code is the frozen protocol. It is not changed for the stability audit.

**Logging note.** The validation curves show `readout_mass_on_relevant` = 0.0 and `acc_write_clamped` = 0.0 because validation is evaluated with `probe=False` (`mt_subj.py` line 302). Probes are computed only on TEST. This is not a result.

## 5. Next (preregistered order)

1. **EXPLORATORY_STABILITY_AUDIT for H28 READOUT only:** seeds 2–6 for READOUT and SF2, same budget and data, condition 2 = FAR-EVIDENCE AUC (`STABILITY_AUDIT_PLAN.md`). It is exploratory and cannot promote.
2. **New hypotheses for the failures:** H47–H55 in `../HYPOTHESIS_BACKLOG.md` / `../GEN3_HYPOTHESES.md`.
3. **The informative-task problem (W16)** is now the binding constraint for every far-retrieval candidate. H45 DX-1 and the H53 ladder take priority over new architecture trainings.

## Erratum (appended 2026-10-31; the verdicts above are unchanged)

- **§5 item 2 was wrong.** It said H47–H55 are in `../HYPOTHESIS_BACKLOG.md` / `../GEN3_HYPOTHESES.md`. At commit `82b584d` they existed only as one-line rows in `HYPOTHESIS_BACKLOG.md`. `GEN3_HYPOTHESES.md` had no card and no falsifier for them.
- **Cause:** the sentence described the intended next step as if it were done. It was found by the state audit of 2026-10-31 (HEAD `9b1df2a`).
- **Correction:** the cards are written in `../GEN4_HYPOTHESES.md` (task A2) before any implementation or run.
- **§3 / §1 wording:** "readout mass on the relevant line" is the mean over **all 2,000 TEST items** (near and far), not far items only (`mt_subj.py` lines 242–256). The value and the verdict are unchanged.

