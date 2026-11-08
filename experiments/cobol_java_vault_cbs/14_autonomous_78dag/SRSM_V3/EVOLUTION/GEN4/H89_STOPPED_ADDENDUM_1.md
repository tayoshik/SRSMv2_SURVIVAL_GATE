# H89 stop: addendum 1 (2026-11-09). Corrections and read-only audit

**Status.** `H89_STOPPED.md` (`299ce69`) is not edited. This addendum corrects it and records a read-only audit.

**Trigger.** The owner forwarded a second independent review (ChatGPT and Claude, 2026-11-09). Its final conclusion:
- approves the H89 stop post hoc;
- keeps H88 at S3 and closes the H88 series at 24,000, with the 48,000 branch not done;
- asks for wording corrections;
- asks for four read-only checks, within a 2-hour cap: no training and no model forward.

This addendum records the stop as approved post hoc on that basis. The owner can correct this.

**Scope kept.**
- No training and no model forward.
- Only code, ledgers, generator, logs and saved dev logits were read and aggregated.
- One aggregation regenerated the dev items (generator only, no torch) to attach role labels to the saved dev logits.
- Script: `GEN4/AUDIT_H89/near_roles.py`, output `GEN4/AUDIT_H89/near_roles.json`.

## 1. Corrections to `H89_STOPPED.md`

| `H89_STOPPED.md` says | Corrected |
|---|---|
| "A longer budget cannot change a structural property of the selector" | Additional training cannot make the selector query-dependent. That does **not** rule out success through query-independent coverage, the state channel or multi-hop local paths. §3 shows that query-independent coverage of the evidence band **is** within capacity on this generator |
| "The relevant row is reached only by chance, about 16 / 167" | **Wrong for this generator.** 16 / 167 assumes uniform, position-blind selection. The far evidence of a cell sits in fixed slots (§3), so a position-based salience can cover it |
| "replication of W17" (§4) | A result consistent with W17, which is a code property. Recall@k of the H88 checkpoints was not measured, so no causal attribution to W17 is established. §3 makes W17 a weak explanation here |
| "Opening it would add query-blind far keys, which act as noise" | Consistent with a noise hypothesis. Not excluded: the far representation carries no information; scale mismatch; competition with the near path; unstable sign of the gate gradient |
| GEN3 N2 R1: "SF2 far AUC 0.500 in 3 / 3 seeds, with top-k hit 1.29× chance" | **Two sources were mixed.** See the note below the table |
| "TG 0 / 10 at 24,000 and 0 / 10 at 48,000" | These are the **same 10 training paths** at two points, not 20 independent failures (§2) |
| "the H88 series is closed at 24,000" | Closed at 24,000 by Claude's decision under the 2026-11-09 delegation, approved post hoc by the owner. The 48,000 branch was not done. Any future 48,000 SF2 run is a new numbered experiment |

The GEN3 sources in detail:
- **N2 R1** is DOE-N2-A R1, a different task. There, **all 10 arm-seeds collapsed**, TG included (`GEN3_HYPOTHESES.md` line 6).
- **The 1.29× top-k hit** is from GEN3 MT-SUBJ run 2b. That run used seed 1 and 3,000 updates, with the query stated last. In it, TG far accuracy was also near chance (0.379; `GEN3/RUN2_VERDICT.md`).

So neither prior result isolates W17: TG failed alongside SF2 in both.

**Corrected stop rationale.** The stop is justified by low expected information, not by a structural proof.
- **(a) No positive control.** TG, with full attention and no selection blind spot, reaches TWO_LETTER in none of its 10 paths at 48,000 (§2). An SF2 48,000 run therefore had little chance of informing the primary endpoint.
- **(b) The supporting argument from W17 is weak.** §3 removes the capacity argument. The prior results do not isolate W17, because TG also failed in both.

§4 adds a reason that now **favours** revisiting SF2 later as a new experiment.

