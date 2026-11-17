# SF2 C1 confirmation card

**Authority.** The owner's approval on 2026-11-17 of the recommendation after RL-060: a determinism check first, then this card. The recommendation fixed:
- seeds 50–53 and the unopened confirmation set;
- the pass rule ≥ 3 / 4, as L1;
- E0 on the passing runs;
- a budget of about 10 h, with a 16 h cap and no extension.

**Preceding records:**
- RL-059: C1 card `4879a6c`;
- RL-060: development `PASS_TO_CONFIRM` (k = 1 / 2), `7ddae98`;
- the determinism check (§7).

## 1. Question

Does C1 meet the registered far criteria in new seeds, on a confirmation set fixed before any C1 result existed? C1 is the (b) shift plus one softmax over local ∪ salience top-16 far, with no gate and no signed channel. The package is frozen; nothing in it changes:
- `SF2/srsm_sf2_c1.py` and `sf2c1_train.py`, unchanged since `4879a6c` (sha256 recorded in `RESULTS_SF2C1/C1_FROZEN`);
- the H88 recipe;
- 48,000 updates.

## 2. Runs

- **Seeds 50, 51, 52 and 53**, all new. They are recorded in `RESULTS_SF2C1/CONFIRM_SET.json` at the C1 freeze and were never used elsewhere in the project.
- Output goes to `RESULTS_SF2C1_CONF/`, with tags `SF2C1_s5x`.
- **Chain** `sf2c1_conf_chain.sh` runs s50 → s53, then the evaluation.
- On a crash it resumes from a checkpoint; the C1 resume test passed bit-exact (`RESULTS_SF2C1/RESUME_OK`). If that marker were missing, it would restart once from scratch.
- **Excluded from confirmation:** the development seeds 40 and 41.

## 3. Evaluation set

The confirmation items come from RNG `MTv3d2l-SF2C1-confirm-eval`: 1,000 far and 500 near.
- They are regenerated at evaluation time and must match the sha256 recorded at the C1 freeze (far `0485a4b7…bdd690`, near `2ac9f8c4…a807`). Otherwise the evaluation stops without writing.
- They have never been evaluated on any model.

## 4. Criteria and labels (unchanged statistics: L1 addendum A, as the C1 development card)

**Per seed, `FAR_PASS` requires all of the following** (context bootstrap 95 % lower bounds):
- far min_q C_m LB ≥ 0.80;
- triple LB ≥ 0.80;
- disc_H_P1 LB ≥ 0.90 and disc_H_P2 LB ≥ 0.90.

Near is reported, with `NEAR_COLLAPSE` if the near min_q LB is below 0.50.

| k (FAR_PASS of 4) | Label | Wording |
|---|---|---|
| ≥ 3 | `CONFIRMED` | 「SF2 C1 確認基準達成」 |
| 1–2 | `SEED_DEPENDENT` | 「学習可能だが seed 依存」. No automatic extension |
| 0 | `NOT_CONFIRMED` | Close the natural-training SF2 port line with the C1 card's closing sentence, adding that development seed 40 alone passed |

As in L1 addendum A: ≥ 3 / 4 is an operating rule, not an estimate of the per-seed success rate. With a true rate of 0.5, P(≥ 3 / 4) ≈ 0.31.

## 5. Secondary: E0 shortcut audit (registered; cannot change the label)

- **Battery:** `e0_battery.py`, frozen in `06b94a9`. It uses its own contexts and variants (row move, query swap, row permutation, one-letter decoy and evidence removal) and the **frozen E0 thresholds** (`e0_battery.TH`, as for L1).
- It runs on all 4 models and is read for the FAR_PASS models. `E0_ALL_PASSING` means every FAR_PASS model has `E0_PASS`.
- **Reading rules:** the 8 items of RL-055, unchanged.
- **Wording.** 「近道監査も合格」 may be attached to `CONFIRMED` only if `E0_ALL_PASSING`. Otherwise the failing tests are reported next to the label.

## 6. Opening rule and operations (fail-closed)

`sf2c1_confirm_eval.py` writes nothing unless all of the following hold:
- the marker `RESULTS_SF2C1_CONF/CONF_FROZEN` exists (written at this card's freeze commit);
- all 4 final files exist with cond `c1`, the right seed and 48,000 steps;
- `run.log` has a `done` line for each;
- `RESULTS_SF2C1_CONF/` has no case-insensitive name collision;
- the confirmation items match the recorded sha256.

The chain also refuses on a collision. A smoke test of the gate and of the E0 call path ran on an untrained model with E0 items only; the confirmation items were not used.

## 7. Determinism (disclosure)

**Check.** `sf2c1_determinism.py`, run before this freeze. It runs the frozen `sf2c1_train.main` with seed 99 and 2,000 updates, with the thread count pinned by a wrapper. Output: `RESULTS_SF2C1_DET/`.

| Setting | Runs | Final state hash |
|---|---|---|
| 2 threads (training setting) | t2a, t2b, t2c | `7155828a6126ecab` × 3 |
| 1 thread | t1a, t1b | `0bf744e90b84f495` × 2 |
| Development resume test (2 threads) | c1, r / c2 | `7155828a…` / **`f9cc6de6…`** |

**Reading:**
- At 2 threads, 5 of 6 uninterrupted or resumed runs end bit-identical. The development c2 is the single divergent run.
- At 1 thread, the 2 runs are identical. A different hash from 2 threads is expected, since the reduction order differs.
- So the non-determinism is **intermittent and rare**, not systematic. The cause is not identified; a thread-scheduling effect in a parallel reduction is plausible.

**Consequence:**
- Confirmation keeps 2 threads (frozen, comparable to development).
- Bit-reproducibility of a retrained run is not guaranteed and is disclosed.
- Evaluation is forward-only and deterministic.

## 8. Budget (this card alone)

| Item | Estimate |
|---|---|
| 4 runs | 4 × about 2.1 h (development: 2.07 h and 2.03 h) |
| Evaluation (primary and E0 on 4 models) | about 0.8 h |
| **Expected total** | **about 9.3 h** |
| **Cap (wall-clock, chain start to evaluation end)** | **16 h, no extension** |

If the cap is reached before the evaluation: stop and report. No label is computed from partial runs.

## 9. Claims

- **If `CONFIRMED`:** "On 2L D3, task unchanged, SF2 with a zero-initialised causal one-token shift on q / k / v and one softmax over its local window and salience top-16 far keys (no far gate) learned far (distance 98–122) two-letter matching in the natural condition, in ≥ 3 / 4 new seeds, while the frozen SF2 and the (a) and (b) port packages did not (RL-057)."
- **Not claimed in any case:**
  - any mechanism;
  - that query-independent selection is solved in general;
  - efficiency or long-sequence benefits;
  - any public SF2 claim (owner-reserved);
  - anything about seeds 40 and 41 beyond development.
