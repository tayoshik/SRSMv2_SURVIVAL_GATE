# SRSM コード修正依頼（2026-11-20）

この文書は、SRSM のコードを修正する担当者（AI）向けです。これまでの経緯を知らなくても作業できるように書いてあります。
- 修正するのは §2 のファイルだけです。
- §1 のファイルは、どんな理由があっても変更しないでください。
- 判断に迷ったら、作業を止めて報告してください。

## 0. 背景（必要な分だけ）

**LerayHopfProjector とは。** SRSM のアテンションでは、softmax の後に `LerayHopfProjector`（`leray_hopf.py`）を適用します。これは、各行の最大の重みを `1 − eta`（既定 0.95）以下に抑える処理です。

**v1 の不具合と v2。**
- v1 は、削った超過分を全位置に均等に戻していました。このとき、
  - (a) 削ったキー自身にも戻すので、上限を超えていました（キー 2 個のとき 0.975）。
  - (b) マスクを渡さないと、未来の位置にも戻していました。
- 2026-11-20 に v2（capped simplex へのユークリッド射影）に差し替えました。差し替えたのは次の 4 か所で、中身はまったく同じです。テストは各ディレクトリの `test_leray_hopf.py` です。
  - `C:\Project\SRSMv2\leray_hopf.py`
  - `C:\Project\physics\leray_hopf.py`
  - `C:\Project\drug\leray_hopf.py`
  - `C:\Project\SRSMv2_COBOL_JAVA_TRIAL\leray_hopf.py`
- v2 でも (b) は残ります。**呼び出し側がマスクを渡さない限り、超過分は未来の位置に戻ります。**

**実測で分かったこと。**
- SRSMv2、physics、drug の `attention.py` はマスクを渡していません。そのため、**アテンションが因果的ではありません**。
- 確認方法: 位置 10 以降の入力だけを変えると、位置 0〜9 の出力が最大 0.17 変わりました。v1 でも v2 でも同じです。
- projector を恒等写像に置き換えると、変化は 0 になります。漏れの原因は、projector にマスクを渡していないことだけです。
- TRIAL の `attention.py` はマスクを渡しているので、変化は 0 です。これを参考実装として使います。

## 1. 変更してはいけないもの

