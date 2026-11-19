# SF2 / D3 closure record (draft for the closure decision-maker)

**Basis.** The owner's final decision of 2026-11-18, item 2 ("SF2/D3の監査と閉鎖").

**Status (updated 2026-11-18, after sign-off).** SF2/D3 is **CLOSED**: signed by the lead architect / owner (§10), and FAR_PASS is settled (§11). The text below was written before the sign-off and is kept unchanged.

**Original status.** Every audit item has a recorded state (§3). The closing sentence is drafted (§8) but **not final**.
- The closure decision belongs to the **lead architect**. That signature is pending (§9).
- This record was prepared by Claude, so this is a **self-review**. No independent checker has examined the audit scope or the evidence (§9).

## 1. Closure condition (as fixed by the final decision)

> 確認 4 本に共通し、凍結仕様から逸脱し、かつ失敗指標を直接説明する実装不具合がなければ、SF2/D3 を閉じる。

When this condition, and its predecessors, were fixed:

| Version | Where | Fixed at | Results already seen at that time |
|---|---|---|---|
| Card rule: 0 / 4 → close the line | `SF2_C1_CONFIRM_CARD.md` §4 (`b430e9c`) | 2026-11-17 22:37, before confirmation training | Development only (RL-060) |
| Reopen criterion: common defect, frozen-spec deviation, fix = faithful restoration | `SF2_C1_CLOSE_AUDIT_CARD.md` §1 (`b1e42f8`) | 2026-11-18 09:05, before the audit ran | RL-062 (`NOT_CONFIRMED`); no audit output |
| The final decision's wording above | owner, 2026-11-18 | After the audit | RL-062 and RL-064 |

The three versions agree in substance. The final decision's wording does **not** require the fix to be a faithful restoration. It is therefore slightly broader than the audit card's reopen criterion, which adds that requirement. The outcome here is the same under both, because no defect was found.

## 2. Frozen specification and artefacts (versions and hashes)

**Specification and code.** C1 card and diagnosis card `4879a6c`; confirmation card `b430e9c`; marker `RESULTS_SF2C1_CONF/CONF_FROZEN`. Code sha256, re-hashed in the audit (`SF2C1_CLOSE_AUDIT.json`), all equal to the frozen marker values:

| File | sha256 (prefix) | Matches marker |
|---|---|---|
| `SF2/srsm_sf2_c1.py` | `bcf799d1df1c8f1a` | yes (`C1_FROZEN`) |
| `sf2c1_train.py` | `2cdbdff4f61b80a8` | yes |
| `sf2c1_eval.py` | `a78281f4bd8124fb` | yes |
| `sf2c1_confirm_eval.py` | `3938416e8c577a83` | yes (`CONF_FROZEN`) |
| `e0_battery.py` | `c5c968e15e7d8867` | yes (`CONF_FROZEN`; frozen in `06b94a9`) |

**Configuration.**
- H88 recipe; 48,000 updates; AdamW 3e-4; aux λ = 1; 2 CPU threads.
- torch 2.14.0+cpu.

**Data.**
- Training: `MTv3d2l-train-D3-d<seed>` and `MTv3d-order-D3-<seed>`.
- Confirmation items: RNG `MTv3d2l-SF2C1-confirm-eval`, far sha256 `0485a4b7…bdd690` and near `2ac9f8c4…a807`, verified at evaluation.
- `CONFIRM_SET.json` sha256 `8bd35f7a…`.

**Seeds.**
- Confirmation: 50, 51, 52, 53.
- Development, outside the confirmation verdict: 40 and 41.

**Model artefacts (sha256 prefix).** The confirmation manifest equals the audit re-hash.

| Seed | sha256 (prefix) |
|---|---|
| s50 | `c4ae8ce00f93a6d4` |
| s51 | `f99585ab2f582259` |
| s52 | `a8323b763442af9d` |
| s53 | `680d03e78acfddd7` |
| s40 | `9278de86035a1a0a` |
| s41 | `e373c5294b95d5f6` |

## 3. Audit items and state

The items were frozen before any audit output existed (`b1e42f8`, 09:05; the run started after it).

| Item | State | Note |
|---|---|---|
| A1 re-evaluation of s50–53 vs the recorded result | **Done**: identical | Evaluation deterministic |
| A1 environment and code / model hashes | **Done** | §2 |
| A2 metric definitions (code reading) | **Done** | Context bootstrap; definitions as registered |
| A3 generator placement of H / P1 / P2 | **Done** | All in band 10–14 (1,000 / 1,000); ranks uniform |
| A3 E0 on dev s40 / s41 | **Done** | s40 E0_PASS; s41 far fails T4a / T4b |
| A4 correctness breakdown | **Done** | No permutation dependence; slot dependence in partial runs |
| A5 selection and mass, step 0 and 48k | **Done** | Step-0 inclusion does not track outcome |
| A5 inclusion over training | **Not verifiable** | No intermediate checkpoints were kept |
| A6 main / aux gradients, step 0 and 48k | **Done** | Misaligned at init; aligned at 48k in pass / partial runs |
| A7 sealed loss windows | **Done** | s50 still falling at 48k |
| Retraining determinism | **Not done** (needs training; owner-reserved) | Earlier check: 2-thread runs 5 / 6 bit-identical (RL-061 §7) |
| Effect of longer training | **Not done** (needs training; owner-reserved) | — |

