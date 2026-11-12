# s32 exploration (owner 2026-11-12, parallel to E0; exploratory, no verdict)

## 1. Same-setting repeat training (four stages)

`RESULTS_RL051/rep_s32`: `l1_train.py shiftqkv 32`, same code, run 2026-11-12.

| Stage | Result |
|---|---|
| 1. Data list and order | Identical by construction: same RNG names `MTv3d2l-train-D3-d32` and `MTv3d-order-D3-32` |
| 2. Checkpoint hashes, every 1k | **48 / 48 identical** |
| 3. Final state hash | `722aaec84d89ba5f` = original; `.pt` sha256 `778788548241a6ad` = original; sealed loss file byte-identical (compared with `cmp`, contents not viewed) |
| 4. Evaluation output | Identical. It follows from 3, since the reload evaluation is exact (RL051 audit §1) |

**Reading:**
- **s32's partial far result is a reproducible property of this seed** (data, order and init together). It is not a nondeterminism artefact.
- The intermittent nondeterminism seen in the confirmation resume test did not occur in this 48k run.

## 2. Score difference H − P2 (far; mean probability over the 6 permutations, from `dump_*.json.gz`)

The histogram has 10 bins of width 0.2, from −1 to 1.

| Run | Query | Median p(q) − p(other) | Share < 0 | Histogram (−1 → 1) |
|---|---|---|---|---|
| s32 | H vs P2 | 0.517 | 0.148 | 1 1 7 31 108 137 56 243 232 184 |
| s32 | P2 vs H | 0.523 | 0.140 | 1 0 10 28 101 134 48 286 187 205 |
| s33 (pass) | H vs P2 | 1.000 | 0.002 | 0 1 0 1 0 5 5 3 2 983 |
| TG s31 | H vs P2 | 0.006 | 0.462 | 0 2 5 34 421 493 30 9 5 1 |

**Reading:**
- s32 is **bimodal**. About a quarter of the contexts (bins −0.2 to 0.2: 245 / 1,000 for H) sit at TG-like indifference between H and P2. Most of the rest separate them at 0.4–1.0.
- So s32's letter-1 weakness is **context-dependent**, not a uniform reduction of sensitivity. What separates the two groups of contexts is not analysed (no feature was tested).

## 3. Already reported elsewhere

- Error destinations with chance base rates, and distance bins: `STEP2_READING.md` §4 and `RL051_AUDIT.md` §6.
- Far accuracy by distance is non-monotone (0.64 / 0.81 / 0.66 / 0.77).
- P1-query errors split at the chance rate between H and P2.
- E0 (reference): s32 far fails T2 and T4; s32 near passes (`E0_RESULT.md`).

## Not done

- Opening the sealed loss logs. The owner's order asks for a first diagnosis card to be saved before they are opened.
- Forward interventions on the shift component.
- Causal attribution among data, order and init. That would need runs that cross them, which is a training card for the owner.
