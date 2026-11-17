# SF2 C1 confirmation result

**Card:** `GEN4/SF2_C1_CONFIRM_CARD.md` (frozen `b430e9c`, RL-061).
**Output:** `RESULTS_SF2C1_CONF/SF2C1_CONFIRM_EVAL.json` and `eval.log`.
**Chain:** `chain.log`, CHAIN_START 2026-11-17 22:37:41, EVAL rc = 0 2026-11-18 06:39:22.

## Label

**`NOT_CONFIRMED`, k = 0 / 4.**

## Gate

All gates passed before anything was computed:
- marker `CONF_FROZEN`;
- 4 final files (cond `c1`, seed, 48,000) with `done` lines; sha256 manifest in the JSON;
- no case-insensitive collision;
- confirmation items match the sha256 recorded at the C1 freeze (`items_sha256_verified: true`).

Training: all 4 runs finite; max RSS 913 MB; per run 1.6–2.0 h.

## Primary (confirmation set: 1,000 far, 500 near; point [95 % LB])

| Seed | Far min_q C_m | Triple | disc H/P1 | disc H/P2 | Near min_q | FAR_PASS |
|---|---|---|---|---|---|---|
| s50 | 0.378 [0.335] | 0.192 [0.167] | 0.877 [0.865] | 0.733 [0.718] | 0.865 [0.828] | no |
| s51 | 0.833 [0.807] | 0.565 [0.535] | 0.942 [0.935] | 0.949 [0.942] | 0.984 [0.971] | no (triple only) |
| s52 | −0.016 [−0.064] | 0.000 | 0.499 [0.495] | 0.863 [0.851] | 0.875 [0.840] | no |
| s53 | −0.036 [−0.046] | 0.000 | 0.498 [0.494] | 0.498 [0.494] | 0.418 [0.363] | no; **`NEAR_COLLAPSE`** |

**Reading** (descriptive, does not change the label):
- s51 meets min_q and both disc criteria but fails on triple. This resembles development s41.
- s52 and s53 sit at the permutation-invariant point: C_m ≈ 0 and disc ≈ 0.50.
- In s53 near matching also collapsed.
- s50 is intermediate.

## Secondary: E0 (frozen thresholds; cannot change the label)

| Seed | T1 | T2 | T3 | T4a | T4b | T5 | E0_PASS |
|---|---|---|---|---|---|---|---|
| s50 | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | no |
| s51 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | yes |
| s52 | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | no |
| s53 | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | no |

`E0_ALL_PASSING = false`: there is no FAR_PASS model, so the condition is not met. s51 passes E0, but it is not a FAR_PASS model, so this allows no wording.

## Closing (card §4)

C1 card closing sentence, verbatim:

> 現行 SF2、問い依存 selector を加えた (a)、L1 型 shift を加えた (b)、および (b) に選択集合の上での統合 softmax を加えた C1 は、48k・開発用 seed で遠方の登録基準に届かなかった。shift は近傍の照合を改善したため、失敗は shift の全面的な無効ではなく、現行 SF2 の遠方経路に固有の制約と整合する。測定した段（候補選択と注意の質量）の診断値を併記する。この結果は、現行設計への自然な移植が成立しなかったことを示す。異なる k、問いに依存する選択、soft routing、より長い学習を含む SF2 系一般の不可能性は示さない。

Addition required by card §4:

> ただし C1 については、開発用 seed 40 のみが遠方の登録基準を満たし（RL-060）、新規 seed 50–53 の確認では 0 / 4 だった。したがって C1 は「自然学習で遠方照合に到達しうるが、再現的には到達しない」ことまでを示す。

**Note.** The verbatim sentence was written for the development `NONE_CLOSE` case. For C1 it is read together with the addition: C1 did reach the criteria on one development seed. The development results are not edited.

**Line status.** The natural-training SF2 port line is **closed**. By card §4, there is no automatic extension: no more seeds, no longer training, no variants.

## Determinism (card §7)

- At 2 threads the non-determinism is intermittent and rare; its cause is unidentified.
- Retrained runs are not guaranteed bit-identical. Each run's state hash is in `run.log`.
- Evaluation was forward-only.

## Budget

| | Time |
|---|---|
| Chain start to evaluation end | **8.0 h** (expected 9.3 h, cap 16 h) |
| Evaluation | 1,399 s |

## Not claimed

- any mechanism, or why seeds differ;
- that SF2 or C1 cannot learn far matching in general (the closing sentence's scope applies);
- any public SF2 claim.
