# (a)・(b) の定義と、(a+b) が未実施であることの確認（2026-11-24）

**判定：定義は確認できた（`BLOCKED_DEFINITION_UNKNOWN` ではない）。(a+b) は未実施。**

## 1. 定義（原文）

出典は `GEN4/SF2_PORT_CARD.md` §1–2（凍結コミット `e4f3e8a`）と `SF2/srsm_sf2_port.py` の docstring。

**(a) `SF2QSel`：クエリ条件付きの far 選択 + 選んだ far キーの別正規化**
> far score s(t, j) = frozen salience term + ⟨U·[h_t; h_{t−1}], V·h_j⟩ / √16; U is zero-initialised and V ~ N(0, 0.02) … the selected keys get s(t, j) as their additive bias.
> Separate normalisation of the selected far keys: local and far keys are normalised separately (positive and signed channels) and mixed as (1 − ρ) local + ρ far, with ρ = sigmoid(far_gate) (the frozen parameter, init −4)

追加パラメータは +6,144。

**(b) `SF2Shift`：q/k/v への 1 トークン shift**
> SF2 with a zero-initialised one-token shift on q, k and v in both layers … Salience reads the **unshifted** h. Only q, k and v see h_t + W·h_{t−1}

追加パラメータは +8,192。L1 PC-SHIFT1 の shiftqkv と同じ形。

**C1（参考。(a+b) ではない）。** (b) の shift に加えて、選択集合の上で 1 つの softmax をとり、far gate を外したもの（`SF2_C1_CARD.md`）。選択は凍結 SF2 のままで、クエリに依存しない。つまり (a) は含まない。

## 2. 未実施であることの根拠

| 根拠 | 内容 |
|---|---|
| 凍結カード | `SF2_PORT_CARD.md` §1 決定 2：「(a+b) — **Not included.** The interaction of (a) and (b) is **untested**」（オーナー決定、2026-11-12） |
| 結果記録 | `SF2_PORT_DEV_RESULT.md` 86 行目で、未検証事項として (a+b) を列挙。RL-057 の解釈欄にも「(a+b) untested」 |
| コード | `srsm_sf2_port.install` は `cond in {'B', 'a', 'b'}` だけを受け付け、(a+b) の経路がない。`srsm_sf2_c1.py` は (b) を土台にしており、`SF2QSel` を使っていない |
| 名前の検索 | `EVOLUTION/` 以下の `.md` `.py` `.json` を `a+b`, `(a)+(b)`, `a_b`, `ab_s` で検索した。該当はすべて「含めない／未検証」と書いた記述で、run、結果、checkpoint はなかった |
| 結果フォルダ | `RESULTS_SF2P/` の run は B, a, b × seed 40/41 の 6 本だけ |

## 3. (a+b) の仮説と、既存の失敗機構との関係

### 単独の (a) や (b) より良くなりうる理由
- (a) の選択器は、クエリ側に [h_t; h_{t−1}] を使っている。つまりクエリ側にはすでに直前トークンが入っている。しかしキー側は V·h_j で、shift のない h を使う。
- (b) を足すと、層 0 の attention 出力を通じて、層 1 の h_j に目標 ID の 2 文字が入りうる。その結果、選択器がクエリ行を識別できるようになる可能性がある。
- (b) 単独では、選択がクエリに依存しないまま。(a) 単独では、キー側に 2 文字の結合がない。この 2 つを補い合う、というのが仮説になる。

### 既存の失敗機構に照らした予測
- **質量の上限。** RL-057 の全 6 run（(a) を含む）で、決定位置でクエリ行に乗る far の質量は 0.025 以下だった。gate σ は B と (b) で 0.01〜0.03、(a) で 0.07〜0.14。gate を外した C1 では 0.34〜0.39 に上がった（RL-060）。
- 構造監査（`SF2_STRUCT_AUDIT.md`）と C1 の結果は、どちらも「gate と shifted-L1 による質量の上限が効いている」という読み方と整合する。
- **(a+b) は定義上、(a) の別正規化と ρ = σ(far_gate) をそのまま持つ。** したがって、選択が改善しても質量の上限で止まる、という予測になる。
- **選択器。** (a) はクエリ行を選べていなかった（両方のトークンを選ぶ率は最大 0.019）。選択器の勾配は、hard top-k のため、すでに選ばれたキーへのバイアスを通じてしか流れない。U が 0 初期化なので、V の勾配は最初 0。(a) では、主損失と補助損失の勾配がほぼ直交するか逆向きだった（構造監査 §4）。(b) を足してもこの勾配経路は変わらない。

### 棄却できる観測
次の 2 つが観測されれば、「(a) と (b) が補い合う」という仮説は、少なくともこの定義・48k・開発 seed の範囲では棄却される。
- (a+b) の far min_q C_m が 0 付近で、決定位置でクエリ行に乗る far 質量が 0.025 以下のまま。
- 両トークン選択率が (a) と同程度（0.02 以下）。

逆に far 照合に届いた場合は、「質量の上限が効いている」という C1 の読み方と矛盾する。その場合は、その矛盾自体が新しい知見になる。

### PC-SHIFT1 との関係
(b) は PC-SHIFT1 の shiftqkv を SF2 に移したもの。(b) は near を改善したが（min_q 0.81）、far は偶然水準だった。PC-SHIFT1 が効くのは全結合の softmax（TG）の上で、SF2 の far 経路（hard top-k、gate、質量の上限）の上では効かなかった。

## 4. SF2 closure との関係

`SF2_D3_CLOSURE_RECORD.md` §9：「New runs, new seeds, mechanism readings of s40, and breakdowns of s51 do not reopen it. A successor series … would be a new line with its own stage 0.」

- (a+b) を D3 で実行しても、**SF2/D3 の closure、RL-062、RL-064 は変わらない**。結果がどちらに出てもそう。
- 実行するなら、**後継の別系列**として、それ自身の stage 0、カード、オーナー承認を経る必要がある。
- §11 により、FAR_PASS は今後の判定基準としては退役している。新しい系列では主要指標を別に登録する必要がある（`EXPERIMENT_B_PREREG_DRAFT.md`）。
- SF2 系列の再開はオーナー保留事項。今回の指示でも「引き続き保留」とされている。
