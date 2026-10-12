# EV12 — Generation 2 hypotheses (from the generation-1 / 1b failures)

## Evidence these hypotheses come from

- **Gen 1b (`94c9fe2`): no candidate is promising.**
  - CAND-002 is CONTRADICTED: its gate never separated far from near.
  - CAND-004 is CONTRADICTED: polarity is represented (AUC 0.74) but not used in decisions.
  - CAND-003 is UNRESOLVED: it never left SF2's collapse.
- **Cross-cutting: SF2 start-up collapse.**
  - On the EV dev task SF2 answers OPEN for all 1440 promotion items; its training loss falls while validation drops below majority.
  - In ARH v2, SF2's best epoch is 0 on E09 and E01, while it learns E05 (0.61).
  - Of the four SF2-family models on EV dev, two escaped the collapse and two did not, unrelated to their mechanisms.
- **Learnability across arms.** Both arms with learnability trouble (S\* in H-DOM22 / ARH v1 / v2 E01 / E04, and SF2) use **softmax-free shifted-L1 attention normalisation**. Both Transformers use softmax and learn every ARH v2 task they can reach.

## Negative-result mining (§33)

**Shared pattern:** every failure is a failure to *start* learning, or a learned signal that is *not used*.
- None of them is a mechanism that learned and then hurt.
- This points at the optimisation geometry shared by S\* and SF2 (normalisation, initial far mass, peak cap), not at the specific gen-1 mechanisms.

## Hypotheses

| ID | Hypothesis | Mechanism implicated | Kind | Falsifier |
|---|---|---|---|---|
| **H19** | **Shifted-L1 normalisation is ill-conditioned for learning.** Weights are linear in (s − s_min): the row minimum always gets exactly 0, the dynamic range is small, and the gradient with respect to scores is ~1/Σ, so small score changes barely move attention. This causes the start-up collapse in S\* and SF2 | `normalize` (shifted-L1) | diagnosis | at init and in the first 256 steps, SF2's score gradient and attention max-probability are not lower than T_global's, **or** a diagnostic SF2 with softmax normalisation also collapses |
| **H22** | **CAND-SF2-005: SF2 with sparsemax / entmax-1.5 normalisation** (softmax-free, sparse, with a proper Jacobian on the active set). It keeps SRSM's sparse-selection principle without shifted-L1's conditioning | replaces `normalize`'s positive channel | architecture (Level 2), SoftmaxFree | does not escape the collapse on EV dev where SF2 does not, **or** escapes it only as often as a parameter-matched random perturbation |
| H16 | The collapse comes from the near-closed initial far paths (far gate sigmoid(−4) ≈ 0.018, signed mix ≈ 0.047) | v1 initialisation | diagnosis / training (no SF name possible) | SF2 with v0 initialisation (far gate 0, mix 0) collapses equally |
| H18 | Class-balanced loss escapes the collapse in every arm | loss | training-trick control (no SF name) | it does not change SF2's constant-OPEN output |
| H20 | Local-first: far keys dilute the local window through the peak cap and shifted-L1 mass sharing; warm-starting with far mass at 0 lets local composition learn first | `cap`, far mass | training schedule (no SF name) | SF2 with the far gate fixed at −∞ for 2 epochs collapses equally |
| H21 | Route the learned polarity (from CAND-004) directly to the decision position through a dedicated state slot, so the representation that exists is used | CAND-004's unused representation | architecture child of CAND-004 | polarity-slot ablation does not change accuracy on contradiction items |
| H17 | A confidence-driven far gate, driven by the model's own decision-head entropy at the query position (one extra cheap forward), not a learned linear readout | CAND-002's inactive gate | architecture child of CAND-002 | the gate does not separate far from near (Δ < 0.05) |

## Ranking (§7: information gain × importance × specificity × falsifiability ÷ cost ÷ confound)

1. **H19 diagnosis first.** It is cheap (no full training: init plus 256-step curves), and every SF2 descendant is unevaluable until the collapse is explained.
2. **H22.** This is the architectural answer *if* H19 holds. It is the only gen-2 hypothesis that could fix both S\*-family and SF2-family learnability while staying softmax-free.
3. H16 and H18: cheap controls that rule out "it's just initialisation / just the loss" before H22 gets architectural credit.
4. H21 and H17 wait until the collapse is resolved; otherwise they inherit gen-1's evaluability problem.

## G2-D1 diagnostic plan (cheap probes; run once the CPU lanes free up, never during timing measurements)

The probes run on 32 EV dev items at initialisation, and over the first 256 training steps, for **S\*, SF2, T_global**, plus diagnostic-only variants:
- SF2 with softmax (not an architecture candidate: not SoftmaxFree);
- SF2 with sparsemax (CAND-SF2-005 prototype);
- SF2 with v0 initialisation;
- SF2 with class-balanced loss.

**Recorded per variant:**
- gradient norm on the attention scores per layer;
- attention max-probability and entropy;
- the fraction of shifted-L1 fallback rows;
- the decision-head class distribution;
- the 256-step training loss.

**Verdict rule (frozen now):**
- **H19 is SUPPORTED** if SF2's score-gradient norm is < 0.5 × T_global's at init **and** SF2+softmax escapes the constant output within 256 steps while SF2 does not.
- In that case, CAND-SF2-005 (sparsemax) gets a micro-test, then a gen-2 discovery run under the gen-1b protocol with a **fresh promotion set** (EV_PROMO3).

## G2-D1 result (`G2_D1/G2_D1_RESULT.json`): H19 NOT_SUPPORTED by the frozen rule

| Variant | Init q/k gradient | Collapsed after 256 steps |
|---|---|---|
| T_GLOBAL | 8.2 | yes |
| S_STAR | 5.3 | yes |
| SF2 | 32.7 (ratio to T_GLOBAL **4.0**; the rule required < 0.5) | yes |
| SF2_SOFTMAX_DIAG | 16.6 | yes |
| SF2_V0INIT | 70.3 | yes |
| SF2_CLASSBAL | 32.7 | yes |
| CAND_SF2_005 (sparsemax) | **1253** | yes |

**Conclusions:**
- **H19 is rejected.** Shifted-L1 does not starve gradients, and a softmax swap does not prevent collapse.
- **H22 / CAND-SF2-005 is archived.** Its motivation (H19) is gone, and its initial gradient is 150× T_global's.
- **H16 and H18 are not supported** within 256 steps.

**Design limit (recorded, verdict not changed):**
- *Every* variant, T_global included, is collapsed at 256 steps. The early majority phase is universal on this task.
- T_global escapes later (validation 0.52 at epoch 2 of gen-1); SF2 and S\* do not.
- A diagnostic aimed at the *escape* has to look at epochs 2–8, not at the first 256 steps.

**New hypothesis H23:** SF2 score instability, a 4× larger score-path gradient, keeps it in the collapsed basin.
