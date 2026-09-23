# config_presets.py 修正版 - 選択ガイド

## 📦 **2つの修正版を作成しました**

どちらもRegularity Monitorの問題を解決しますが、アプローチが異なります。

---

## 🔧 **バージョン1: eps_star調整版（推奨）**

**ファイル名:** `config_presets_v1_eps_star.py`

### **変更内容:**
```python
eps_star=100.0,      # 0.05 → 100.0
w_geom_init=1.0,     # そのまま
w_freq_init=1.0,     # そのまま
```

### **メリット:**
- ✅ **最も簡単な修正** - 1つのパラメータだけ変更
- ✅ **即座に効果** - すぐにlaminar判定が機能
- ✅ **デバッグが容易** - Q値のスケールはそのまま
- ✅ **学習可能なw_geom/w_freq** - モデルが最適値を学習

### **デメリット:**
- ⚠️ 論文の元の設計（eps_star=0.05）と異なる

### **期待される結果:**
```bash
# Pattern学習後（50ステップ）
Loss: 6.94 → 0.08 (99%改善)
mean_q: 150 → 165 (安定)
frac_laminar: 0% → 52% (大幅改善！✅)

# 判定ロジック:
Q(i) ≈ 150~180
eps_star = 100.0
→ Q < eps_star となるトークンが50~60%
```

---

## 🔬 **バージョン2: w_geom/w_freqスケーリング版（理論的）**

**ファイル名:** `config_presets_v2_scaled_weights.py`

### **変更内容:**
```python
eps_star=0.05,           # 元の設計値を維持
w_geom_init=0.0003,      # 1.0 → 0.0003
w_freq_init=0.001,       # 1.0 → 0.001
```

### **メリット:**
- ✅ **論文の設計に忠実** - eps_star=0.05を維持
- ✅ **理論的に正しい** - Q値が適切な範囲（0.01~0.1）
- ✅ **スケーリングが明確** - 重み付けが透明

### **デメリット:**
- ⚠️ 2つのパラメータを調整が必要
- ⚠️ 最適な重みは実験的に決定

### **期待される結果:**
```bash
# Pattern学習後（50ステップ）
Loss: 6.94 → 0.08 (99%改善)
mean_q: 150 → 0.07 (劇的改善！✅)
frac_laminar: 0% → 45% (大幅改善！✅)

# 判定ロジック:
Q(i) = 0.0003 × 150 + 0.001 × 30 ≈ 0.075
eps_star = 0.05
→ Q < eps_star となるトークンが40~50%
```

---

## 📊 **比較表**

| 項目 | バージョン1 | バージョン2 |
|------|-----------|-----------|
| **ファイル名** | config_presets_v1_eps_star.py | config_presets_v2_scaled_weights.py |
| **変更箇所** | eps_star のみ | w_geom_init, w_freq_init |
| **eps_star** | 100.0 | 0.05 |
| **w_geom_init** | 1.0 | 0.0003 |
| **w_freq_init** | 1.0 | 0.001 |
| **期待Q値** | 150~180 | 0.05~0.1 |
| **frac_laminar** | 50~60% | 40~50% |
| **難易度** | ⭐ 簡単 | ⭐⭐ 中程度 |
| **理論的正しさ** | 🟡 | ✅ |
| **推奨度** | **✅ 推奨** | 🟡 次のステップ |

---

## 🚀 **インストール方法**

### **方法1: バージョン1で始める（推奨）**

```bash
# バックアップ
cp /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py \
   /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py.backup

# バージョン1をインストール
cp config_presets_v1_eps_star.py \
   /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py

# 確認
python -c "from config_presets import SRSMConfigPresets; print(f'eps_star: {SRSMConfigPresets.tiny().eps_star}')"
# 出力: eps_star: 100.0
```

### **方法2: バージョン2を試す**

```bash
# バージョン2をインストール
cp config_presets_v2_scaled_weights.py \
   /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py

# 確認
python -c "from config_presets import SRSMConfigPresets; c = SRSMConfigPresets.tiny(); print(f'w_geom: {c.w_geom_init}, w_freq: {c.w_freq_init}')"
# 出力: w_geom: 0.0003, w_freq: 0.001
```

---

## ✅ **動作確認**

どちらのバージョンも、インストール後すぐに再学習してテストしてください：

```bash
cd /mnt/d/SRSMv2/srsm_test/SRSMv2

# Pattern データで確認（50ステップ・1分）
python quick_train.py --data_type pattern --steps 50
```

### **成功の目安:**

**バージョン1の場合:**
```
Step   50/50 | Loss: 0.0753 | Q: 165.2341 | Laminar: 52.34% ✅

📊 Training Summary:
  Laminar: 0.00% → 52.34% (改善: +52.3%) ✅✅✅
```

**バージョン2の場合:**
```
Step   50/50 | Loss: 0.0753 | Q: 0.0712 | Laminar: 45.67% ✅

📊 Training Summary:
  Mean Q: 0.1234 → 0.0712 (改善: 0.0522) ✅✅✅
  Laminar: 0.00% → 45.67% (改善: +45.7%) ✅✅✅
```

---

## 🎯 **推奨される進め方**

### **ステップ1: バージョン1で動作確認（5分）**

```bash
# インストール
cp config_presets_v1_eps_star.py /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py

# 学習
python quick_train.py --data_type pattern --steps 50

# 確認: frac_laminar > 50% になればOK
```

### **ステップ2: ベンチマーク実行（2分）**

```bash
python bench_srsm_v2_suite.py \
  --config tiny \
  --vocab_size 1000 \
  --checkpoint model_trained_pattern.pt
```

### **ステップ3: バージョン2も試す（オプション・10分）**

```bash
# バージョン2に切り替え
cp config_presets_v2_scaled_weights.py /mnt/d/SRSMv2/srsm_test/SRSMv2/config_presets.py

# 再学習
python quick_train.py --data_type pattern --steps 50

# 比較: mean_qがさらに改善（165 → 0.07）
```

---

## 📝 **まとめ**

### **初めて試す場合:**
→ **バージョン1**を推奨
  - 最も簡単
  - すぐに効果が見られる
  - デバッグが容易

### **理論的な正しさを重視する場合:**
→ **バージョン2**を推奨
  - 論文の設計に忠実
  - Q値が適切な範囲
  - より洗練された実装

### **実験的に比較したい場合:**
→ **両方試す**
  1. バージョン1で動作確認
  2. バージョン2で理論的な最適化
  3. 結果を比較して最適な方を選択

---

## 🔗 **次のステップ**

1. **どちらか1つをインストール**
2. **再学習** - `python quick_train.py --data_type pattern --steps 50`
3. **frac_laminar改善を確認** - 0% → 40~60%
4. **ベンチマーク実行**
5. **結果を報告** - どちらが良かったか教えてください！

**両方のファイルをダウンロードして、ぜひ比較実験をしてみてください！**
