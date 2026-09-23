"""
SRSM v2.0 Learning Rate Scheduler Module

Cosine learning rate schedule with warmup.
"""

import torch
import math


class CosineSchedulerWithWarmup:
    """Cosine learning rate schedule with linear warmup."""
    
    def __init__(
        self,
        optimizer: torch.optim.Optimizer,
        warmup_steps: int,
        max_steps: int,
        min_lr: float,
    ):
        self.optimizer = optimizer
        self.warmup_steps = warmup_steps
        self.max_steps = max_steps
        self.min_lr = min_lr
        self.base_lr = optimizer.param_groups[0]['lr']
        self.step_count = 0
    
    def get_lr(self):
        """Compute current learning rate."""
        if self.step_count < self.warmup_steps:
            # Linear warmup
            return self.base_lr * self.step_count / self.warmup_steps
        
        # Cosine decay
        progress = (self.step_count - self.warmup_steps) / (self.max_steps - self.warmup_steps)
        progress = min(1.0, progress)
        cosine_decay = 0.5 * (1 + math.cos(math.pi * progress))
        return self.min_lr + (self.base_lr - self.min_lr) * cosine_decay
    
    def step(self):
        """Update learning rate."""
        self.step_count += 1
        lr = self.get_lr()
        for param_group in self.optimizer.param_groups:
            param_group['lr'] = lr


if __name__ == "__main__":
    print("Scheduler module loaded successfully")
