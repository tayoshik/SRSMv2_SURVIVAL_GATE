# S1 verdict: Stage 1 mechanism pilot, Oq-m vs sham₃-m on D3

**Card:** `S1_CARD.md` (frozen `33b6c62`). **Operations:** `d5a9caf`. **Results:** `RESULTS_S1/S1_EVAL.json`, `RESULTS_S1/chain.log`, `RESULTS_S1/run.log`, `RESULTS_S1/sealed/`, `RESULTS_S1_RESUMETEST/`.

**Branch: `O1`.** Both seeds are class S1. Under the card, the next step is to apply to the owner for the A2 audit. Nothing beyond the card's evaluation was run.

## 1. Validity

| Item | Result |
|---|---|
| Resume test (seed 99, oq, 2,000) | PASS: continuous run and the run stopped at 1,000 and resumed have the same state hash `ead5aec2f2538b27` |
| Runs | 4 / 4 completed 24,000 updates with rc 0; `done` written with a state hash; no resume and no restart was used |
| Run time | oq s10 5,676 s; sham s10 5,935 s; sham s11 5,643 s; oq s11 5,662 s |
| Max RSS | 1,171–1,194 MB |
| WSL | No VM restart during the stage; the watcher relaunched nothing |
| Blinding | Losses and gate stayed in `sealed/` and were not viewed before evaluation |
| Evaluation | `s1_eval.py` rc 0, 1,895 s; pairs complete |

**Wall clock.** 10:48:18 → 18:04:20, i.e. 7.27 h. Cumulative use is about 9.6 + 7.3 = 16.9 h, inside the 19 h normal cap. The O0 reserve was not used.

**Deviation.** The owner had not confirmed the Windows Update pause (item 6). No interruption occurred.

## 2. Primary (far C_m, true Oq positions forced and bypassed in both arms; 1,000 contexts)

| Seed | D = Oq − sham [95 %] | Q = Oq own C_m [95 %] | S = sham C_m [95 %] | Class |
|---|---|---|---|---|
| 10 | +1.018 [1.014, 1.023] | 1.000 [1.000, 1.000] | −0.018 [−0.023, −0.014] | **S1** |
| 11 | +1.114 [1.106, 1.122] | 1.000 [1.000, 1.000] | −0.114 [−0.123, −0.107] | **S1** |

**Oq-m model, both seeds.** Under all 6 verb permutations the Oq-m model follows the queried row exactly:
- F = Q = C = 1.0;
- the F_r matrix is the identity;
- C_prob ≈ 1.0.

**Sham model.** It gets F = 0. Its F_r entries are close to 1/3. In s11 the diagonal is below the off-diagonal: 0.25–0.27 vs 0.36–0.38.

D is far above δ = 0.10 in both seeds. The classification does not depend on the uncalibrated δ.

## 3. Descriptive (card section 3)

| | s10 Oq | s10 sham | s11 Oq | s11 sham |
|---|---|---|---|---|
| Far triple, primary condition | 1.000 | 0.000 | 1.000 | 0.000 |
| Far C_m, natural (no forcing) | −0.002 | −0.004 | −0.001 | −0.001 |
| Far triple, natural | 0.000 | 0.000 | 0.000 | 0.000 |
| Far C_m, own arm | 1.000 | −0.003 | 1.000 | −0.009 |
| Near role-balanced, natural | 0.465 | 0.746 | 0.467 | 0.741 |
| Near triple, natural | **0.002** | 0.384 | **0.000** | 0.366 |
| Near triple Oq − sham [95 %] | −0.382 [−0.426, −0.340] | | −0.366 [−0.410, −0.324] | |

**Secondary criterion A (far triple).** It is met in both seeds: paired difference 1.0 with LB 1.0 > 0, and Oq triple LB 1.0 > 1/6.

**Near-loss flag.** Raised in both seeds (≤ −0.05). The sham arm's natural near triple (0.37–0.38) is in the range of the H88 reference (0.34–0.40). The Oq-m arm's natural near triple is about 0.

**Natural far.** About 0 in both arms, as the card expected by construction. It is not counted as negative evidence.

## 4. Reading (scope; does not change the branch)

These points narrow the card's positive claim (§5). They are not post-hoc criteria and do not alter `O1`.

1. **A copying route is enough for the result.**
   - In the primary condition, the forced positions are the queried row's verb and two target letters, at scale 1.
   - A reader that copies the forced row reaches C_m = 1 with no selection and no query matching.
   - The ceiling values (exactly 1.0 in both seeds, every permutation) fit that route.
   - The result shows that training with the supplied row produced a reader that uses supplied far content. It does **not** show that the reader matches the query to the row, and it does not show that selection was the limiting factor (card §5).
2. **D also reflects what the sham arm learned to do with forced content.**
   - In sham training, the forced row was never the queried row.
   - The s11 sham model scores below 1/3 on the forced row's labels. This reads as "avoid the forced row" (post-hoc reading, descriptive).
   - So D is a contrast between learning to use forced content and learning to ignore or avoid it.
3. **The Oq-m model depends on forcing.**
   - Without forcing it scores about 0 on far and also loses near: near triple 0.00 vs 0.37–0.38.
   - Near items were also forced to their queried row during training.
   - The composite intervention (card §1) is therefore not usable as a model without the oracle. This is descriptive and enters no rule.

## 5. Claims

**Positive (card §5 wording):** "supplying the correct row during training with gate bypass raised the reader's matching contrast over a distance-matched sham", in 2 / 2 seeds at 24k. Limits:
- 2 seeds are a pilot and do not estimate a rate;
- the §4 copying caveat applies;
- the natural near cost applies.

**Not claimed:**
- selection is the bottleneck;
- query-matched reading;
- any far ability of a model without the oracle;
- anything about SF3 / SF4, FAM5 or public SF2.

## 6. Closing layer 3 (current-specification SF2 improvement line)

In the current-specification SF2 line, supplying the queried far row with gate bypass during training produced a reader that reproduces the supplied row exactly (2 / 2 seeds). The Oq-m model does not work without that supply, on far or near. The original far failure is not resolved, and whether it lies in selection or in query matching is still open.

The line is **not closed**. The card's next step (A2 audit) waits for the owner.

## 7. Next step (owner)

The card gives `O1` → apply for the A2 audit:
- letter-1 retention at position 181;
- the selector gradient route;
- gate / mass.

Proposal for the owner's decision; nothing has been run:
- add to A2 one forward-only check on the four S1 checkpoints that tells copying apart from query matching;
- the check forces a **non-queried centre row** (with gate bypass) into the Oq-m models;
- if the model follows the forced row instead of the query, the reader is query-blind copying;
- estimated cost under 1 h (inference only).