## 4. Findings against the closure condition

| Question | Finding | Evidence |
|---|---|---|
| A defect common to the 4 confirmation runs? | **None found** | All gates and hashes match; re-evaluation identical; failure types differ across runs (partial, none, near collapse) |
| A deviation from the frozen specification? | **None found** | Code hashes equal the frozen markers; config as registered |
| Does a defect directly explain the failing metrics? | **Not applicable** (no defect) | — |
| **Closure condition met?** | **Yes**, for the lead architect to confirm | — |

## 5. Findings known before the closure judgement

- **RL-062:** `NOT_CONFIRMED`, k = 0 / 4.
  - s50 min_q 0.378; s51 0.833 (fails on triple); s52 −0.016; s53 −0.036 with NEAR_COLLAPSE.
- **RL-064 (audit):** see §3. Its readings of the external hypotheses:
  - position shortcut: absent by construction;
  - order dependence: not supported;
  - initial-inclusion lottery (simple form): not supported;
  - s53 mass theft: not supported.
- **Development:** s40 passed the far criteria and E0. s41 failed.

## 6. Unverified scope and reasons

- **Retraining determinism, the effect of training length, and the cause of the run-to-run divergence.** Each needs new training, which is owner-reserved.
- **Inclusion trajectory over training.** Not recoverable: no intermediate checkpoints.
- **The SF2 purpose field** in the consultation agenda is still blank. The value of shared selection outside D3 is **not judged** by this closure.

## 7. Logs, reviews, commits and artefacts

| ID | Time (JST) | Content |
|---|---|---|
| `4879a6c` | 2026-11-15 08:29 | C1 card, diagnosis card, code and confirmation set frozen (RL-059) |
| `7ddae98` | 2026-11-15 13:07 | Development result `PASS_TO_CONFIRM` (RL-060) |
| `b430e9c` | 2026-11-17 22:37 | Determinism check; confirmation card frozen (RL-061) |
| Chain | 22:37 → 2026-11-18 06:39 | `RESULTS_SF2C1_CONF/chain.log`, `run.log`, `eval.log` |
| `5bfdde5` | 2026-11-18 06:41 | Confirmation result `NOT_CONFIRMED` (RL-062) |
| External review | 2026-11-18 | ChatGPT / Claude discussion on SF2 value; integrated conclusion pasted by the owner (agenda `SF2_VALUE_CONSULT_AGENDA.md`) |
| `b1e42f8` | 2026-11-18 09:05 | Closing audit card frozen (RL-063) |
| `00df4d2` | 2026-11-18 09:06 | Path fix after attempt 1 stopped before any computation; log `close_audit_attempt1_pathfail.log` |
| `b336bd3` | 2026-11-18 09:40 | Audit result (RL-064); `SF2C1_CLOSE_AUDIT.json`, `close_audit.log` |

## 8. Closing sentence (draft; final only after §9)

> MT-SUBJ-v3-DIST-2L D3 において、問いに依存しない共有 salience と hard top-16 を用いる SF2 系列を、凍結版、(a)、(b)、C1 まで事前登録された段階で評価した。C1 は開発 seed 40 で遠方基準と E0 近道監査に合格したが、未開封の確認 seed では 0 / 4 だった。確認 4 本に共通し、凍結仕様から逸脱し、失敗指標を直接説明する実装不具合は監査で見つからなかったため、SF2/D3 を閉じる。この結果は、疎 attention 一般、soft routing、異なる k、より長い学習、問いに依存する検索、共有選択の圧縮価値の不可能性を示さない。

**Open dependency.** The final decision's item 5 would remove FAR_PASS. The closure condition (§1) does not depend on FAR_PASS. But the sentence's 「遠方基準」 and RL-062's label do. See the report to the owner: the recorded provenance of FAR_PASS contradicts that item's premise.

## 9. Conditions for reconsidering after closure

The closure is reconsidered only if both of the following are found later:
- a defect common to the 4 confirmation runs that deviates from the frozen specification;
- that defect directly explains the failing metrics.

New runs, new seeds, mechanism readings of s40, and breakdowns of s51 do not reopen it. A successor series, such as shared selection on another task, would be a new line with its own stage 0.

## 10. Sign-off

- **Closure decision (lead architect):** **lead architect / owner, 2026-11-18. The closure condition is met. §1–§9 are approved, and SF2/D3 is formally closed.** The §8 sentence is final.
- **Independent check of scope and evidence:** none. This record was prepared by Claude (self-review), and no second person has checked it.

## 11. FAR_PASS (owner decision, 2026-11-18)

- **Kept unchanged** as the recorded basis and audit trail of the L1 confirmation (3 / 4) and the SF2 C1 confirmation (0 / 4): `L1_CONFIRM_ADDENDUM_A.md`, RL-051, `0459130`.
- **Retired** as an evaluation or decision criterion for any future SRSM work.
- The §8 sentence's 「遠方基準」 refers to this historical basis.

## 12. Addendum: peak-cap bound (2026-11-19)

The frozen `cap()` does not meet its stated bound: the peak can reach 1 - eta + eta / cnt. It is common to all runs and deviates from the docstring, but it does not directly explain the failure metric (overshoot at most 0.0016 at the answer position, and the deviation loosens the cap). The closure stands. Details: `SF2_PEAK_CAP_ADDENDUM.md`.
