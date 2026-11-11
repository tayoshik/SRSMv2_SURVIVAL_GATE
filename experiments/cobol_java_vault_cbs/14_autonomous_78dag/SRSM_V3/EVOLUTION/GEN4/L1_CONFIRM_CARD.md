# L1 confirmation card (FROZEN before any confirmation run)

**Approval.** Owner approved the draft as written ("承認", 2026-11-11): budget 5.5 h normal / 7.0 h absolute, near level 0.50, success level as in section 3. Code: `l1_train.py` (unchanged), `l1_harness.py`, `l1_confirm_eval.py`, `l1c_chain.sh`.

**Basis.** `L1_DEV_RESULT.md`: D1_PROMISING, with candidate `shiftqkv`.

**Owner decisions:**
- the budget;
- the near margin;
- the success level.

The other items follow the development card.

## 1. Arms and seeds

| Item | Proposal |
|---|---|
| Candidate | `shiftqkv` (as frozen in `l1_model.py` / `l1_train.py`, 48k) |
| Concurrent control | `tg` |
| Seeds | **30, 31, 32, 33** for the candidate, **30, 31** for TG. All new; development seeds are not reused, and no seed is replaced for poor performance |
| Order | sq30 → tg30 → sq31 → sq32 → tg31 → sq33 |
| Operations | As the development card: resume test, bit-exact resume, sealed logs, evaluation after all runs are valid, watcher stop rule |

## 2. Evaluation

- Harness: `l1_harness.py`, natural condition.
- Contexts: 1,000 far and 500 near, from a new RNG name, `MTv3d2l-L1-confirm-eval`.

## 3. Rules (frozen)

**Per candidate seed: `TWO_LETTER_FAR` iff all of the following hold:**
- **(P1)** far min_q C_m 95 % LB ≥ **0.80**;
- **(P2)** far triple over all 6 permutations ≥ **0.80**;
- **(P3)** far disc_H_P1 ≥ 0.90 and far disc_H_P2 ≥ 0.90;
- **(N)** near min_q C_m 95 % LB ≥ **0.50**.

Rationale for (N): it is an absolute level, not a difference to TG. TG's near is about 0 (letter-2 only), so a difference from TG is meaningless. The value 0.50 sits just above SF2 H88's near C_m of about 0.48–0.50.

**Overall:**

| Outcome | Condition | Wording |
|---|---|---|
| C1 | `TWO_LETTER_FAR` in ≥ 3 / 4 seeds | "L1 positive control established" |
| C2 | 1–2 / 4 | "learnable but seed-dependent"; no automatic extension |
| C3 | 0 / 4 | "not confirmed"; return to the owner with the development result |

**TG control.** Reported. If any TG seed meets (P1), this is flagged as "TG baseline differs from history", and C1 / C2 may be read only together with that flag.

**Shortcut table.** Carried over: every listed shortcut fails (P1) and (P2).

## 4. Claims

- **C1:** "On 2L D3, task unchanged, a 2-layer causal transformer with a zero-initialised causal one-token shift feeding q, k and v learned far (distance 98–122) two-letter matching in the natural condition, in ≥ 3 / 4 new seeds, while plain TG did not."
- **Not claimed:**
  - anything about SF2, its selector or its gate;
  - that plain TG cannot (it did not, within 48k and the seeds tested);
  - the mechanism.

## 5. Budget (measured about 0.75 h per 48k run)

| Item | Estimate |
|---|---|
| Resume test | 0.1 h |
| 6 runs | ≈ 4.5 h |
| Evaluation | ≈ 0.4 h |
| **Normal cap** | **5.5 h** |
| **Absolute cap** | **7.0 h** (one rerun of a run judged invalid before opening) |

## 6. After C1 (separate cards, owner)

- Port the one-token shift into SF2: either into the selector query (A2 with the shift), or as a prior for SF2's attention input.
- Mechanism probes on the confirmed models (forward only).
