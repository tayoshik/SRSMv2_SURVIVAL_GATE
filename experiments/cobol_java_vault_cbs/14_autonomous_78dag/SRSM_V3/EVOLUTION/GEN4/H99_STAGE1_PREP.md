# H99 Stage-1 preparation checks (no training, no probe, no update)

**Source.** The owner forwarded the integrated conclusion of the judgment round (`H97_H98_judgment_discussion.md`, 2026-11-10). This file covers its autonomous items 1–9.
- Code: `h99_prep.py`. Results: `RESULTS_H99/H99_PREP.json`.
- **Incident:** the WSL VM restarted at about 09:03 during the first run. It was not operator-initiated; it is the second such restart. The run was repeated once (deterministic). The interrupted log is kept as `h99_interrupted_1.log`.
- The repeat finished in 299 s. Its runner's last log line failed because of a typo in my script (`>>>`), not in the analysis.

**Answers to the integrated conclusion's checklist.**
1. **The 10–23 % attention mass (H95 explore) was measured after the gate.** `normalize` multiplies the far `pos` by σ(gate) before the row normalisation, and the mass was read from that output.
2. **Row / distance table.** `dist(slot) = 182 − 6·slot`. The D3 band (slots 10–14) is at distance 98–122. Every far item has **exactly 2** in-band non-centre rows (1,000 / 1,000), so a distance-matched sham₃ always exists. The H98 "26–182" came from the H95 sham definition, which drew from slots 0–26.
3. **H97's sham rows** lay in the band in only 7.6 % of cases. The H97 sham invariance (0.86–0.97) is therefore not distance-matched.
4. **Generator audit** (20,000 far items):
   - the joint label permutation over (H, P1, P2) is uniform: 3,285–3,386 per permutation;
   - 44 % of sham-row verbs are label verbs (`VERBS = sckrpnw`, `LABELS = sck`);
   - the sham verb equals the correct label at 0.146, against 0.143 under independence. The sham choice (a hash of context tokens and role) does not leak the label.
5. **Empirical triple null** (labels from another context, 20 shuffles):
   - far: ≤ 0.006;
   - near: ≤ 0.094 (H88).
   - So max(1/6, empirical null) = **1/6** for the R2 floor.
6. **Effective attention mass on the 3 forced positions at init** (decision position, layers 0 / 1, seeds 6–9):

| | gate init −4 | gate init 0 |
|---|---|---|
| Oq-m (bypass) | 0.14–0.17 | 0.10–0.12 |
| sham₃-m (bypass) | 0.14–0.17 | 0.10–0.12 |
| Oq-pos (no bypass) | **0.003–0.004** | 0.05–0.06 |

Oq-pos at −4 delivers almost nothing, so that combination is invalid. Oq-m and sham₃-m receive equal mass.

7. **Unit checks:**
   - the override without forcing equals the stock H88 s6 model (maximum difference 0.0);
   - the bypass is one code path for both arms;
   - the offsets include the verb (slot·6 + 2, +3, +4);
   - the sham choice uses no label.
8. **Aux teacher.** The target is `e[2]` = the queried centre row's slot (`ld_h68.py:66`), which is query-dependent. It is predicted by a head on the decision representation z, not by the salience. So it is achievable without a query-dependent salience, if the selector brings all three centre rows (the band) into reach and the reader picks the queried one. **Salience alone cannot achieve it.** The aux gradient reaches the salience only through selected keys. This is consistent with the large aux share of the gate and salience gradient (H97 §3). λ = 1 can stay fixed, with this recorded.
9. **Stage-1 evaluation code:** paired context bootstrap on C_m and on triple accuracy, plus the absolute triple LB. Regression on synthetic models:
   - matcher vs verb-ignoring: positive, C_m difference +0.93 [0.90, 0.96];
   - identical models: negative, −0.011 [−0.029, 0.009];
   - fixed-role-H vs verb-ignoring: negative, −0.29.
10. **Card draft:** `GEN4/H99_STAGE1_CARD_DRAFT.md`. It is not frozen and not approved.
