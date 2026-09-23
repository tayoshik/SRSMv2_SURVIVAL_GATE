"""
SRSM v2.0 vs GPT2 比較レポート生成

ChatGPTのGPT2ベンチマーク結果とSRSM v2.0の結果を比較

使用方法:
    python compare_srsm_vs_gpt2.py \\
        --gpt2_result logs/bench_greedy_decode_cpu.json \\
        --srsm_result logs/bench_srsm_v2_tiny_full.json
"""

import argparse
import json
from pathlib import Path
from typing import Dict, Any


class BenchmarkComparator:
    """ベンチマーク結果の比較分析"""
    
    def __init__(self, gpt2_result: Dict[str, Any], srsm_result: Dict[str, Any]):
        self.gpt2 = gpt2_result
        self.srsm = srsm_result
    
    def compare_speed(self) -> Dict[str, Any]:
        """生成速度の比較"""
        gpt2_tps = self.gpt2.get("perf", {}).get("tok_per_s", 0)
        srsm_tps = self.srsm.get("greedy_decode", {}).get("tok_per_s", 0)
        
        speedup = srsm_tps / max(gpt2_tps, 1e-9)
        
        return {
            "gpt2_tok_per_s": gpt2_tps,
            "srsm_tok_per_s": srsm_tps,
            "speedup": speedup,
            "improvement_pct": (speedup - 1.0) * 100,
        }
    
    def compare_memory(self) -> Dict[str, Any]:
        """メモリ使用量の比較"""
        gpt2_mem = self.gpt2.get("perf", {}).get("peak_cuda_mem_mb", 0)
        srsm_mem = self.srsm.get("greedy_decode", {}).get("peak_cuda_mem_mb", 0)
        
        if gpt2_mem > 0:
            reduction = 1.0 - (srsm_mem / gpt2_mem)
        else:
            reduction = 0.0
        
        return {
            "gpt2_peak_mem_mb": gpt2_mem,
            "srsm_peak_mem_mb": srsm_mem,
            "reduction_ratio": reduction,
            "reduction_pct": reduction * 100,
        }
    
    def get_srsm_features(self) -> Dict[str, Any]:
        """SRSM v2.0固有機能の評価"""
        regularity = self.srsm.get("regularity", {}).get("summary", {})
        contradiction = self.srsm.get("contradiction", {})
        
        # frac_laminarからfrac_turbulentを計算
        frac_laminar = regularity.get("avg_frac_laminar", 0)
        frac_turbulent = 1.0 - frac_laminar
        
        return {
            "avg_mean_q": regularity.get("avg_mean_q", 0),
            "avg_mean_tau": regularity.get("avg_mean_tau", 0),
            "avg_frac_laminar": frac_laminar,
            "avg_frac_turbulent": frac_turbulent,
            "auc_q_score": contradiction.get("auc_q_score", 0),
            "auc_tau_gate": contradiction.get("auc_tau_gate", 0),
        }
    
    def generate_markdown_report(self) -> str:
        """Markdownフォーマットの比較レポート生成"""
        speed = self.compare_speed()
        memory = self.compare_memory()
        features = self.get_srsm_features()
        
        params = self.srsm.get("parameters", {})
        
        report = f"""# SRSM v2.0 vs GPT2 性能比較レポート

## 📊 モデル仕様

### GPT2 (Baseline)
- Model: {self.gpt2.get('model_name', 'gpt2')}
- Device: {self.gpt2.get('perf', {}).get('device', 'unknown')}

### SRSM v2.0
- Model: {self.srsm.get('greedy_decode', {}).get('model', 'SRSM-v2')}
- Config: {params.get('config', {}).get('preset_name', 'custom')}
- Parameters: {params.get('total_parameters', 0):,}
- Model Size: {params.get('model_size_mb', 0):.2f} MB
- Device: {self.srsm.get('greedy_decode', {}).get('device', 'unknown')}

---

## ⚡ 生成速度の比較

| Metric | GPT2 | SRSM v2.0 | Improvement |
|--------|------|-----------|-------------|
| **Tokens/sec** | {speed['gpt2_tok_per_s']:.2f} | {speed['srsm_tok_per_s']:.2f} | **{speed['speedup']:.2f}x** |
| **Speedup** | 1.00x | {speed['speedup']:.2f}x | +{speed['improvement_pct']:.1f}% |

"""
        
        if speed['speedup'] > 1.0:
            report += f"✅ **SRSM v2.0は {speed['speedup']:.2f}倍高速です！**\n\n"
        elif speed['speedup'] < 1.0:
            report += f"⚠️ SRSM v2.0はGPT2より {1.0/speed['speedup']:.2f}倍遅いです\n\n"
        else:
            report += "📊 両モデルの速度は同等です\n\n"
        
        report += f"""---

## 💾 メモリ使用量の比較

| Metric | GPT2 | SRSM v2.0 | Improvement |
|--------|------|-----------|-------------|
| **Peak Memory (MB)** | {memory['gpt2_peak_mem_mb']:.2f} | {memory['srsm_peak_mem_mb']:.2f} | {memory['reduction_pct']:.1f}% reduction |
| **Memory Ratio** | 1.00x | {1.0 - memory['reduction_ratio']:.2f}x | - |

"""
        
        if memory['reduction_ratio'] > 0:
            report += f"✅ **SRSM v2.0は {memory['reduction_pct']:.1f}% メモリを削減！**\n\n"
        elif memory['reduction_ratio'] < 0:
            report += f"⚠️ SRSM v2.0は {-memory['reduction_pct']:.1f}% 多くメモリを使用\n\n"
        
        report += f"""---

## 🎯 SRSM v2.0固有機能の評価

### Regularity Monitoring
- **平均mean_q (規則性スコア)**: {features['avg_mean_q']:.6f}
  - 小さいほど規則的（laminar）、大きいほど不規則（turbulent）
  - 閾値ε*との比較で判定

- **平均Laminar比率**: {features['avg_frac_laminar']:.3f} ({features['avg_frac_laminar']*100:.1f}%)
  - Laminar状態（規則的）のトークンの割合
  - Turbulent比率: {features['avg_frac_turbulent']:.3f} ({features['avg_frac_turbulent']*100:.1f}%)

- **平均mean_tau (乱流ゲート)**: {features['avg_mean_tau']:.6f}
  - τ(i)の平均値、0に近いほどlaminar、1に近いほどturbulent

### 論理矛盾検出（Pre-fail Proxy）
- **AUC (Q-score)**: {features['auc_q_score']:.4f}
  - Regularity MonitorのQ値を使った矛盾検出性能
  - 0.5 = ランダム推測、1.0 = 完璧な検出

- **AUC (τ-gate)**: {features['auc_tau_gate']:.4f}
  - Turbulent/Laminar比率を使った矛盾検出性能

"""
        
        if features['auc_q_score'] > 0.7:
            report += "✅ **高い矛盾検出能力！** (AUC > 0.7)\n\n"
        elif features['auc_q_score'] > 0.5:
            report += "📊 中程度の矛盾検出能力 (0.5 < AUC < 0.7)\n\n"
        else:
            report += "⚠️ 矛盾検出能力が低い (AUC ≤ 0.5)\n\n"
        
        report += f"""---

## 📈 総合評価

### 強み
"""
        
        strengths = []
        if speed['speedup'] > 1.0:
            strengths.append(f"- ⚡ **生成速度**: GPT2の {speed['speedup']:.2f}倍")
        if memory['reduction_ratio'] > 0:
            strengths.append(f"- 💾 **メモリ効率**: {memory['reduction_pct']:.1f}% 削減")
        if features['avg_frac_turbulent'] < 0.5:
            strengths.append(f"- 🔧 **効率的な処理**: Turbulent比率 = {features['avg_frac_turbulent']:.3f} (多くのトークンが効率的に処理)")
        if features['auc_q_score'] > 0.6:
            strengths.append(f"- 🎯 **矛盾検出**: AUC = {features['auc_q_score']:.3f}")
        
        if strengths:
            report += "\n".join(strengths) + "\n\n"
        else:
            report += "- （改善の余地あり）\n\n"
        
        report += f"""### 課題
"""
        
        weaknesses = []
        if speed['speedup'] < 1.0:
            weaknesses.append(f"- ⚠️ **生成速度**: GPT2より {1.0/speed['speedup']:.2f}倍遅い")
        if memory['reduction_ratio'] < 0:
            weaknesses.append(f"- ⚠️ **メモリ使用量**: {-memory['reduction_pct']:.1f}% 増加")
        if features['avg_frac_turbulent'] > 0.7:
            weaknesses.append(f"- ⚠️ **処理効率**: Turbulent比率 = {features['avg_frac_turbulent']:.3f} (多くのトークンで複雑な処理)")
        if features['auc_q_score'] < 0.6:
            weaknesses.append(f"- ⚠️ **矛盾検出精度**: AUC = {features['auc_q_score']:.3f} (改善余地)")
        
        if weaknesses:
            report += "\n".join(weaknesses) + "\n\n"
        else:
            report += "- （特になし）\n\n"
        
        report += f"""---

## 🎓 技術的考察

### Regularity Monitorの動作
平均mean_q = {features['avg_mean_q']:.6f}は、規則性スコアの平均値です。
Laminar比率 = {features['avg_frac_laminar']:.3f}は、入力の約{features['avg_frac_laminar']*100:.1f}%が
「規則的」と判定されていることを示します。

### 乱流ゲート（τ）の効果
平均mean_tau = {features['avg_mean_tau']:.6f}は、乱流ゲートの平均値です。
これにより、Renewal Kernelが適切にコンテキストを制御できます。

### 論理矛盾検出の可能性
AUC = {features['auc_q_score']:.3f}は、Regularity MonitorのQ値が論理的不整合を{'検出できる' if features['auc_q_score'] > 0.6 else '十分に検出できない'}
ことを示唆します。

---

## 📝 結論

"""
        
        # 総合評価
        if speed['speedup'] > 1.2 and memory['reduction_ratio'] > 0.1:
            conclusion = "SRSM v2.0は速度とメモリ効率の両面でGPT2を上回る優れたモデルです。"
        elif speed['speedup'] > 1.0:
            conclusion = "SRSM v2.0は生成速度でGPT2を上回っており、有望な代替モデルです。"
        else:
            conclusion = "SRSM v2.0は理論的に興味深いアプローチですが、実装の最適化が必要です。"
        
        report += conclusion + "\n\n"
        
        report += f"""---

*Report generated by bench_compare_srsm_vs_gpt2.py*  
*Date: {self._get_timestamp()}*
"""
        
        return report
    
    @staticmethod
    def _get_timestamp() -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def main():
    parser = argparse.ArgumentParser(description="Compare SRSM v2.0 with GPT2 benchmark results")
    parser.add_argument(
        "--gpt2_result",
        type=str,
        required=True,
        help="Path to GPT2 benchmark result JSON"
    )
    parser.add_argument(
        "--srsm_result",
        type=str,
        required=True,
        help="Path to SRSM v2.0 benchmark result JSON"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="COMPARISON_REPORT.md",
        help="Output markdown file path"
    )
    
    args = parser.parse_args()
    
    # ベンチマーク結果を読み込み
    with open(args.gpt2_result, "r", encoding="utf-8") as f:
        gpt2_result = json.load(f)
    
    with open(args.srsm_result, "r", encoding="utf-8") as f:
        srsm_result = json.load(f)
    
    # 比較分析
    comparator = BenchmarkComparator(gpt2_result, srsm_result)
    
    # レポート生成
    report = comparator.generate_markdown_report()
    
    # ファイル保存
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)
    
    print(f"{'='*60}")
    print(f"Comparison report generated!")
    print(f"Output: {args.output}")
    print(f"{'='*60}\n")
    
    # 概要を表示
    print(report)


if __name__ == "__main__":
    main()