**Provenance of the H89 partial run.**
- Forced stop by `pkill` (SIGTERM) at 08:29:38, after 12 min. The last logged checkpoint is step 2,500 (5 curve entries).
- No `.pt` or dev logits were written: `ld_h68` saves them only at the end. Optimizer state is never saved.
- `H68_D3_s6.log` is the file name the shared trainer `ld_h68.py` uses for every wrapper (H85, H86, H88, H89 alike). It is not a mix-up.
- The log is not analysed; seed 6 is not counted.

## 2. TG denominators and failure stage (read from `H85_ANALYSIS.json`, `H86_ANALYSIS.json`)

**Denominators.**
- "0 / 10" covers D3 and D5, seeds 6–10, so 10 runs at each time point.
- The 4-row onset table in `H89_STOPPED.md` covered D3 seeds 6–9 only.
- H86 retrained from scratch to 48,000. The recipe has a constant learning rate (`OPT["BASE"]`: lr 3e-4, no warm-up, no decay), and training is deterministic. So H86 retraces H85: the path check matches all 48 checkpoints to 24,000 in 9 of 10 runs, and D5 s10 diverged by float rounding. **Same paths, not independent.**

**Failure stage, far items at 48,000.**
- 9 of 10 runs are LEARNABLE.
- Role accuracies show the letter-2 pattern: acc_P1 0.66–0.98; acc_H and acc_P2 0.45–0.50, except D3 s7 and D5 s8 at 0.68–0.70.
- KEEP_2 equals full; KEEP_1 is at chance.

TG **retrieves** the far evidence and discriminates by letter 2. It does not bind letter 1, consistent with H87 (letter 1 near-collapsed in z).

**TG's wall is two-letter binding, not far retrieval.** §4 shows the same pattern on near items.

## 3. W17 capacity table (code and generator; one-way reading)

| Item | Value | Source |
|---|---|---|
| Sequence | T = 183: 30 rows × 6 tokens, then `?` and the two query letters | `mt_subj_v3.py` |
| Row | actor (2), verb (1), target (2), `;` | `render` |
| Far candidates at the decision position | positions 0–166 (167) | window 16 |
| D3 far evidence | 3 centre rows always in **slots 10–14** (positions 60–89; distance 98–122). The band is fixed per cell; 2 of its 5 rows are distractors | `BANDS` |
| Tokens needed per band row (direct path) | verb and both target letters: 3. Over 5 rows: **15 ≤ k = 16** | — |
| Selection unit | one salience scalar per position, shared by all heads. The top-k is per query position and per layer (2 layers, 16 each) | `allowed_mask` |
| Can salience prefer band positions? | yes. In layer 0, h_j = token plus **position** embedding; in layer 1, local window 16 ≥ row length 6, so one position can summarize a row | code |
| Query-dependent choice among selected keys | yes. Scores q·k (+ salience bias) are query-dependent once the keys are selected | `forward` |

**Reading (one-way).**
- The direct path is **not excluded by capacity** on D3.
- A query-independent but position-based selection can hold the whole evidence band. The query-dependent scores can then pick the row.
- This does not show that SF2 can solve the task. It removes the structural argument used in `H89_STOPPED.md`.
- What remains is whether such a selection is **learned**: see the new weakness W30 below and the closed far gate in H88.

**New weakness W30 (hard top-k gradient), separate from W17.**
- There is no direct loss gradient that raises the rank of an **unselected** key. Selected keys get gradient through their additive salience bias; the top-k indices are not differentiable.
- The salience weight a is shared, so updates driven by selected keys move all scores **indirectly**. Static reading cannot say whether this suffices.
- This also applies to query-conditioned selection (QSAL), and is a candidate explanation of H27 `MECHANISM_NOT_ACTIVATED`.

## 4. Existing positive-control candidates (read-only)

**Ledgers.** No arm has reached TWO_LETTER on any 2L cell (H85, H86, H88).
- GEN3 H28 READOUT "passed" on MT-SUBJ v1. That was a different generator and seed 1 at 3,000 updates. The pass criterion was far accuracy above SF2 + 0.05: 0.418, which is not a two-letter criterion.
- So it is not a 2L positive control.