**凍結済みの研究記録とコードです。**
- `C:\Project\SRSMv2_COBOL_JAVA_DOE3R_FROZEN\` 配下のすべてのファイル。ただし、§4 で記録を追記する場合を除きます。
- 特に次のファイルです。
  - `leray_hopf.py`、`attention.py`
  - `SRSM_V3/SF2/*.py`
  - `SRSM_V3/context_controller.py`
  - `SRSM_V3/validation_scenarios.jsonl`
  - 研究台帳 `SRSM_V3/EVOLUTION/RESEARCH_LEDGER.md` の既存の行（新しい行の追加だけは可）

**古いスナップショットです。**
- `C:\Project\physics\old_20260304\` 配下

**今回の範囲外です。**
- 4 か所の `leray_hopf.py`（v2）。中身を変えないでください。もし変える必要があると判断したら、4 か所すべてを同じ内容にして、各 `test_leray_hopf.py` が通ることを確認してください。
- `SRSM_V3/x22_portfolio.py`（TRIAL 側も含む）。この扱いは研究オーナーが別途判断します。

**作業のやり方の禁止事項です。**
- 学習や再学習はしないでください。既存の `.pt` チェックポイントの変更、削除、コミットもしないでください。
- 既存のログファイル（`09_logs/` 配下など）を上書きしないでください。

## 2. 変更してほしいファイル

### 2.1 【優先度 高】アテンションの因果性の漏れを直す

**対象**（3 つは同一ファイルです。sha256 の先頭は `CC7545F6A17C`）:
- `C:\Project\SRSMv2\attention.py`
- `C:\Project\physics\attention.py`
- `C:\Project\drug\attention.py`

**現状:**
- `_apply_renewal`（159〜189 行）は renewal マスク `mask: [B, 1, T, T]`（bool、True = 許可）を作って scores に適用していますが、そのマスクを返していません。
- `_apply_leray_hopf`（191〜201 行）は `self.projector(attn_probs)` をマスクなしで呼んでいます。
- `forward` では、248 行で `_apply_renewal` を、254 行で `_apply_leray_hopf` を呼んでいます。

**望む修正:**
1. `_apply_renewal` がマスクも返すようにする。戻り値を `(masked, info, complexity, mask)` にするか、それに相当する形にする。
2. `_apply_leray_hopf(attn_probs, valid_mask)` に変え、`self.projector(attn_probs, valid_mask=valid_mask)` と呼ぶ。
3. `forward` で、そのマスクを受け渡す。
4. 参考実装は `C:\Project\SRSMv2_COBOL_JAVA_TRIAL\attention.py` の `_apply_leray_hopf`（300〜315 行付近）です。ただし、TRIAL にある `normalization` 引数（shifted_l1）などは持ち込まないでください。今回の修正はマスクの受け渡しだけです。
5. 3 ファイルは、修正後も同一の内容に保ってください。

**受け入れ条件（すべて満たすこと）:**
- 下の因果性テストで、3 プロジェクトとも `max |dOut| < 1e-6`（実測では 0.0 を期待）。修正前は約 0.17 です。
- 各ディレクトリで `python -m unittest test_leray_hopf` が通る（7 件）。
- 既存の `test_utils.py` が修正前に通っていたなら、修正後も通る。
- `block.py` と `model.py` からの呼び出しが壊れていない（`SRSMAttention` を含むモデルで、forward と backward が有限値で動く）。

**因果性テストの雛形**（各プロジェクトに `test_attention_causality.py` として追加してください）:

```python
import unittest
import torch
from attention import SRSMAttention
from k41_scaling import K41ScalingBias
from leray_hopf import LerayHopfProjector
from regularity_monitor import RegularityMonitor
from renewal_kernel import RenewalEventKernel


class AttentionCausality(unittest.TestCase):
    def test_future_does_not_change_past(self):
        torch.manual_seed(0)
        attn = SRSMAttention(d_model=64, n_heads=4,
                             regularity=RegularityMonitor(d_model=64, eps_star=0.05, sigma_q=0.01),
                             k41=K41ScalingBias(alpha=5.0 / 3.0), renewal=RenewalEventKernel(k=16),
                             projector=LerayHopfProjector(eta=0.05), dropout=0.0).eval()
        x = torch.randn(1, 40, 64)
        for i in (5, 10, 25):
            x2 = x.clone(); x2[:, i:] += 5.0
            with torch.no_grad():
                a, _ = attn(x); b, _ = attn(x2)
            self.assertLess(float((a[:, :i] - b[:, :i]).abs().max()), 1e-6, f"future leak at {i}")


if __name__ == "__main__":
    unittest.main()
```

**注意:** 修正すると、既存のチェックポイント（`SRSMv2\checkpoints\`、`physics\*.pt`、`drug\*.pt`）は、未来の情報が漏れる状態で学習されたものになります。チェックポイントには手を付けず、その旨を §3 の報告に書いてください。

### 2.2 【優先度 中】ログを上書きするスクリプトを安全にする

**対象:** `C:\Project\SRSMv2_COBOL_JAVA_TRIAL\experiments\cobol_java_vault_cbs\11_tools\test_softmax_free_normalization.py`

**現状:**
- 名前は test ですが、実際はスクリプトです。
- `main()` を実行すると、`09_logs/bootstrap_step_b_softmaxfree/normalization_invariant_test.json` を無条件に上書きします（末尾の `json.dump(... open(out_path, "w") ...)`）。
- 出力先は、絶対パス `SRSM_ROOT = /mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL` に固定されています。

**望む修正:**
1. `--out PATH` 引数を追加する。既定では、ファイルに書かずに標準出力にだけ出す。
2. 出力先にファイルがすでにあれば、上書きせずに止める（`STOP: exists` を出して、0 以外の終了コードで終わる）。
3. 検査の内容、乱数のシード、件数は変えない。既存の結果と比べられるようにするためです。

**受け入れ条件:**
- 引数なしで実行しても、`09_logs/` 配下の既存ファイルの更新時刻と sha256 が変わらない。
- 出力の `verdict` が、既存の JSON の `verdict` と一致する。

### 2.3 【優先度 低・任意】`leray_hopf.py` の 4 つのコピーが食い違わないようにする

**対象:** §0 の 4 ファイル（中身は変えません）

**望むこと:** 4 か所の `leray_hopf.py` が同じ sha256 であることを確かめる簡単なスクリプト、`C:\Project\check_leray_hopf_sync.py` を作る。

**ここで止める場合:** 実施しない場合も、その旨を報告するだけで構いません。

## 3. 報告してほしいこと（作業の後）

- 変更したファイルの一覧と、各ファイルの修正前と修正後の sha256。
- 受け入れ条件ごとの結果。テストの出力は末尾の数行で十分です。
- 修正前の因果性テストの値（約 0.17）と、修正後の値。
- 修正できなかったこと、判断に迷って止めたこと。
- git について:
  - SRSMv2、physics、drug は git で管理されていません。変更前のファイルを `attention.py.bak_<日付>` として残してください。
  - TRIAL は git で管理されています（ブランチ `experiment/cobol-java-78dag-autonomous`）。コミットはしてよいですが、push はしないでください。

## 4. 記録（研究オーナーの承認後に、こちらで行います）

§2.1 の結果を受けて、研究オーナーの承認を得たうえで、研究台帳に新しい行を追加します。内容は、「SRSMv2、physics、drug の既存の学習結果は、因果性の漏れがある状態で得られたもの」という追記です。この作業は担当者（AI）の範囲外です。
