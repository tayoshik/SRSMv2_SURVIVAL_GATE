# SF2 structural audit (no training), after the SF2 port development result `NONE`

**Basis.** The integrated conclusion of the external discussion (owner, 2026-11-14).
- **Required items (5):** the mixing formula; the unit of the local window; the unit of the needed tokens; the main-loss vs aux gradient breakdown; and the definitions and denominators of C_m, disc, "84 %" and "2 %".
- **Branch rule (2.3).** Close without C1 only if the specification shows that the needed representation cannot be held in the candidate set (capacity or identifiability fails). Otherwise run C1.

**Order of work.**
- Items 1–3 and 5 come from code reading. The branch decision below was fixed from them **before** item 4 was computed.
- Item 4 is descriptive and does not enter the branch.
- Sources: `SF2/srsm_sf2_attention.py` (frozen), `SF2/srsm_sf2_port.py`, `sf2p_train.py`, `sf2_diag.py`, `l1_harness.py`, `mt_subj_v3.py` / `mt_subj_v3d.py` / `mt_subj_v3d2l.py`, `GEN3/mt_subj.py`.

## 1. Mixing formula

**Frozen SF2 (B, and (b), which inherits `normalize`).** `SF2Attention.normalize` works as follows:
- pos_j = max(0, score_j − min over all allowed keys). The allowed keys are the local ones plus the selected far ones.
- Each far key's pos is multiplied by σ = sigmoid(far_gate). The whole vector is then divided by its sum.
  - The far share is σ·S_far / (S_loc + σ·S_far).
  - The signed channel is scaled the same way.
- The mixture is (1 − m) · pos + m · signed, with m = sigmoid(mix) (init about 5 %), followed by `peak_cap`.

**Consequences:**
- The gate is a **soft** cap, not a hard one. Far mass can exceed σ only if S_far is larger than S_loc by a factor of about 1/σ (about 50–80 at the observed σ 0.01–0.03).
- The normalisation is shifted-L1, which is linear in score differences, not exponential. Reaching that factor therefore needs score gaps of the same order.
- With comparable pos values over 16 local and 16 far keys, far share ≈ σ / (1 + σ). This matches the observed far mass on the queried row (≤ 0.025) in B and (b).
- **Reading: B and (b) are consistent with a gate-limited far mass** that did not open (σ ≤ 0.03).

**(a) (`SF2QSel`, separate normalisation).** Local and far keys are normalised separately and mixed as (1 − ρ) · local + ρ · far, with ρ = sigmoid(far_gate).
- Far mass is therefore **hard-capped at ρ** (0.07–0.14 at 48k).
- The observed layer-1 far mass on the row was 0.017–0.021. That is about 0.15 of ρ, close to uniform over the 16 selected keys for a row with 2–3 selected tokens.

**Gradient structure (from the code).**
- `top-k` is hard. Salience (B, (b)) and the selector score ((a)) receive gradient only through the additive bias on keys **already selected**.
- An unselected queried row receives no signal.
- far_gate receives main-loss gradient only to the extent that far values already help the loss. This is the "chicken and egg" structure.

## 2. Unit of the local window

The window is **16 tokens**: `local = j > t − 16`.
- At the decision position 182, the local window covers 167–182.
- That is the query (180–182), ';' at 179, and slots 28–29 completely. Slot 27's target tokens (165, 166) are outside.
- **Near items** (centre slots 25–29, distance 3–32) are therefore read partly through the far path: slots 25–27 are far for the target tokens at 182.
- So the near improvement under (b) is not purely a local-path result (descriptive; splitting near by window is exploratory and not done here).

**Far D3** (slots 10–14, target tokens at 63–88): far for both layers at 182.

## 3. Unit of the needed tokens; capacity and identifiability

**Row layout:** positions 6s, 6s+1 actor; 6s+2 verb; 6s+3, 6s+4 target; 6s+5 ';'.

**Far candidate set at 182:** positions 0–166, 167 tokens. k = 16 are selected.

**Needed per queried row at the decision layer (layer 1):**

| Unit | Tokens per row | For the 3 centre rows |
|---|---|---|
| Without shift | 3 (verb plus both target letters), or 2 if layer 0 has already merged the verb into a target token | 9 (or 6) |
| With shift ((b)) | 1 representative token (e.g. 6s+4, carrying both letters; the verb via layer 0) | 3 |

**Capacity:** 3, 6 and 9 are all ≤ 16. Capacity is **not** ruled out by the specification.

**Identifiability without the query** (B and (b) select independently of the query, so the set must contain all 3 centre rows):
- From content: centre verbs are one each of s, c and k, and distractors also carry s, c and k four times each. Distractor ids are random among the 240 ids. Content alone does not single out the centres.
- **From position:** in D3 training, far centres always lie in slots 10–14 (5 rows) and near centres in slots 25–29. The model has a learned absolute position embedding (`GEN3/mt_subj.py`: `nn.Embedding(T, d)`), so salience = ⟨a, h_j⟩ can mark the band.
- Holding all 5 band rows needs 5 tokens (one per row, shift), 10 (both targets) or 15 (verb and both targets). All are ≤ 16.
- **Identifiability is not ruled out by the specification.**
- **(a):** the query is available to the selector, so 2–3 tokens of the queried row suffice.

**Branch decision (fixed here, before item 4): capacity and identifiability are both possible by the specification, so the rule says *run C1*.** No "close without C1" holds.

## 4. Main-loss vs aux gradient breakdown (descriptive; computed after the branch was fixed)

