# SF2 C1 card: (b) shift plus unified softmax over the selected set, no gate (development stage)

**Authority:**
- The owner's integrated conclusion of the external discussion (2026-11-14).
- Owner approval of C1, the new arm, and its budget on 2026-11-15, with the recommendations in RL-058: signed channel off, peak_cap kept.

**Preceding records:**
- RL-057 (SF2 port `NONE`).
- RL-058 and `SF2_STRUCT_AUDIT.md`. The structural audit fixed the branch "run C1" (`347da78`) before the gradient breakdown.

## 1. Question

**Estimand.** In natural training (no forced evidence, no selector supervision), does removing the far gate's limit on mass let SF2 reach the registered far criteria? The test package keeps the shift that already gave near two-letter matching in (b).

**The single package C1.** It is fixed in advance; no other variant is added.
- **Shift:** q, k and v come from h_t + W h_{t−1}, with W zero-initialised. This is condition (b) of the SF2 port (`SF2Shift`).
- **Selection:** unchanged frozen SF2. That means local window 16, plus top-16 far keys by salience ⟨a, h_j⟩ · laminar_j, independent of the query. The salience is added as a score bias on the selected keys.
- **Normalisation:** one softmax over the allowed set (local ∪ selected far). It replaces the shifted-L1 positive channel, the signed channel and the far-gate scaling. far_gate and mix remain in the state dict but are unused, so they get no gradient.
- **Kept as frozen:** peak_cap (applied after the softmax), laminar, the state channel and dropout.
- **Code:** `SF2/srsm_sf2_c1.py` (`SF2C1`, `install`). It works by class reassignment on built SF2 modules. `srsm_sf2_attention.py` and `srsm_sf2_port.py` are not modified.

**Reading of a pass (limited).** A pass means only that under C1, SF2's query-independent selection plus ungated mass suffices at 48k. It does not mean the selection problem is solved in general. Selection rate and within-candidate attention are reported descriptively (the diagnosis card) to show which stage changed.

## 2. Training

The recipe is exactly that of `sf2p_train.py` / H88:
- λ = 1.0 (aux = queried slot);
- AdamW 3e-4, betas (0.9, 0.95), wd 0;
- batch 16, clip 1.0;
- per-seed data `MTv3d2l-train-D3-d<SEED>` and order `MTv3d-order-D3-<SEED>`;
- 48,000 updates;
- checkpoint every 1,000, with sealed loss logs.

Implementation: `sf2c1_train.py`, with tags `SF2C1_s<SEED>`. Development seeds are **40 and 41**; these were already opened under the SF2 port and serve here as development seeds only.

## 3. Evaluation and criteria (unchanged from the SF2 port and L1 addendum A)

**Items.** New items from RNG `MTv3d2l-SF2C1-dev-eval`: 1,000 far and 500 near (D3).

**Per seed, `FAR_PASS` requires all of the following** (context bootstrap 95 % lower bounds, `l1_confirm_eval_a`):
- far min_q C_m LB ≥ 0.80;
- triple LB ≥ 0.80;
- disc_H_P1 LB ≥ 0.90 and disc_H_P2 LB ≥ 0.90.

Near is reported, with `NEAR_COLLAPSE` if the near min_q LB is below 0.50.

## 4. Labels and what follows (fixed)

| k (FAR_PASS of 2) | Label | Next |
|---|---|---|
| 0 | `NONE_CLOSE` | Close the natural-training SF2 port line with the closing sentence below. Partial improvement does not add variants. |
| ≥ 1 | `PASS_TO_CONFIRM` | Confirmation stage on a new card: 4 new seeds (50–53) and the unopened confirmation set (§6). The 2 development runs do not count toward confirmation. |

**Closing sentence (used only for `NONE_CLOSE`):**

> 現行 SF2、問い依存 selector を加えた (a)、L1 型 shift を加えた (b)、および (b) に選択集合の上での統合 softmax を加えた C1 は、48k・開発用 seed で遠方の登録基準に届かなかった。shift は近傍の照合を改善したため、失敗は shift の全面的な無効ではなく、現行 SF2 の遠方経路に固有の制約と整合する。測定した段（候補選択と注意の質量）の診断値を併記する。この結果は、現行設計への自然な移植が成立しなかったことを示す。異なる k、問いに依存する選択、soft routing、より長い学習を含む SF2 系一般の不可能性は示さない。

**Separate lines, not started by this card:** selector position supervision, a query-conditioned q·k top-k reference, a longer-sequence task, and a modified (a) (no wiring fault was found).

## 5. Implementation checks (before training): `sf2c1_checks.py` → `RESULTS_SF2C1/IMPL_CHECKS.json`, `ALL_PASS` true

- The initial state is bit-identical to condition (b) for the same seed, and so is the head.
- With `unified_on` off, the output equals (b) exactly. The selection equals frozen SF2.
- The softmax rows sum to 1 on the allowed set and are 0 outside it. There are 16 far keys per row.
- far_gate and mix get no gradient.
- Causality holds for block 0 with a non-zero shift.
- The oracle hook selects the forced positions.
- Parameter count: 155,121.
- Timing: 0.138 s per step, about 1.84 h per 48k run, with RSS 724 MB.

A smoke test of the evaluation code ran on an untrained model. It checked only that the code runs and that the gate refuses; no trained model and no development values were involved.

## 6. Opening rule and operations

**Fail-closed.** `sf2c1_eval.py` writes nothing unless all of the following hold:
- the marker `RESULTS_SF2C1/C1_FROZEN` exists (written at this card's freeze commit);
- both final files exist with cond `c1`, the right seed and 48,000 steps;
- `run.log` has a `done` line with 48,000 steps for each;
- `RESULTS_SF2C1/` has no case-insensitive file-name collision.

The chain also refuses on a collision. Tags `SF2C1_s*` are distinct from all `SF2P_*` tags. The manifest (sha256 of each final file) is written into the result.

**Chain** (`sf2c1_chain.sh`):
- Resume test first: seed 99, 2,000 updates; c1 and c2 uninterrupted, r stopped at 1,000 and resumed. It requires bit-exact c1 = r, and reports determinism c1 = c2.
- Then s40, then s41, then the evaluation.
- On a crash, resume from a checkpoint only if the resume test passed; otherwise one restart from scratch.

**Confirmation set, recorded now and unopened** (`sf2c1_confirm_set.py` → `RESULTS_SF2C1/CONFIRM_SET.json`):
- RNG `MTv3d2l-SF2C1-confirm-eval`, 1,000 far and 500 near;
- sha256 far `0485a4b7…bdd690`, near `2ac9f8c4…a807`;
- seeds 50–53, unused anywhere in this project;
- far token overlap with the development set: 0.

## 7. Budget (registered by card, not summed across the line)

**This card:** structural audit (done, ≈ 0.2 h) plus the C1 development stage, **cap 10 h of wall-clock** from chain start to the evaluation's end. This covers the resume test, 2 runs and the evaluation. **No extension.** Expected: about 0.25 h resume test, 2 × 1.8–2.6 h runs and about 0.7 h evaluation, about 6 h in total.

**If the cap is reached before the evaluation:** stop and report. The label is not computed from partial runs.

**Confirmation stage:** a separate card with its own budget (12–16 h, set on that card). The previous "normal cap 20 h" is treated as a **stopping rule per card**.

## 8. Not claimed

- Any mechanism.
- "SF2 cannot".
- Anything about a different k, query-conditioned selection, soft routing or longer training.
- Any public SF2 claim, which stays owner-reserved.
