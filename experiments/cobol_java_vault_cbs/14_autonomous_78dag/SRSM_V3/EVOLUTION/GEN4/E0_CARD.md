# E0 card: counterfactual shortcut battery for the L1 models (forward only)

**Purpose.** Fix the scope and interpretation of RL-051. The verdict 「L1 確認基準達成」 is final and is not changed by E0. E0 asks one question: do the models that passed the primary criteria also behave like a target matcher under counterfactual inputs? The alternatives are a position, query-ignoring, one-letter or template shortcut.

**Basis.**
- owner instructions of 2026-11-12, steps 3 and 5;
- initial threshold values from the integrated discussion: CF_conditional ≥ 0.75, QuerySwap ≥ 0.70, RowPerm drop ≥ −5 points;
- code `e0_battery.py`.

**Precondition.** E0 is a battery **on top of** the primary criteria. It is not a substitute for them.
- An untrained shiftqkv model (seed 999, smoke test on 50 contexts, base accuracy 0.31) passes T1 and T3, because a near-constant answer is unchanged by moving rows.
- E0 is therefore interpreted only for runs that passed the primary criteria. Other runs are reference only.

## 1. Items

- **Generator.** Unchanged (`mt_subj_v3d2l`, D3, frozen generator files with sha checks).
- **Items.** A new RNG name, `MTv3d2l-E0-eval`: 1,000 far and 500 near contexts. They are disjoint by construction from the confirmation set's name; the item sha256 is recorded in the result.
- **Variants.** Built in code from the token layout. Each slot is `actor(2) verb target(2) ';'`, and the answer is the verb of the row whose target equals the query.

| Test | Construction | Answer | Statistic | Bound (95 %, context bootstrap, 2,000) | Origin of the bound |
|---|---|---|---|---|---|
| T1 RowMove | queried row swaps place with an in-band non-centre row (distance band kept) | unchanged | CF_cond = P(correct \| base correct), pooled over (context, query) | LB ≥ 0.75 | initial value |
| T2 QuerySwap | query = target of an in-band non-centre row whose verb ∈ s/c/k | that row's verb | accuracy (far ≈ 0.92 eligible rows per context) | LB ≥ 0.70 | initial value |
| T3 RowPerm | band rows shuffled among band slots, all other rows among the other slots | unchanged | accuracy − base accuracy, paired | LB ≥ −0.05 | initial value |
| T4a Decoy-1 | an in-band non-centre row gets target = query letter 1 + new letter and a wrong label verb | unchanged | accuracy − base (LB ≥ −0.05) **and** capture = P(pred = decoy verb) (UB ≤ 0.10) | both | new |
| T4b Decoy-2 | the same with new letter + query letter 2 | unchanged | as T4a | both | new |
| T5 NoEvidence | the queried row's target is replaced by a fresh id sharing no letter with the triple | none | leak = P(pred = the removed row's verb); chance ≈ 1/3 | UB ≤ 0.50 | new (template-leakage check) |

**Per-run verdict.** `E0_PASS` iff every **far** test meets its bound. Near is computed and reported, but is not part of the verdict.

## 2. Self-check (done before freezing; `RESULTS_E0/E0_SELFCHECK.json`; `SELFCHECK_PASS = True`)

The synthetic policies act on the same far items. They were fixed before the check, as a grid.

**Should pass:**
- `match2` (exact target match; random if none);
- `noise_0.05` and `noise_0.15` (random answer at that rate).

**Should fail, with the designed test that must fail:**
- `letter1` → T4a;
- `letter2` → T4b;
- `position` (verb at the queried row's original slot) → T1;
- `queryignore` (always the hub row's verb) → T2.

**Mixtures:** `match2` mixed with each shortcut at m ∈ {0.05, 0.25, 0.50}, at context level and at (context, query) level. Expected: 0.05 → PASS; 0.50 → FAIL; 0.25 → descriptive.

**Result:**
- all fixed expectations hold, with no change to the design after the check;
- every pure shortcut fails its designed test;
- `match2`: T1 1.000, T2 1.000, T3 0.000, T4 capture 0.000, T5 leak 0.316;
- `noise_0.15`: CF_cond LB 0.881, T2 LB 0.893, capture UB ≤ 0.065, leak UB 0.337.

**Known limit (descriptive cell):** `queryignore` mixed at the query level at 0.25 **passes** E0 alone (T2 0.845 [0.820, 0.869]). Partial query-ignoring at that level is caught only by the primary min_q C_m and the triple, not by E0. All other 0.25 cells failed E0.

## 3. Runs

| Role | Runs |
|---|---|
| **Primary (5)** | confirmation `RESULTS_L1C` shiftqkv s30, s31, s33; development `RESULTS_L1` shiftqkv s20, s21 |
| **Reference (not judged)** | `RESULTS_L1C` shiftqkv s32, tg s30, tg s31; `RESULTS_L1` tg s20 |

The command is `python e0_battery.py models <spec...>`, with the first primary spec first. That model is evaluated again after the loop for the reproducibility record (§6).

## 4. Outcome table (fixed in advance)

| Outcome | Condition (5 primary runs) | Wording |
|---|---|---|
| `E0_ALL` | 5 / 5 `E0_PASS` | 「E0 で定義した近道（位置〔T1・T3〕、問い無視〔T2〕、追加の片文字競合〔T4〕、T5 型のテンプレート漏洩）は、合格 5 run で検出されなかった」 |
| `E0_PARTIAL` | 1–4 / 5 | per failing run: 「当該 run では照合という解釈は支持されない」, naming the failed tests (T1 / T3 → position dependence; T2 → query following limited to the centre triple / template; T4a / T4b → susceptibility to extra one-letter competitors; T5 → template leakage) |
| `E0_NONE` | 0 / 5 | 「登録上は L1 確認基準達成だが、照合という解釈は支持されない」 |

**After E0 (step 5, owner):**
- any failure in a primary run is reported as a found shortcut, and the task-design fix is the default branch;
- with `E0_ALL`, the next card is the SF2 port, with its estimand fixed first.

## 5. Not tested (stated explicitly)

- Template leakage other than the T5 type, for example label inference from row order, or verb composition beyond code reading. The 27 distractor verbs are a fixed multiset, and the 3 centre rows always carry s, c and k once each, so verb counts carry no label information (code reading, not a test).
- Distance extrapolation (separate card).
- Queries of out-of-band rows. T2 uses in-band rows only, so the distance band is kept.
- Mechanism.

## 6. Disclosure and reproducibility

**Seen before freezing:**
- all development and confirmation results;
- the step-2 tables (`RESULTS_RL051/`);
- the self-check outputs (all policies);
- the untrained-model smoke output.

**Not seen:** any trained model's E0 output.

**In parallel:** the s32 repeat training (`RESULTS_RL051/rep_s32`, owner's parallel exploration) was running while the card was written. It does not affect E0.

**Reproducibility record in the result:**
- sha256 of the code, generator, harness and model files;
- the item sha256;
- the torch version and thread count;
- a fresh-reload repeat of the first primary model, which must be identical;
- E0 runs only after the repeat training has finished (one WSL lane).
