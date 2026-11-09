# Drafts after H95 (owner decisions pending; nothing here is frozen or started)

**Source.** The owner forwarded the integrated conclusion of the third review round (ChatGPT and Claude, 2026-11-09, `H95_discussion_reorganized.md`). These are the drafts it lists under "autonomous".
- No training, intervention or card in this file has been approved.
- Numbers come from H94, H95 and the H96 post-hoc tabulation (`RESULTS_H96/`, labelled post hoc).

## 1. Budget (proposed cap 17 h; not yet approved by the owner)

| Item | Planned | Used (wall clock) | Note |
|---|---|---|---|
| H94 training screen | 7 h | 7 h 06 min (11:16–18:22) | 6 min over the 420-min cap: the WSL VM restarted during the analysis, which was re-run |
| Diagnostics | 3 h | H95 C1–C3 43 min + explore 25 min + H96 13 min = 81 min | Remaining ≈ 1 h 39 min |
| One training arm | 7 h | 0 | Fits the remaining cap only if the 6-min overrun is accounted outside it, or the cap becomes 17 h 06 min |

Accounting options for the overrun (owner): (i) cap 17 h 06 min; (ii) remove 6 min from the remaining diagnostics; (iii) treat it as an approved deviation outside the cap.

## 2. Closing text: the gate-init line only (owner to approve wording)

> On MT-SUBJ-v3-DIST-2L D3, seeds 6–9, 24,000 updates, with SF2 configured as hard top-k (k = 16) on a salience map shared by all positions and far-key mass scaled by σ(g) inside the shared near/far normalisation, changing the far-gate initial value from −4 to 0 did not meet the frozen improvement criterion.
>
> Far pair rates stayed at the floor by letter type in both conditions (exploratory: L1 ≤ 0.036, L2 ≤ 0.063). The absolute values therefore rule out a large type-specific improvement hidden in the pooled metric.
>
> With init 0, near non-inferiority held in 1 of 4 seeds, and removing the far terms at inference did not recover near.
>
> This closes **the line that changes only the far-gate initial value in the current configuration.**
>
> Side observation: forcing the centre-row positions into the selected set at inference did not help. Its power is low, for three reasons: push-out, a sham not matched by position band, and a small change from the forced opening on H94 (at most ≈ 0.17 in σ). Whether access is the bottleneck remains open. Out of scope: training-time oracle, selector learning, training-time softmax separation, and a query-conditioned selector.

## 3. Next-number primary measure (draft; δ₃ and T_abs are the owner's)

| Layer | Content | Role |
|---|---|---|
| R1 effect | paired triple-accuracy difference (same context: H, P1 and P2 all correct), 95 % lower bound > δ₃ | necessary |
| R2 absolute | triple accuracy 95 % lower bound > T_abs (≥ the null, fixed by the owner before data) | necessary |
| R3 null | 1/27 | check only |

**The null.** The models answer each query in a separate forward pass with an independent argmax, and repeated labels are allowed. So the analytic triple null under uniform guessing is **1/27**, not 1/6. A within-context permutation null is reported descriptively.

**Rules.**
- Success: R1 and R2 both hold in ≥ 3 of 4 seeds. R1 alone reads "improved, task not reached". This is a series-continuation rule, not a formal test.
- T_abs is not taken from the same arm's near value. If H88's near triple is used as a reference, it is labelled as seen after the fact.
- Contexts: worst-case paired half-width 1.96 / √n, so 0.062 at n = 1,000 and 0.031 at n = 4,000. New generator seed; contexts are matched by ID and centre-row hash.
- L1, L2, single-role accuracies and the within-pair change rates are always reported alongside.

## 4. Training-time oracle arm: outline (on hold)

- **Hypothesis:** privileged-access learnability, as a separate line from the gate-init line.
- **Design:**
  - candidates replace entries inside k = 16, with no extra slots;
  - the far-gate init is the owner's choice;
  - a matched sham, by distance band, inserted count and overlap with the original top k. Without it, claims are limited to "the effect of the oracle condition as a whole";
  - primary evaluation with the oracle at test time; evaluation without the oracle is a required secondary;
  - checkpoints at 6k, 12k and 18k with optimizer state;
  - the closing scope for a positive and for a negative result written in advance.
- **Before an approval decision:**
  - the remaining budget in numbers;
  - the H96 tabulations (triple accuracy, change rates);
  - oracle transmission statistics: per-head OV output and margin contribution. These are not computed yet; only the attention mass to the inserted positions exists, from H95 explore.

## 5. TG s7: cutting the decision → 181 edge (outline; needs approval)

- **Condition.** On s7 far items, at the decision position, remove the attention edge from the decision position to position 181 (query letter 1) in every head of every layer, and renormalise the rest.
- **Sham.** The same cut for a position at the same distance outside the query.
- **Measures.** L1 pairs, the H–P2 change rate and margins, with paired bootstrap intervals.
- **Prediction.** If L1 on s7 far depends on that edge, L1 falls toward 0 under the cut and not under the sham.
- 181→182 is postponed: the other four seeds show no L1 behaviour that the edge could explain.
