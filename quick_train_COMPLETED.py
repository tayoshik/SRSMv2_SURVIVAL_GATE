"""
SRSM v2.0 Quick Training Script (Enhanced Version)

主な改善点:
- より長時間の学習をサポート（1000-5000ステップ）
- 学習率スケジューリング（cosine annealing）
- より詳細なログとメトリクス
- 正則化オプション（weight decay）
- より良いチェックポイント管理

使用方法:
    # 短時間テスト（50ステップ・1分）
    python quick_train_enhanced.py --steps 50 --data_type pattern
    
    # 中期学習（1000ステップ・20分）
    python quick_train_enhanced.py --steps 1000 --data_type pattern
    
    # 長期学習（5000ステップ・2時間）
    python quick_train_enhanced.py --steps 5000 --data_type textlike --config small
"""

import argparse
import json
import time
import secrets
from pathlib import Path
from typing import Dict, List, Tuple

import torch
import torch.nn.functional as F
import numpy as np

from config_presets import SRSMConfigPresets
from model import SRSMForLM


class EnhancedQuickTrainer:
    """SRSM v2.0の強化版トレーナー"""
    
    def __init__(
        self,
        config_name: str,
        vocab_size: int,
        batch_size: int = 4,
        seq_length: int = 128,
        learning_rate: float = 3e-4,
        weight_decay: float = 0.01,
        device: str = "cpu",
        data_type: str = "pattern",
        use_lr_schedule: bool = True,
    model_type: str = "srsm",
    run_id: str = None,
    ):
        self.config_name = config_name
        self.vocab_size = vocab_size
        self.batch_size = batch_size
        self.seq_length = seq_length
        self.data_type = data_type
        self.device = torch.device(device if device == "cpu" else "cuda" if torch.cuda.is_available() else "cpu")
        self.use_lr_schedule = use_lr_schedule
        self.model_type = model_type
        self.run_id = run_id or secrets.token_hex(8)
        
        # ✅ Pattern データ用のパターンを一度だけ作成して保持
        self.pattern_length = 10
        if self.data_type == "pattern":
            # ✅ 最初に一度だけパターンを作成
            self.current_pattern = torch.randint(0, self.vocab_size, (self.pattern_length,))
            print(f"✓ Pattern created: {self.current_pattern.tolist()[:10]}")
        else:
            self.current_pattern = None
        
        # モデル作成
        config = SRSMConfigPresets.from_name(config_name)
        if self.model_type == "srsm":
            self.model = SRSMForLM(config, vocab_size)
        else:
            self.model = VanillaTransformerLM(
                vocab_size=vocab_size,
                d_model=config.d_model,
                n_layers=config.n_layers,
                n_heads=config.n_heads,
                max_seq_len=seq_length,
            )
        self.model.to(self.device)
        
        # オプティマイザ（weight decay追加）
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=learning_rate,
            weight_decay=weight_decay,
            betas=(0.9, 0.999),
            eps=1e-8
        )
        
        # 学習率スケジューラ（後で初期化）
        self.scheduler = None
        
        # メトリクス追跡
        self.history = {
            "loss": [],
            "mean_q": [],
            "frac_laminar": [],
            "lr": [],
        }
        
        print(f"✓ Model initialized: {config_name}")
        print(f"  Parameters: {sum(p.numel() for p in self.model.parameters()):,}")
        print(f"  Device: {self.device}")
        print(f"  Learning rate: {learning_rate}")
        print(f"  Weight decay: {weight_decay}")
        print(f"  LR schedule: {use_lr_schedule}")
    
    def create_lr_scheduler(self, total_steps: int):
        """学習率スケジューラを作成"""
        if not self.use_lr_schedule:
            return None
        
        # Cosine Annealing with Warmup
        warmup_steps = min(100, total_steps // 10)
        
        def lr_lambda(current_step: int) -> float:
            if current_step < warmup_steps:
                # Warmup phase
                return float(current_step) / float(max(1, warmup_steps))
            else:
                # Cosine decay phase
                progress = float(current_step - warmup_steps) / float(max(1, total_steps - warmup_steps))
                return 0.5 * (1.0 + np.cos(np.pi * progress))
        
        self.scheduler = torch.optim.lr_scheduler.LambdaLR(
            self.optimizer,
            lr_lambda=lr_lambda
        )
        print(f"✓ LR Scheduler created: warmup={warmup_steps}, total={total_steps}")
    
    def generate_pattern_data(self, pattern_length: int = 10) -> torch.Tensor:
        """繰り返しパターンデータを生成"""
        # ✅ 既存のパターンを再利用（毎回新しいパターンを作らない）
        if self.current_pattern is None:
            # 初回のみパターンを作成
            self.current_pattern = torch.randint(0, self.vocab_size, (pattern_length,))
        
        # 既存のパターンを繰り返して使用
        data = self.current_pattern.repeat(self.batch_size * self.seq_length // pattern_length + 1)
        return data[:self.batch_size * self.seq_length].reshape(self.batch_size, self.seq_length)
    
    def generate_textlike_data(self) -> torch.Tensor:
        """テキスト風データを生成（Zipf分布）"""
        high_freq_vocab = 150
        low_freq_vocab = self.vocab_size - high_freq_vocab
        
        high_freq_prob = 0.7
        data = []
        
        for _ in range(self.batch_size * self.seq_length):
            if torch.rand(1).item() < high_freq_prob:
                token = torch.randint(0, high_freq_vocab, (1,))
            else:
                token = torch.randint(high_freq_vocab, self.vocab_size, (1,))
            data.append(token)
        
        return torch.cat(data).reshape(self.batch_size, self.seq_length)
    
    def generate_random_data(self) -> torch.Tensor:
        """完全ランダムデータを生成"""
        return torch.randint(
            0, self.vocab_size,
            (self.batch_size, self.seq_length)
        )
    
    def generate_batch(self) -> torch.Tensor:
        """データタイプに応じてバッチを生成"""
        if self.data_type == "pattern":
            return self.generate_pattern_data()
        elif self.data_type == "textlike":
            return self.generate_textlike_data()
        elif self.data_type == "needle":
            return self.generate_needle_data(batch_size, seq_length, device)
        elif self.data_type == "random":
            return self.generate_random_data()
        else:
            raise ValueError(f"Unknown data type: {self.data_type}")
    
    def train_step(self) -> Dict[str, float]:
        """1ステップの学習"""
        self.model.train()
        
        # データ生成
        input_ids = self.generate_batch().to(self.device)
        
        # ✅ labels作成（元の成功版と同じ方法）
        # Pattern: input_ids自体がpatternの繰り返しなので、input_ids[:, :1]で最後を埋める
        # Textlike/Random: ランダムなトークンで埋める
        if self.data_type == "pattern":
            # ✅ 元の成功版と同じ方法（シンプルで確実）
            labels = torch.cat([
                input_ids[:, 1:],
                input_ids[:, :1]  # input_idsの最初のトークン（= pattern[0]）
            ], dim=1)
        else:
            # Textlike/Randomデータ: ランダムなトークンで埋める
            labels = torch.cat([
                input_ids[:, 1:],
                torch.randint(0, self.vocab_size, (self.batch_size, 1), device=self.device)
            ], dim=1)
        
        # ✅ Forward pass with labels and return_stats=True
        output = self.model(input_ids, labels=labels, return_stats=True)
        loss = output["loss"]
        stats = output.get("stats", [])  # ✅ 正しいキー
        
        # Backward pass
        self.optimizer.zero_grad()
        loss.backward()
        
        # Gradient clipping
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
        
        self.optimizer.step()
        
        # LR schedule step
        if self.scheduler is not None:
            self.scheduler.step()
        
        # ✅ Regularity stats（全レイヤーの平均）
        if stats and len(stats) > 0:
            all_mean_q = [float(getattr(s, "mean_q", 0.0)) for s in stats]
            all_frac_laminar = [float(getattr(s, "frac_laminar", 0.0)) for s in stats]
            mean_q = sum(all_mean_q) / len(all_mean_q)
            frac_laminar = sum(all_frac_laminar) / len(all_frac_laminar)
        else:
            mean_q = 0.0
            frac_laminar = 0.0
        
        # 現在の学習率
        current_lr = self.optimizer.param_groups[0]['lr']
        
        return {
            "loss": loss.item(),
            "mean_q": mean_q,
            "frac_laminar": frac_laminar,
            "lr": current_lr,
        }
    
    def train(
        self,
        steps: int,
        log_interval: int = None,
        checkpoint_interval: int = None,
    ):
        """学習ループ"""
        if log_interval is None:
            log_interval = max(1, steps // 20)  # 20回ログ
        
        if checkpoint_interval is None:
            checkpoint_interval = max(25, steps // 4)  # 4回チェックポイント
        
        # LR Scheduler作成
        self.create_lr_scheduler(steps)
        
        # チェックポイントディレクトリ
        ckpt_dir = Path("checkpoints")
        ckpt_dir.mkdir(exist_ok=True)
        
        print(f"\n{'='*60}")
        print("Starting Enhanced Training")
        print(f"{'='*60}")
        
        start_time = time.time()
        step_times = []
        
        # 初期値を記録
        initial_metrics = self.train_step()
        self.history["loss"].append(initial_metrics["loss"])
        self.history["mean_q"].append(initial_metrics["mean_q"])
        self.history["frac_laminar"].append(initial_metrics["frac_laminar"])
        self.history["lr"].append(initial_metrics["lr"])
        
        for step in range(1, steps + 1):
            step_start = time.time()
            
            # 学習ステップ
            metrics = self.train_step()
            
            # メトリクス記録
            self.history["loss"].append(metrics["loss"])
            self.history["mean_q"].append(metrics["mean_q"])
            self.history["frac_laminar"].append(metrics["frac_laminar"])
            self.history["lr"].append(metrics["lr"])
            
            # ステップ時間記録
            step_time = time.time() - step_start
            step_times.append(step_time)
            
            # ログ出力
            if step == 1 or step % log_interval == 0 or step == steps:
                avg_speed = len(step_times) / sum(step_times)
                print(
                    f"Step {step:>4}/{steps} | "
                    f"Loss: {metrics['loss']:.4f} | "
                    f"Q: {metrics['mean_q']:.4f} | "
                    f"Laminar: {metrics['frac_laminar']:.2%} | "
                    f"LR: {metrics['lr']:.2e} | "
                    f"Speed: {avg_speed:.2f} steps/s"
                )
            
            # チェックポイント保存
            if step % checkpoint_interval == 0 or step == steps:
                ckpt_path = ckpt_dir / f"srsm_v2_{self.config_name}_{self.data_type}_step{step}.pt"
                torch.save({
                    'step': step,
                    'model_state_dict': self.model.state_dict(),
                    'optimizer_state_dict': self.optimizer.state_dict(),
                    'history': self.history,
                }, ckpt_path)
                print(f"  → Checkpoint saved: {ckpt_path}")
        
        total_time = time.time() - start_time
        
        print(f"\n{'='*60}")
        print(f"Training completed in {total_time:.2f}s")
        print(f"{'='*60}")
        
        return self.get_summary()
    
    def get_summary(self) -> Dict:
        """学習結果のサマリーを返す"""
        loss_improvement = self.history["loss"][0] - self.history["loss"][-1]
        q_improvement = self.history["mean_q"][0] - self.history["mean_q"][-1]
        laminar_improvement = self.history["frac_laminar"][-1] - self.history["frac_laminar"][0]
        
        return {
            "data_type": self.data_type,
            "steps": len(self.history["loss"]) - 1,
            "initial_loss": self.history["loss"][0],
            "final_loss": self.history["loss"][-1],
            "loss_improvement": loss_improvement,
            "initial_mean_q": self.history["mean_q"][0],
            "final_mean_q": self.history["mean_q"][-1],
            "q_improvement": q_improvement,
            "initial_laminar": self.history["frac_laminar"][0],
            "final_laminar": self.history["frac_laminar"][-1],
            "laminar_improvement": laminar_improvement,
            "history": self.history,
        }
    
    def save_final_model(self, output_name: str = None):
        """最終モデルを保存"""
        if output_name is None:
            output_name = f"{self.run_id}_model_trained_{self.data_type}.pt"
        torch.save(self.model.state_dict(), output_name)
        print(f"✓ Final model saved: {output_name}")
        
        # 統計情報も保存
        stats_name = output_name.replace(".pt", "_stats.json")
        summary = self.get_summary()
        # historyはnumpy配列を含むのでJSON化できないので除外
        summary_json = {k: v for k, v in summary.items() if k != "history"}
        with open(stats_name, 'w') as f:
            json.dump(summary_json, f, indent=2)
        print(f"✓ Training stats saved: {stats_name}")

        return output_name, stats_name


def print_summary(summary: Dict):
    """学習結果サマリーを表示"""
    print(f"\n{'='*60}")
    print("📊 Training Summary:")
    print(f"  Data Type: {summary['data_type']}")
    print(f"  Steps: {summary['steps']}")
    print(f"  Loss: {summary['initial_loss']:.4f} → {summary['final_loss']:.4f} "
          f"(改善: {summary['loss_improvement']:.4f})")
    print(f"  Mean Q: {summary['initial_mean_q']:.4f} → {summary['final_mean_q']:.4f} "
          f"(改善: {summary['q_improvement']:.4f})")
    print(f"  Laminar: {summary['initial_laminar']:.2%} → {summary['final_laminar']:.2%} "
          f"(改善: {summary['laminar_improvement']:+.1%})")
    
    print(f"\n📈 Evaluation:")
    
    # Loss評価
    if summary['final_loss'] < 1.0:
        print(f"  ✅ Loss < 1.0: Excellent learning!")
    elif summary['final_loss'] < 5.0:
        print(f"  🟡 Loss < 5.0: Good learning!")
    else:
        print(f"  ⚠️  Loss >= 5.0: Limited learning (try more steps or different data)")
    
    # Q値評価
    if summary['final_mean_q'] < 10:
        print(f"  ✅ Mean Q < 10: Regularity Monitor working well!")
    else:
        print(f"  ⚠️  Mean Q >= 50: Regularity Monitor not working properly")
    
    # Laminar評価
    if summary['final_laminar'] > 0.5:
        print(f"  ✅ Laminar > 50%: Excellent pattern recognition!")
    elif summary['final_laminar'] > 0.2:
        print(f"  🟡 Laminar > 20%: Some pattern recognition!")
    else:
        print(f"  ⚠️  Laminar < 20%: Limited pattern recognition")
    
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="SRSM v2.0 Enhanced Quick Training")
    parser.add_argument("--config", type=str, default="tiny", 
                        choices=["tiny", "small", "medium", "large", "xl"],
                        help="Model configuration")
    parser.add_argument("--vocab_size", type=int, default=1000,
                        help="Vocabulary size")
    parser.add_argument("--batch_size", type=int, default=4,
                        help="Batch size")
    parser.add_argument("--seq_length", type=int, default=128,
                        help="Sequence length")
    parser.add_argument("--steps", type=int, default=50,
                        help="Number of training steps")
    parser.add_argument("--learning_rate", type=float, default=3e-4,
                        help="Learning rate")
    parser.add_argument("--weight_decay", type=float, default=0.01,
                        help="Weight decay for regularization")
    parser.add_argument("--data_type", type=str, default="pattern",
                        choices=["pattern", "textlike", "random", "needle"],
                        help="Type of training data")
    parser.add_argument("--model_type", type=str, default="srsm", choices=["srsm","transformer"], help="Model type: srsm (default) or transformer baseline")
    parser.add_argument("--device", type=str, default="cpu",
                        help="Device (cpu or cuda)")
    parser.add_argument("--no_lr_schedule", action="store_true",
                        help="Disable learning rate scheduling")
    
    args = parser.parse_args()
    run_id = secrets.token_hex(8)
    
    # データタイプ情報を表示
    if args.data_type == "pattern":
        print("📊 Data Type: Repeating Pattern (length=10)")
        print("   Best for: Quick validation, fastest convergence")
    elif args.data_type == "textlike":
        print("📊 Data Type: Text-like (Zipf distribution)")
        print("   Best for: More realistic evaluation")
    elif args.data_type == "random":
        print("📊 Data Type: Random (baseline)")
        print("   Best for: Comparison baseline")
    
    print(f"{'='*60}")
    print(f"SRSM v2.0 Enhanced Quick Training")
    print(f"Config: {args.config}")
    print(f"Vocab Size: {args.vocab_size}")
    print(f"Device: {args.device}")
    print(f"Data Type: {args.data_type}")
    print(f"Steps: {args.steps}")
    print(f"{'='*60}\n")
    
    # トレーナー作成
    trainer = EnhancedQuickTrainer(
        config_name=args.config,
        vocab_size=args.vocab_size,
        batch_size=args.batch_size,
        seq_length=args.seq_length,
        learning_rate=args.learning_rate,
        weight_decay=args.weight_decay,
        device=args.device,
        data_type=args.data_type,
        use_lr_schedule=not args.no_lr_schedule,
        model_type=args.model_type,
        run_id=run_id
    )
    
    # 学習実行
    summary = trainer.train(steps=args.steps)
    
    # サマリー表示
    print_summary(summary)
    
    # 最終モデル保存
    model_name, stats_name = trainer.save_final_model()
    
    print(f"{'='*60}")
    print("✅ Training completed successfully!")
    print(f"{'='*60}\n")
    
    # 次のステップを提案
    print("Next steps:")
    print("1. Run benchmark with trained model:")
    print(f"   python bench_srsm_v2_suite.py --config {args.config} \\")
    print(f"     --vocab_size {args.vocab_size} \\")
    print(f"     --checkpoint {model_name}")
    print("\n2. Try longer training:")
    if args.steps < 1000:
        print(f"   python quick_train_enhanced.py --steps 1000 --data_type {args.data_type}")
    print("\n3. Try different data types:")
    for dt in ["pattern", "textlike", "random"]:
        if dt != args.data_type:
            print(f"   python quick_train_enhanced.py --steps {args.steps} --data_type {dt}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()