**Aux definition (`sf2p_train.py`).** aux = cross-entropy of a linear head on the final-norm output at 182, predicting **the slot of the queried row** (`e[0][2]` = `cs[0]`), with weight LAMBDA. The recipe therefore already supervises "which slot" at the output, not at the selector.

**Script.** `sf2_grad_audit.py` → `RESULTS_SF2P/SF2_GRAD_AUDIT.json` (appended after commit `347da78`).
- 8 fixed batches of 16 per seed, eval mode, unclipped. Norms are of the gradient summed over the batches.
- far_gate is a scalar, so its "cos" is only the sign agreement (±1). The sign itself was not stored.

**Selector-side groups, gradient norm main / aux (ratio aux ÷ main), at 48k:**

| Run | l0 salience | l1 salience | l0 far_gate | l1 far_gate | sal cos l0, l1 |
|---|---|---|---|---|---|
| B40 | 0.061 / 0.090 (1.5) | 0.055 / 0.123 (2.3) | 0.075 / 0.102 (1.4) | 0.086 / 0.253 (2.9) | +0.83, +0.94 |
| B41 | 0.051 / 0.089 (1.8) | **0.692 / 0.227 (0.3)** | 0.006 / 0.001 (0.2) | 0.174 / 0.481 (2.8) | +0.67, +0.62 |
| b40 | 0.049 / 0.086 (1.8) | 0.040 / 0.202 (5.1) | 0.082 / 0.166 (2.0) | 0.053 / 0.499 (9.4) | +0.80, +0.91 |
| b41 | 0.472 / 0.310 (0.7) | 0.012 / 0.029 (2.4) | 0.019 / 0.046 (2.4) | 0.014 / 0.049 (3.4) | +0.98, +0.88 |

**(a), selector score parameters, main / aux (ratio) and cos, at 48k:**

| Run | Layer | sel_u | sel_v | far_gate |
|---|---|---|---|---|
| a40 | l0 | 0.116 / 0.210 (1.8), cos +0.27 | 0.677 / 0.917 (1.4), cos +0.06 | 0.306 / 0.231 (0.8) |
| a40 | l1 | 0.015 / 0.024 (1.6), cos +0.02 | 0.424 / 0.649 (1.5), cos +0.03 | 0.261 / 0.378 (1.4) |
| a41 | l0 | 0.087 / 0.292 (3.4), cos +0.19 | 0.301 / 1.010 (3.4), cos +0.44 | 0.034 / 0.077 (2.3), sign opposite |
| a41 | l1 | 0.019 / 0.142 (7.6), cos −0.10 | 0.280 / 1.620 (5.8), cos −0.06 | 0.006 / 0.260 (44), sign opposite |

**At step 0 (all conditions):**
- far_gate main-loss gradient: 2·10⁻⁴ to 4·10⁻³, against q/k/v at 0.7–1.1.
- (a): sel_v gradient is exactly 0 for both losses, as expected with U = 0. sel_u: main 0.002.

**Reading (descriptive):**
- The aux gradient is larger than the main gradient on the selector-side parameters in most runs. Ratios are 1.4–9.4 in B and (b), and up to 44 on (a) s41 far_gate. The exceptions are B41 l1 salience and b41 l0 salience, where main is larger.
- In B and (b), main and aux salience gradients point the same way (cos +0.6 to +0.98). The aux (predict the queried slot) does not oppose the main loss there.
- In (a), the selector gradients from main and aux are nearly orthogonal (|cos| ≤ 0.44, mostly ≤ 0.1). In a41 the two losses push far_gate in opposite directions.
- At initialisation, far_gate's main gradient is about 10⁻³ of the q/k/v gradient. This is consistent with the chicken-and-egg structure in §1.
- "Aux dominated" (agenda A-4) is therefore only partly supported. Aux is larger in magnitude, but in B and (b) it is aligned with the main loss. Domination with misalignment is seen only in (a), most clearly in s41.

## 5. Definitions and denominators

**C_m (per context and query, `l1_harness.per_ctx_cm`).** Over the 6 verb permutations of the context, C_m = cnt_q / 6 − max over other roles of cnt_o / 6, where cnt_r is the number of permutations whose prediction equals role r's verb.
- Uniform random: about −0.13.
- **A prediction that does not depend on the far verbs** (for example a constant answer): each role gets cnt = 2, so **C_m = 0 exactly and disc = 0.50 exactly**.
- The far result (C_m −0.018 to −0.002, disc 0.497–0.501) therefore means: **no use of the far verbs was observed**, i.e. the output is invariant to the verb permutation. This is not "one-letter hesitation".
- Wording correction to the agenda: "C_m = 0 is one-letter hesitation" is one of several states that give C_m = 0.

**disc(a, b) (`l1_harness.disc`).** The mean over (context, query ∈ {a, b}) with a non-zero denominator of cnt_q / (cnt_q + cnt_other).

**"84 %" and "2 %" (`sf2_diag.selection`).**
- Decision position 182, per layer, 300 far contexts × 3 queries = **900 (context, query)**.
- `sel_any` = either target token (6s+3 or 6s+4) of the queried row is among the 16 selected far keys. "84 %" is B s41, layer 1, `sel_any` = 0.844.
- `sel_both` = both target tokens are selected. "2 %" is the maximum `sel_both` of (a) (a41, layer 0: 0.019).
- `mass_on_row` = |w| at 182 summed over the row's 6 tokens, averaged over heads.
- These are token-unit, not row-unit, counts.
