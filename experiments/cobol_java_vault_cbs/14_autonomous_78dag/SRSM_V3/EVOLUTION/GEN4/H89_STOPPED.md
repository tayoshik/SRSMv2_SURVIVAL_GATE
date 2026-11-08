# H89 stopped before completion (2026-11-09); addendum to the H88 verdict

**What happened.**
- H89 (card `0fe5d5d`, code `6e6b504`) started 2026-11-09 08:17:34.
- It was stopped by Claude at 08:29:38, during D3 s6, near step 2,500.
- No H89 result exists. The partial log `RESULTS_H89/H68_D3_s6.log` is kept and not analysed. No branch is determined.

**Why it was stopped.** The owner forwarded an independent review of the H88 report (ChatGPT and Claude, 2026-11-09). It asked for an implementation check before any 48,000 run. The static code check was done (§1). It, and the existing ledgers, show that the H88 result was predictable from a recorded weakness. A longer budget cannot change a structural property of the selector.

The decision to stop falls within the owner's delegation of 2026-11-09 ("この程度の判断は、自律的に行ってよい"). It is recorded as a **deviation** from the H88 card's S3 next step ("48,000 updates first"). The H88 S3 verdict is not changed. The H88 48,000 branch is **not done**; the H88 series is closed at 24,000.

## 1. Static implementation check (code read, no compute)

Sources: `SF2/srsm_sf2_attention.py`, `GEN3/mt_subj.py`, `GEN4/ld_h68.py`.

**Training set-up.** No "frozen parameters" bug.
- AdamW over `model.parameters()` plus the aux head, with `weight_decay` 0. So `far_gate`, `mix` and `salience` are all trained, and no weight decay pulls them.
- "Frozen SF2" means a frozen specification, not frozen weights.

**Gradient paths.**
- `far_gate` enters `normalize` as a multiplicative scale on far-key mass, so it receives gradient.
- The salience receives gradient only through its additive score bias on the *selected* keys. The top-k indices themselves are not differentiable (by design).

**Structural point: W17, code-verified, `WEAKNESS_LEDGER.md`.**
- Salience sal_j = ⟨a, h_j⟩·λ_j does not depend on the query position. In MT-SUBJ-v3-DIST-2L the subject (query) is stated last.
- So at the decision position, the 16 far keys are chosen without knowing which row is asked for.
  - In layer 0, h_j is token plus position embedding only.
  - In layer 1, h_j has at most local (window 16) context, which does not contain the query.
- The relevant row is reached only by chance, about 16 / 167 of far positions. The only other routes are the state channel, which is a single gated vector that cannot be queried by content (W18), or multi-hop local paths.
- This was already observed in GEN3 N2 R1: SF2 far AUC 0.500 in 3 / 3 seeds, with top-k hit 1.29× chance (`GEN3/RUN2_VERDICT.md`).

**The H88 numbers match this prediction.**
- far AUC 0.487–0.500;
- accuracy ≈ 1/3;
- the far gate held near or below its init. Opening it would add query-blind far keys, which act as noise.

This is consistent with W17. It is not a measured attribution: the recall@k of the H88 checkpoints was not measured.

## 2. TG onset from existing logs (read only)

The first checkpoint with far AUC ≥ 0.65 in each TG run:

| Seed | H85 (24,000) | H86 (48,000) |
|---|---|---|
| 6 | none | 44,500 |
| 7 | 8,000 | 8,000 |
| 8 | 23,000 | 23,000 |
| 9 | 20,000 | 20,000 |

TG onsets are late: 3 of 4 come after 20,000. So "no signal at 24,000" alone would **not** have ruled out a late SF2 onset. The stop rests on the structural argument in §1, not on the flat curve.

## 3. Disclosure (Claude)

The H88 card, the H88 report and the H89 card did not cite W17 or the N2 R1 result. Both were in the repository's ledgers before H88 was registered. The recommendation to run SF2 at 48,000 was made without them.

Under W17, H88 tested an arm with a recorded structural blind spot for query-last retrieval. Its outcome (no far learning) was predictable. H88 does not inform the two-letter question for SRSM in general.

## 4. Consequences

- **H88:** S3 stands. Read it as "replication of W17 on the 2L generator at 24,000", not as a test of SF2's two-letter ability.
- **No positive control.** No arm reaches TWO_LETTER on 2L: TG 0 / 10 at 24,000 and 0 / 10 at 48,000 (H85 / H86). Any SRSM-side comparison on 2L lacks a positive control.
- **Owner decisions.** Every next step that could address W17 is a new arm or mechanism, and goes to the owner:
  - query-conditioned selection: QSAL (H27, falsified on MT-SUBJ v1 as `MECHANISM_NOT_ACTIVATED`; H47–H49 variants are listed);
  - a decision-position readout (H28 READOUT, the only GEN3 pass);
  - an associative state (H38).

  The positive-control question (a task or recipe on which some arm reaches TWO_LETTER) is a task or recipe change, and also goes to the owner.
