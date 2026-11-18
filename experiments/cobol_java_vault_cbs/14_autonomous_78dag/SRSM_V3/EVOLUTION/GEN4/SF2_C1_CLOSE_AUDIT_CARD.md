# SF2 C1 closing audit card (no training; frozen before running)

**Basis.** The integrated external conclusion on SF2 value after RL-062. Agenda: `SF2_VALUE_CONSULT_AGENDA.md`. Pasted by the owner on 2026-11-18.
- **Recommended:**
  - close the D3 SF2 line (already closed by RL-062 / card §4);
  - add 0 training runs;
  - run a closing audit with no training, capped at 4 h, in a fixed order, to finalise the record.
- **Authority.** Run under the standing permission for card-prescribed post-result audits and forward-only checks.
- **Not done here (owner-reserved):**
  - short-prefix retraining for determinism;
  - the position-supervision upper-bound test;
  - the q·k top-k series;
  - the SF2 purpose field and any successor series;
  - public wording.

## 1. What this audit can and cannot change

- **It cannot change RL-062.** `NOT_CONFIRMED` stays, and the line stays closed.
- **It can change only the record and the wording.** Specifically:
  - the closing record;
  - the scope of the sentence 「到達し得た」 for development s40.
    - If s40 fails the E0 battery (frozen TH), that wording is withdrawn and replaced by 「到達は確認されなかった」.
- **Reopen criterion for D3 (fixed now, before running).** The D3 SF2 line is reopened for owner decision **only** if all three hold:
  - a defect is common to the 4 confirmation runs and deviates from the frozen specification;
  - it directly explains the failing metrics;
  - fixing it is a faithful restoration of the frozen specification, not a new mechanism.
  - Nothing else reopens it: not s40 mechanisms, not s51 breakdowns, not determinism records.

## 2. Items, in order (`sf2c1_close_audit.py` → `RESULTS_SF2C1_CONF/SF2C1_CLOSE_AUDIT.json`)

| # | Item | Content |
|---|---|---|
| A1 | Re-evaluation and environment | Re-run the confirmation far primary for s50–53 and compare with `SF2C1_CONFIRM_EVAL.json` (identity of the full far block). Record torch version, threads, sha256 of frozen code and of the 6 model files |
| A2 | Metric definitions (code reading, in the result) | min_q, triple, disc, bootstrap unit |
| A3 | Generator placement and dev s40/s41 intervention audit | Positions of H/P1/P2 on the confirmation and dev far items. E0 battery (row move, query swap, row permutation, one-letter decoys, evidence removal; frozen `E.TH`) on s40 and s41 |
| A4 | Breakdown of far correctness | By queried role, permutation index, absolute slot and rank of the queried slot within the band. Each model on its own primary far set (dev set for s40/41, confirmation set for s50–53). Plus the share of contexts with all 18 cases correct |
| A5 | Selection and mass | `sf2_diag.selection` at step 0 (deterministic rebuild) and at 48k, far and near (diag items `MTv3d2l-SF2P-diag`). Total far mass at 182 in far and in near contexts |
| A6 | Gradient breakdown | Main vs λ·aux gradient norms, ratio and cosine for the salience / shift / qkv groups, at step 0 and 48k. 8 fixed batches of 16 per seed (RNG `SF2C1-close-grad-<seed>`) |
| A7 | Sealed loss | Mean main and aux at 1–5k, 9–12k, 21–24k, 37–40k and 45–48k for all 6 runs. First reading of the confirmation sealed logs |

**Not available.** There are no intermediate checkpoints (only the 48k final and its checkpoint). So "candidate inclusion over training" is recorded as **unknown**. Only step 0 vs 48k and the sealed losses are reported.

**Cap.** 4 h wall-clock. Items not finished in time are recorded as "not done". There is no automatic move to training.

## 3. Reading rules (fixed now)

- **All of A3–A7 is descriptive.** No threshold is derived from them, and there is no post hoc label.
- **Correlations over 6 runs** (step-0 selection vs outcome) are descriptive only. They are "consistent with" at most, because a seed changes init, data order and trajectory together.
- **E0 on s40/41** uses the frozen thresholds unchanged. s41 is reported but was a development failure, so it has no wording consequence.
