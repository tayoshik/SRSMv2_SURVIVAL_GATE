"""
SRSM v2.0 Training Configuration Module

Training-specific hyperparameters and settings.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class TrainingConfig:
    """Configuration for training SRSM models."""
    
    # Optimization
    learning_rate: float = 3e-4
    weight_decay: float = 0.01
    beta1: float = 0.9
    beta2: float = 0.95
    grad_clip: float = 1.0
    
    # Learning rate schedule
    warmup_steps: int = 2000
    lr_decay_iters: int = 600000
    min_lr: float = 3e-5
    
    # Training loop
    batch_size: int = 32
    max_iters: int = 600000
    eval_interval: int = 1000
    eval_iters: int = 200
    log_interval: int = 10
    
    # Checkpointing
    save_interval: int = 5000
    checkpoint_dir: str = "checkpoints"
    keep_last_n: int = 3
    
    # Data
    dataset_name: str = "wikitext"
    block_size: int = 512
    
    # Mixed precision
    use_amp: bool = True
    
    # Distributed training
    ddp: bool = False
    ddp_backend: str = "nccl"
    
    # Reproducibility
    seed: int = 1337
    
    def __post_init__(self):
        self.checkpoint_dir = Path(self.checkpoint_dir)
