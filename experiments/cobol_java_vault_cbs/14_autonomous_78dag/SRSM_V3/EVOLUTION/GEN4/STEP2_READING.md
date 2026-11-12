# Step 2 reading (owner 2026-11-12): four items

## 0. Fixed before tabulation (written before `step2_tables.py` was run)

**Disclosure.** Near H/P point values were already seen before this table was fixed:
- in `L1_CONFIRM_RESULT.md` (s32 near disc ≥ 0.97; TG near disc H/P2 0.500);
- in `RL051_AUDIT.md` §6.

The interval bounds and denominators had not been tabulated.

**Threshold.** The far registered value is reused, not a new one: disc LB ≥ 0.90 (addendum A §A1). Bounds are context-bootstrap 95 % bounds, 2,000 resamples, as stored in `L1_CONFIRM_EVAL_A.json`.

**Interpretation table (near; descriptive labels):**

| disc_H_P1 LB | disc_H_P2 LB | Label |
|---|---|---|
| ≥ 0.90 | ≥ 0.90 | `NEAR_BOTH_LETTERS` |
| ≥ 0.90 | < 0.90 | `NEAR_LETTER1_WEAK`; additionally `NEAR_LETTER1_IGNORED` if disc_H_P2 point ∈ [0.49, 0.51] and the H/P2 identical-prediction rate is ≥ 0.95 |
| < 0.90 | ≥ 0.90 | `NEAR_LETTER2_WEAK` |
| < 0.90 | < 0.90 | `NEAR_BOTH_WEAK` |

## 1–4. Results

The results are written after the tabulation (`step2_tables.py` → `RESULTS_RL051/STEP2_TABLES.json`, no forward).

### Pair definition (checked before the result is finalised)

- **Generator.** `mt_subj_v3d2l.hub_triple` returns `[h, h[0] + d, c + h[1]]`. So P1 shares letter 1 with H, and P2 shares letter 2.
- **Harness.** `h95_diag.items` sets `tri["P1"]` as the centre with `c[0] == h[0]` and `tri["P2"]` as the centre with `c[1] == h[1]`.
- Both are consistent with the harness docstring: disc_H_P1 needs letter 2, and disc_H_P2 needs letter 1.

### 1. Near H/P for all 6 runs

The denominator counts the (context, query) rows with a non-zero denominator; the maximum is 1,000 (500 contexts × 2 queries).

| Run | disc H/P1 [95 %], denominator | disc H/P2 [95 %], denominator | Label |
|---|---|---|---|
| shiftqkv s30 | 1.000 [1.000, 1.000], 1000 | 1.000 [1.000, 1.000], 1000 | `NEAR_BOTH_LETTERS` |
| shiftqkv s31 | 1.000 [1.000, 1.000], 1000 | 1.000 [1.000, 1.000], 1000 | `NEAR_BOTH_LETTERS` |
| shiftqkv s32 | 0.983 [0.976, 0.989], 994 | 0.979 [0.972, 0.985], 999 | `NEAR_BOTH_LETTERS` |
| shiftqkv s33 | 0.997 [0.994, 1.000], 1000 | 0.997 [0.994, 1.000], 999 | `NEAR_BOTH_LETTERS` |
| tg s30 | 0.873 [0.863, 0.882], 983 | 0.500 [0.500, 0.501], 1000 | `NEAR_BOTH_WEAK` |
| tg s31 | 0.976 [0.970, 0.982], 981 | 0.499 [0.499, 0.500], 1000 | `NEAR_LETTER1_WEAK` + `NEAR_LETTER1_IGNORED` |

**Note on tg s30.** Its disc_H_P2 point (0.500) and H/P2 identical-prediction rate (0.994) also meet the "ignored" pattern. The fixed table attaches `IGNORED` only to the `LETTER1_WEAK` row, so the label stays `NEAR_BOTH_WEAK`. This note is descriptive and changes no label.

### 2. C_m and min_q: definition and chance level

**Definition:**
- **C_m** per (context, query q) = follow_q / 6 − max over the other roles o of follow_o / 6.
- follow_r counts, over the 6 verb permutations of the 3 centre rows, how often the prediction equals role r's verb.
- **min_q C_m** = min over the 3 queries of the context mean of C_m. Its bootstrap takes the min inside each resample.

**Chance correction.** C_m is a contrast and is **not chance-corrected**. Its range is [−1, 1]:
- the perfect matcher scores 1;
- a policy that follows a fixed other role scores −1.

**Chance level.** Under a uniform random answer, each permutation follows exactly one role (the 3 centre verbs are a permutation of s / c / k). The exact expectation is then **E[C_m] = −0.132** per context, with SD 0.325, and P(all 6 permutations follow q) = (1/3)^6 = 0.0014.

**Consequences:**
- **C_m = 0 is not the chance level.** It is the value of a policy that is indifferent between q and its best competitor, as one-letter policies are (stage-0 shortcut table: min_q C_m ≤ 0.003).
- The registered bar of 0.80 is therefore 0.93 above uniform chance.

### 3. Triple: definition and comparison with the marginals

**Definition.** `triple_perm_all6` counts a context as a success iff all 18 predictions are correct (3 queries × 6 permutations). The denominator is the number of contexts (1,000 far, 500 near). The unit for bootstrap and counting is the context.

