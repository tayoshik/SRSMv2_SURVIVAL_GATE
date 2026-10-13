# RL-010a — Data-scale reading of SF2's DOE-N1 training curve · Preregistration

**Written:** 2026-10-13 02:34Z. At that time `DOE_N1/RESULTS/N1_SF2.log` and `N1_T_LOCAL.log` were 0 bytes: no SF2 or T_LOCAL epoch of the detached stage-2 relaunch (02:27Z) had been logged. Nothing from DOE-N1 stage 2 was observed before this rule was frozen.

**Cost:** zero extra compute. The input is the per-epoch validation curve that DOE-N1 stage 2 writes anyway.

## Scope and firewall

- This reads only `N1_SF2.log` and `N1_T_LOCAL.log`, i.e. **training-validation accuracy** on the internal 10% validation split of `N1_train.jsonl`.
- It is an Evolution-lab (RL-010) diagnostic. It is **not** a DOE-N1 result.
  - It makes no SF2-vs-T_global claim.
  - It changes nothing in DOE-N1: arms, training, stopping, test, oracle, metrics and `doe_n1_analyze.py` stay frozen.
  - The DOE-N1 primary analysis runs once, unchanged, after all arms finish.
- The DOE-N1 test / twins score files are not read for this diagnostic.

## Evidence that motivated it (existing data only; no new run)

EV dev gen-1b (`RUNS_G1B/*_train_meta.json`; 1024 train examples, validation n = 82, majority 0.463, SE ≈ 0.055):

| Arm | Train mean loss, epoch 0 → last | Val acc, epoch 0 → later epochs |
|---|---|---|
| T_GLOBAL | 1.253 → 0.726 | 0.463 → 0.52–0.56 |
| SF2 | 1.257 → 0.967 | 0.463 → 0.30–0.46 |
| T_LOCAL | 1.254 → 0.894 | 0.463 → 0.34–0.44 |
| S\* | 1.264 → 1.071 | 0.463 → 0.38–0.46 |

Observations:
1. Every arm sits on the same loss plateau (≈ 1.24–1.26) for epochs 0–1, then the loss falls from epoch 2 on. **SF2 leaves the plateau at the same point as T_GLOBAL.**
2. After that, SF2, T_LOCAL and S\* reach validation accuracy **below** the majority rate. A constant-output model would score exactly 0.463. So these models are **not** collapsed to a constant answer: they learn something that does not generalise.
3. T_GLOBAL's escape on EV dev is +1.8 SE above majority on an 82-item validation set, and it is the best of 9 epochs. The "T_GLOBAL escapes, SF2 does not" contrast is therefore weak evidence.

**Consequence for H23.** As written ("keeps SF2 in the collapsed basin"), H23 is contradicted by observation 1. The phenomenon is a **generalisation failure at small data**, not a stuck optimiser. This re-reads the gen-1b *interpretation*; no closed result or number is changed.

## Hypotheses (§8: at least three from this failure)

| ID | Hypothesis | Prediction on DOE-N1 (8192 train, val n = 832) |
|---|---|---|
| **H24** | Data scale: SF2's EV failure is a small-data generalisation gap. With 8× the data (as RL-009b showed for T_GLOBAL), SF2 generalises above majority | SF2 best val ≥ 0.557 |
| **H25** | Far access not activated: at the data scales tested, SF2 learns the same near / local cues as T_LOCAL, and its far path does not contribute | SF2 best val within 2 SE of T_LOCAL |
| **H26** | The small validation set (n = 82) exaggerated the SF2 vs T_GLOBAL learnability difference on EV dev | not testable from this curve alone; a sharper validation set (n = 832) removes the issue for every later reading |

## Frozen decision rule

Constants: majority M = 0.507 (INSUFFICIENT_EVIDENCE share of the N1 validation split, n = 832); SE = 0.017.

**Primary (H24), on SF2's curve:**

| Verdict | Rule |
|---|---|
| `SF2_ESCAPES` | best val ≥ M + 0.05 = **0.557** at any epoch → H24 SUPPORTED; H23 is not needed to explain SF2's failure at N1 scale |
| `SF2_NO_ESCAPE` | every logged epoch ≤ M + 0.02 = **0.527** and ≥ 8 epochs run → H24 NOT SUPPORTED; generalisation failure persists at 8192, and an epoch 2–8 escape diagnostic gets designed (H23 reformulated / H25) |
| `SF2_NO_ESCAPE_UNDER_PROTOCOL` | every logged epoch ≤ 0.527 but the DOE-N1 patience rule stopped training before epoch 8 → classified INSUFFICIENT_TRAINING (protocol limit); H24 neither supported nor rejected |
| `AMBIGUOUS` | anything else |

**Secondary (H25), SF2 vs T_LOCAL best val:**
- |SF2 − T_LOCAL| < 0.034 (2 SE): `SF2_LIKE_T_LOCAL`, consistent with H25 (far path not contributing on aggregate). Not decisive: the validation set mixes near and far cells. The per-cell answer belongs to the frozen DOE-N1 analysis.
- SF2 − T_LOCAL ≥ 0.034: `SF2_ABOVE_T_LOCAL`, against H25.
- T_LOCAL − SF2 ≥ 0.034: `SF2_BELOW_T_LOCAL`, the far path hurts on aggregate.

**Not allowed:** comparing SF2's validation curve to T_GLOBAL's (0.724) as a performance claim; changing any DOE-N1 setting because of this reading.

## When it is read

Once, after `N1_SF2.log` is final (SF2 train_meta written), with T_LOCAL read once when final. The result goes to `G2_D2/RL010A_RESULT.json` and to the ledger.

## Deviation log

- **2026-10-13 04:27Z.** While checking wall-clock progress, the full `N1_T_LOCAL.log` epoch-0 line (including its val_acc) was displayed. The rule above was frozen at 02:34Z and is unchanged. The reading still happens once, when the T_LOCAL log is final. Later progress checks read only `elapsed_s`.