**Near band of the 2L dev set** (secondary; computed from saved dev logits; 1,001 near items for D3, 975 for D5; no forward).
- Near items are not part of any frozen endpoint. These numbers are descriptive.
- One-letter ceiling: 2/3 overall and 1/2 on H.

| Run | near acc | near H | near P1 | near P2 |
|---|---|---|---|---|
| **SF2 H88 D3 s6–9 (24,000)** | **0.719–0.757** | **0.711–0.757** | 0.730–0.753 | 0.714–0.768 |
| TG H86 D3 learners (48,000) | 0.594–0.666 | 0.492–0.514 | 0.808–0.968 | 0.428–0.521 |
| TG H86 D5 (48,000) | 0.638–0.664 | 0.456–0.559 | 0.917–0.981 | 0.464–0.558 |

Readings:
- **On near items, frozen SF2 is above the one-letter ceiling in 4 / 4 runs**, with the **same accuracy for all three roles**. That is not the letter-2 pattern.
- TG keeps the letter-2 pattern on near items too, at both budgets.
- So the arm that fails far (SF2) shows signs of two-letter use locally, and the arm that retrieves far (TG) does not bind.

Not yet established:
- That SF2's near accuracy comes from **query** use. No near-item query ablation (`KEEP_1` / `KEEP_2` / `NONE`) has been run, so a non-query route cannot be excluded.
- TWO_LETTER-level acc_H (≥ 0.80): 0.71–0.76 is below it.

## 5. Why W17 was missed (Claude)

- The H88 card was drafted from the owner-approved ChatGPT design and the session summary. The only repository search was for the H52 ID, to resolve the label.
- `WEAKNESS_LEDGER.md` was not searched for the arm (SF2) or for the task layout (query last).
- The H88 report even named CAND-IPER-1 (query-independent salience) as a next step, without connecting it to the expected result.
- In `H89_STOPPED.md` the opposite error followed: W17 was over-applied without the capacity check in §3.
- Both reviews drew on the same summary and also missed W17 in round 1. So the review packet needs the ledger entries too.

**Proposed minimal card fields** (to be enforced from the next card; the owner decides the scope):
1. Weakness-ledger entries for the arm and the task, with the search terms used.
2. Same-arm, same-task prior results.
3. The result predicted from existing evidence, and why the run is still worth doing.

## 6. Proposal (one positive control; not started; owner approval needed)

**H90 (proposal): near-band query ablation on the existing H88 SF2 checkpoints.** Inference only, no training.

**What it does.**
- Apply the frozen H85 query ablation (`KEEP_1`, `KEEP_2`, `NONE`, `random.Random("H85-qablate")`) to the **near** items of the D3 dev set (1,001 items), for the 4 H88 checkpoints.
- Apply the same to the TG H86 D3 seed 6–10 checkpoints, as the comparison.

**Success (pre-set): `SF2_NEAR_TWO_LETTER`** in a run if all hold:
- near acc_H ≥ 0.65, i.e. above the one-letter ceiling of 0.50, with margin for about 330 H items;
- KEEP_1 and KEEP_2 are each below full by ≥ 0.05;
- NONE < 0.40.

**Established** if 3 or more of the 4 runs meet this.

**If it fails.**
- If NONE ≥ 0.40, a non-query near route exists and the near observation is void.
- If KEEP_1 or KEEP_2 equals full, SF2 uses one letter plus something else, not two letters.

**Cost.** About 15 min, one lane, about 1.4 GB.

**Why first.**
- It uses only existing checkpoints and frozen ablation code.
- It tests whether a two-letter positive control already exists **in the 2L task itself**, local band only.
- If established, the next question is the far path of an arm that binds:
  - SF2 at 48,000 (new number);
  - a far-gate or selection change.

  Both go to the owner. If not, the plan falls back to a local 2L variant built with anti-shortcut conditions, as the review proposed.
