#!/usr/bin/env python3
"""
SRSM vs Transformer 連続実験スクリプト（Python版）
推定所要時間: ~56時間（2.3日）
"""

import subprocess
import datetime
import os
from pathlib import Path

# 実験設定
EXPERIMENTS = [
    {"seq_length": 32, "steps": 3000},
    {"seq_length": 40, "steps": 3000},
    {"seq_length": 48, "steps": 4000},
    {"seq_length": 64, "steps": 10000},
    {"seq_length": 128, "steps": 20000},
]

COMMON_PARAMS = {
    "data_seed": 42,
    "eval_seed": 12345,
    "eval_batches": 64,
    "batch_size": 16,
    "learning_rate": "1e-3",
    "seed_from": 0,
    "seed_to": 9,
    "data_type": "needle",
}

# ログディレクトリ作成
timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
log_dir = Path(f"experiment_logs_{timestamp}")
log_dir.mkdir(exist_ok=True)

start_time = datetime.datetime.now()
print("=" * 80)
print(f"実験開始: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

# 実験を順次実行
for i, exp in enumerate(EXPERIMENTS, 1):
    seq_length = exp["seq_length"]
    steps = exp["steps"]
    
    print(f"\n{'='*80}")
    print(f"実験 {i}/{len(EXPERIMENTS)}: seq_length={seq_length}, steps={steps}")
    print(f"時刻: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    for model_type in ["srsm", "transformer"]:
        print(f"\n[{model_type.upper()}] 実験開始...")
        print("-" * 80)
        
        # コマンド構築
        cmd = [
            "python", "quick_train.py",
            "--seed_sweep",
            "--seed_from", str(COMMON_PARAMS["seed_from"]),
            "--seed_to", str(COMMON_PARAMS["seed_to"]),
            "--data_seed", str(COMMON_PARAMS["data_seed"]),
            "--model_type", model_type,
            "--seq_length", str(seq_length),
            "--steps", str(steps),
            "--batch_size", str(COMMON_PARAMS["batch_size"]),
            "--learning_rate", COMMON_PARAMS["learning_rate"],
            "--data_type", COMMON_PARAMS["data_type"],
            "--eval_seed", str(COMMON_PARAMS["eval_seed"]),
            "--eval_batches", str(COMMON_PARAMS["eval_batches"]),
        ]
        
        # ログファイル
        log_file = log_dir / f"{model_type}_L{seq_length}_steps{steps}.log"
        
        # 実行
        with open(log_file, "w") as f:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True
            )
            
            # リアルタイムでログ表示＆保存
            for line in process.stdout:
                print(line, end="")
                f.write(line)
            
            process.wait()
        
        print(f"✅ {model_type.upper()}実験完了")
        print(f"   ログ: {log_file}")

end_time = datetime.datetime.now()
duration = end_time - start_time

print(f"\n{'='*80}")
print("全実験完了！")
print("=" * 80)
print(f"開始: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"終了: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"所要時間: {duration}")
print(f"ログディレクトリ: {log_dir}")
print("=" * 80)

# サマリーファイル作成
summary_file = log_dir / "SUMMARY.txt"
with open(summary_file, "w") as f:
    f.write("=" * 80 + "\n")
    f.write("実験サマリー\n")
    f.write("=" * 80 + "\n")
    f.write(f"開始時刻: {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"終了時刻: {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"所要時間: {duration}\n\n")
    
    f.write("実験設定:\n")
    f.write(f"  - Seeds: {COMMON_PARAMS['seed_from']}-{COMMON_PARAMS['seed_to']} (n=10)\n")
    f.write(f"  - Data seed: {COMMON_PARAMS['data_seed']}\n")
    f.write(f"  - Eval seed: {COMMON_PARAMS['eval_seed']}\n")
    f.write(f"  - Batch size: {COMMON_PARAMS['batch_size']}\n")
    f.write(f"  - Learning rate: {COMMON_PARAMS['learning_rate']}\n\n")
    
    f.write("実験リスト:\n")
    for i, exp in enumerate(EXPERIMENTS, 1):
        f.write(f"  {i}. seq_length={exp['seq_length']}, steps={exp['steps']} (SRSM + Transformer)\n")
    
    f.write("\nJSONファイル:\n")
    for exp in EXPERIMENTS:
        seq_length = exp['seq_length']
        steps = exp['steps']
        f.write(f"  - seed_sweep_srsm_needle_L{seq_length}_steps{steps}.json\n")
        f.write(f"  - seed_sweep_transformer_needle_L{seq_length}_steps{steps}.json\n")

print(f"\n✅ サマリーレポート作成: {summary_file}")
