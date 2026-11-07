# H84 partial-route audit of D3 s6: card (FROZEN before any H84 code or run)

**Trigger.** H82 `ba9e65c` gave T2 `FLAG_MIXED`. D3 s6 holds a stable partial plateau to 36,000 updates: far AUC 0.787, PARTIAL localization (a 0.48, b 0.24, s 0.48), query switch 0.532, near at chance. Owner, 2026-11-07: Claude may choose the recommended step, which is H84 and then H83.

**Objective.** Describe what the D3 s6 partial solution responds to, and compare it with fully learned D3 runs. This is inference only and does no training.

**Freeze.** Committed before any H84 code or run. Not edited after results; dated addenda only.

## 1. Checkpoints

| Role | Checkpoint |
|---|---|
| Subject | D3 s6 at 36,000 (`RESULTS_H82`) |
| Subject, earlier | D3 s6 at 24,000 (`RESULTS_H81`) |
| Fully learned reference | D3 s7, s9, s10 at 24,000 (`RESULTS_H81`) |
| Non-learner reference | D3 s8 at 24,000 (`RESULTS_H81`) |

Each checkpoint's sha256 is checked against its `PT_SHA256.json`.

## 2. Items and measures

All measures use the far items of the DIAG split `MTv3d-diag-D3` (20,000 items, about 10,000 far), as in H81. Main accuracy means the main-head argmax equals the label; chance is 1/3.

1. **By evidence slot** (10–14): n, main accuracy, aux top-1 slot accuracy a.
2. **By centre rank:** the position of the evidence row among the 3 centre rows, ordered by slot (0, 1, 2).
3. **By label** y (0, 1, 2).
4. **Query-letter ablation.** The query is a 2-letter id. The 3 centre ids share no letters, so either query letter alone identifies the evidence row among the centres. For each far item, three variants are built:
   - `KEEP_1`: first query letter kept, second replaced;
   - `KEEP_2`: second kept, first replaced;
   - `NONE`: both replaced.

   A replacement letter is drawn with `random.Random("H84-qablate")` from the id letters that occur in none of the 3 centre ids. Main accuracy is measured against the **original** label.
5. **Full query, same items:** main accuracy on the unmodified items, for comparison with item 4.

## 3. Descriptive labels for D3 s6 at 36,000 (frozen; zero or more)

| Label | Rule |
|---|---|
| `SLOT_SUBSET` | the per-slot main accuracy has range ≥ 0.30 and some slot ≥ 0.85 |
| `RANK_BIAS` | the per-rank main accuracy has range ≥ 0.30 |
| `ONE_LETTER_MATCH` | one of `KEEP_1`, `KEEP_2` is within 0.05 of the full-query accuracy and the other is ≤ full − 0.15 |
| `QUERY_FREE_COMPONENT` | `NONE` accuracy ≥ 0.45 |
| `UNEXPLAINED_PARTIAL` | none of the above |

The same quantities are reported for the reference runs, with no labels. For the fully learned runs, `KEEP_1` and `KEEP_2` show whether full models use one letter or both.

**Integrity rule.** `QUERY_FREE_COMPONENT` would mean a route that does not use the query. That would be a shortcut the gate did not catch. It is reported to the owner, together with the next step.

**Claims not allowed.** These are behavioural descriptions of one run. They are not a mechanism, not a circuit, and not a claim about other runs or cells. H84 does not change H81 or H82 counts. H52 stays closed.

## 4. Next

Report, then proceed on the recommendation, under the owner's standing permission. The planned next step is H83 (H60 OFF control), which does not depend on H84. If `QUERY_FREE_COMPONENT` is raised, it is also reported to the owner as an integrity finding before H83 results are interpreted.

## 5. Compute

About 15 min: 6 checkpoints × (DIAG inference plus 3 ablation passes). One process, 6 threads.
