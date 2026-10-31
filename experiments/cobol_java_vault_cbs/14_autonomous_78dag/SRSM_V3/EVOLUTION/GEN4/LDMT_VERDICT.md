# LD-MT verdict on MT-SUBJ-v2-CLEAN (frozen rules only)

**Inputs:**
- card `a8c1572`;
- run specification `37fdd1f`;
- generator audit freeze `249294c`;
- results `GEN4/RESULTS_LDMT/` (phase 1 `30228e5`; escalation this commit).

Only T_GLOBAL seed 1 was trained. T_LOCAL was never needed (no LEARNABLE cell).

## Results (dev-eval, final checkpoint, 2,000 items)

| Cell (A, B, C, D) | Generator config | Train items | Steps | far AUC | 95% CI | far max share | near AUC | LEARNABLE |
|---|---|---|---|---|---|---|---|---|
| −−−− | Aminus_h00 | 32,768 | 3,000 | 0.508 | [0.480, 0.532] | 0.80 | 0.511 | no |
| +−−+ (anchor) | Aplus_h50 | 32,768 | 3,000 | 0.488 | [0.461, 0.515] | 1.00 | 0.484 | no |
| −+−+ | Aminus_h50 | 131,072 | 3,000 | 0.503 | [0.477, 0.529] | 0.89 | 0.513 | no |
| ++−− | Aplus_h00 | 131,072 | 3,000 | 0.498 | [0.470, 0.524] | 1.00 | 0.518 | no |
| −−++ | Aminus_h50 | 32,768 | 12,000 | 0.483 | [0.456, 0.511] | 0.58 | 0.495 | no |
| +−+− | Aplus_h00 | 32,768 | 12,000 | 0.485 | [0.457, 0.512] | 0.56 | 0.496 | no |
| −++− | Aminus_h00 | 131,072 | 12,000 | 0.470 | [0.443, 0.496] | 0.96 | 0.485 | no |
| ++++ | Aplus_h50 | 131,072 | 12,000 | 0.497 | [0.471, 0.524] | 0.97 | 0.482 | no |
| **Escalation** (A−, B 524,288, C 48,000, D−) | Aminus_h00 | 524,288 | 48,000 | 0.492 | [0.465, 0.519] | 1.00 | 0.519 | no |

The secondary maximum over checkpoints (not gated) is ≤ 0.535 in every cell.

**Dev loss** stays at ≈ ln 3 = 1.0986 throughout every run. In the escalation it is 1.0988–1.1015 from step 4,500 to step 48,000.

## Frozen verdict

**LD-MT: NO_LEARNABLE_REGIME_AT_BUDGET.**
- 0 / 8 cells are LEARNABLE.
- The escalation cell is not LEARNABLE.
- No VALID_MT_REGIME exists.

**Consequences under the frozen rules and the owner's rules:**
- H52 and the later SFx comparisons are **not entered**.
- W16 is strengthened, on a clean task this time.
- Report to the owner and stop. Any further compute needs the owner.

**Failure classification (frozen mechanical rule):**
- The H55 slope at the escalation's last checkpoint is +0.0068 > 0, so the rule says **UNDERTRAINED**.
- **Caveat:** the slope is within checkpoint noise. The far AUC moves in 0.46–0.53 between checkpoints, and the dev loss is flat at ln 3 for 43,500 steps. The data give **no positive evidence of learning progress**.
- The frozen label is reported as computed. The behavioural reading is "no learning signal at all, for near or far items". The rule cannot separate UNDERTRAINED from OPTIMIZATION_FAILURE or TASK_UNINFORMATIVE. That remains **UNRESOLVED**.

## Observations (not claims)

- **Near items are not learned either:** near AUC 0.48–0.52, even though the relevant row is within 36 tokens.
  - On MT-SUBJ-v1, every arm reached near acc ≈ 0.65 and TG far acc 0.379. Those gains are now attributable to the v1 shortcuts (S1 count, S2 query bypass).
  - On the clean task, this 2-layer d 64 T_GLOBAL learns **nothing** at budgets up to 48k steps × 16.
- A clean task removes the "easy partial solutions" that gave a gradient signal in v1. What remains is a joint problem: matching a 2-character ID across positions, then reading a verb. This needs a composed mechanism (an induction-style circuit) to emerge from a 3-class end label.