The table compares the observed value with two models built from the marginals:
- the independence model p^18, where p is the per-prediction accuracy;
- the query-block model Π_q P(all 6 correct | q), which allows full correlation within a query and none across queries.

| Run, band | Observed | p | p^18 | Query-block product |
|---|---|---|---|---|
| s32 far | 0.003 | 0.741 | 0.005 | 0.010 |
| s32 near | 0.842 | 0.974 | 0.622 | 0.843 |
| s33 far | 0.973 | 0.994 | 0.900 | 0.973 |
| s30 / s31 far | 0.995 / 0.999 | ≈ 1 | 0.993 / 0.996 | 0.995 / 0.999 |
| TG (all) | 0.000 | 0.34–0.65 | 0.000 | ≤ 0.001 |

**Reading:**
- In the passing runs and in s32 near, errors cluster **within a query**. Observed ≈ block product > p^18, so p^18 underestimates the triple.
- In s32 far, the observed value (0.003) is **below the block product** (0.010). Getting one query right goes with getting another wrong. This fits the H–P2 confusion: when the H and P2 predictions are identical, at most one of the two is right.
- So the near-equality of s32 far's triple with p^18 (0.72^18 or 0.741^18 ≈ 0.005) is **not** an explanation. It is a coincidence of two opposite effects: within-query clustering, and negative association across queries.

### 4. Identical-prediction rate: definition; s32 far errors on the H/P1 side

**Definition.** `ident_H_P2` is the share of contexts in which, on every one of the 6 permutation variants, the prediction under the H query equals the prediction under the P2 query. The variants are identical except for the 2 query tokens, so equal predicted roles are the same as equal predicted labels.

| Run, band | H = P2 | H = P1 | P1 = P2 |
|---|---|---|---|
| s30 / s31 (far and near) | 0.000 | 0.000 | 0.000 |
| s32 far | 0.176 | 0.001 | 0.000 |
| s32 near | 0.016 | 0.010 | 0.000 |
| s33 far | 0.001 | 0.004 | 0.000 |
| s33 near | 0.002 | 0.004 | 0.000 |
| TG s30 far | 0.996 | 0.307 | 0.306 |
| TG s30 near | 0.994 | 0.000 | 0.000 |
| TG s31 far / near | 0.988 / 0.990 | 0.000 / 0.002 | 0.000 / 0.002 |

**s32 far error destinations** (counts over the 6 permutations; chance base rate is a 0.5 share between the 2 wrong roles):

| Query | → H | → P1 | → P2 | Share to the letter-sharing role |
|---|---|---|---|---|
| H | — | 553 | 1,196 | to P2 (shares letter 2): 0.684 |
| P1 | 624 | — | 615 | to H (shares letter 1): 0.504 |
| P2 | 1,191 | 479 | — | to H (shares letter 2): 0.713 |

**On the H/P1 side:**
- H-query errors go to P1 less often than chance (0.316).
- P1-query errors are split at the chance rate between H (which shares letter 1) and P2 (which shares no letter).

The P1 shortfall (disc_H_P1 0.885) therefore does not follow the letter structure: P1-query errors are as likely to go to the unrelated P2 as to H. The H/P2 side does follow letter 2.

**Status:**
- The failure type of s32 remains **not established**: one side follows the letter structure, the other is unstructured.
- This is descriptive and changes no verdict.

## 5. Record sentence (owner, 2026-11-12; adopted)

PC-SHIFT1 は、新規4 seed中 s30・s31・s33 が事前登録した基準を満たし、「L1確認基準達成」と判定した。6 checkpoint を読み込み直した評価は保存値と完全に一致し、追記Aは最初の評価開封の前に凍結され、確認集合と開発評価集合・学習データとの重複はなかった。学習の再開は、正しく設計し直した試験で正確だった。最初から学習した run どうしの散発的な不一致（RL-030 と同じ種類）は未解決である。

探索的な観察として、TG の H/P2 = 0.500 は、H と P2 に対する予測がほぼ一致することで説明され、同点処理によるものではなかった（評価器の対の定義を確かめた上で確定する → §1–4 の前置きで確認済み、確定）。s32 の遠方では、並べ替えごとの集計値にはっきりした差はなかった。H と P2 の予測が完全に一致する文脈は 17.6%（合格 seed は 0.1% 以下）で、誤答の大半は第2文字を共有する役割に流れていた。これは第1文字への感度不足と整合するが、H/P1 も基準未達で、故障の型は確立していない。s30・s31 は seed を対応させた構造比較で、shiftqkv が 2/2、TG が 0/2 だった。対の数が少ないため、優越性の根拠にはしない。

seed をまたいだ成功率、片文字方策以外の近道の排除、近傍での2文字の利用、仕組み、shiftq に対する優越性、距離外挿は未確立である。E0 は新しいカードとして定義・凍結し、s32 の探索の完了を待たずに実施する。

**Note on 「近傍での2文字の利用」 being listed as not established.** The near disc LBs in §1 (shiftqkv 4 / 4 `NEAR_BOTH_LETTERS`) are descriptive and were seen before the table was fixed. The sentence stays as the owner wrote it.
