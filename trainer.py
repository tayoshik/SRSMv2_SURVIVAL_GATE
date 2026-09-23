"""
SRSM v2.0 Trainer Module

Main training loop and evaluation logic.
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from typing import Optional
import time


class Trainer:
    """SRSM model trainer."""
    
    def __init__(
        self,
        model: nn.Module,
        train_loader: DataLoader,
        val_loader: Optional[DataLoader],
        optimizer: torch.optim.Optimizer,
        scheduler: Optional[torch.optim.lr_scheduler._LRScheduler],
        config,
        device: str = "cuda",
    ):
        self.model = model
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.optimizer = optimizer
        self.scheduler = scheduler
        self.config = config
        self.device = device
        
        self.model.to(device)
        self.iter_num = 0
        self.best_val_loss = float('inf')
    
    def train_step(self, batch):
        """Single training step."""
        self.model.train()
        input_ids = batch['input_ids'].to(self.device)
        labels = batch['labels'].to(self.device)
        
        # Forward
        outputs = self.model(input_ids, labels=labels)
        loss = outputs['loss']
        
        # Backward
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.config.grad_clip)
        self.optimizer.step()
        
        if self.scheduler is not None:
            self.scheduler.step()
        
        return loss.item()
    
    @torch.no_grad()
    def evaluate(self):
        """Evaluate on validation set."""
        self.model.eval()
        total_loss = 0
        num_batches = 0
        
        for batch in self.val_loader:
            if num_batches >= self.config.eval_iters:
                break
            
            input_ids = batch['input_ids'].to(self.device)
            labels = batch['labels'].to(self.device)
            
            outputs = self.model(input_ids, labels=labels)
            total_loss += outputs['loss'].item()
            num_batches += 1
        
        return total_loss / num_batches if num_batches > 0 else float('inf')
    
    def train(self):
        """Main training loop."""
        print(f"Starting training for {self.config.max_iters} iterations...")
        
        t0 = time.time()
        for batch in self.train_loader:
            if self.iter_num >= self.config.max_iters:
                break
            
            # Train step
            loss = self.train_step(batch)
            
            # Logging
            if self.iter_num % self.config.log_interval == 0:
                t1 = time.time()
                dt = t1 - t0
                lr = self.optimizer.param_groups[0]['lr']
                print(f"iter {self.iter_num}: loss {loss:.4f}, lr {lr:.2e}, time {dt*1000:.2f}ms")
                t0 = t1
            
            # Evaluation
            if self.iter_num % self.config.eval_interval == 0 and self.val_loader is not None:
                val_loss = self.evaluate()
                print(f"iter {self.iter_num}: val_loss {val_loss:.4f}")
                
                # Save best checkpoint
                if val_loss < self.best_val_loss:
                    self.best_val_loss = val_loss
                    self.save_checkpoint("best.pt")
            
            # Checkpointing
            if self.iter_num % self.config.save_interval == 0:
                self.save_checkpoint(f"iter_{self.iter_num}.pt")
            
            self.iter_num += 1
    
    def save_checkpoint(self, filename: str):
        """Save model checkpoint."""
        checkpoint_path = self.config.checkpoint_dir / filename
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        
        torch.save({
            'iter_num': self.iter_num,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'best_val_loss': self.best_val_loss,
        }, checkpoint_path)
        print(f"Saved checkpoint: {checkpoint_path}")


if __name__ == "__main__":
    print("Trainer module loaded successfully")
