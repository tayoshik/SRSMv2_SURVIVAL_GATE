# H100 registration: inference-time Oq-m (gate bypass) on existing checkpoints (forward only; post hoc relative to H97)

**Source.** The owner forwarded the integrated conclusion of the Stage-1 approval round (`Stage1_approval_judgment.md`, 2026-11-10), note ①. Its first autonomous item is to check whether the H97 oracle bypassed the gate.

**Finding (code).** It did not. `h95_diag.fwd` scales forced far positions by σ(gate) like any other far key; only the selection is forced. The 10–23 % mass (H95 explore) is after the gate. For H88 (σ ≈ 0.02) the H97 oracle delivered about 1 % of the mass, so its negative is weak there.

**Diagnostic** (no training, no update). For each existing model (H88 s6–9, H94 s6–9), at inference only:
- **Oq-m:** the queried centre row's verb and target positions (3) are forced into the far top-k and get scale 1 (gate bypass). This is the Stage-1 arm specification (`h99_prep.fwd`).
- **sham₃-m:** the same, for one in-band non-centre row chosen by a hash of (context, role).
- **actual:** no forcing.

**Measures.**
- The verb-permutation diagnostic on 300 far contexts: C_m per context, F, Q.
- Paired context bootstrap (2,000) for Oq-m − sham₃-m and Oq-m − actual.
- Far triple accuracy.

**Rule (fixed now, before running).**
- A model is **recovered** iff its paired C_m difference (Oq-m − sham₃-m) has point > 0.10 and LB > 0.
- If **≥ 3 of 4** seeds of either arm (H88 or H94) are recovered, the result reads "the reader already reads supplied content; the problem is selection and the gate". Stage 1's question then partly changes, and **the owner reconsiders Stage 1** before any training.
- Otherwise Stage 1 proceeds as approved, with the result recorded as a post-hoc forward diagnostic.
- H97's registered predictions are not changed.

**Also in this run** (autonomous items 3–5):
- **Unit checks under forcing:** the selected far count is always 16 (k); forced positions are not double-counted; the number of pushed-out keys is recorded.
- **Aux-loss audit** (code facts recorded).
- **C_m bootstrap coverage** on a synthetic noisy matcher: repeated small samples against a large-sample truth.
- **H94 near baselines** tabulated from H96.

**Amendment before the run.** The sham row hash in `h99_prep.forced_rows` includes the verb tokens. Verb permutation would then move the sham row between permutations. H100 hashes the context tokens **excluding verbs**, plus the role. The Stage-1 card must use the same verb-free hash.
