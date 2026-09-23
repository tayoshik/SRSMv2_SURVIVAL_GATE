"""
SRSM v2.0 Checkpointing Module

Utilities for saving and loading model checkpoints.
"""

import torch
from pathlib import Path


def save_checkpoint(model, optimizer, config, iter_num, checkpoint_dir, filename="checkpoint.pt"):
    """Save model checkpoint."""
    checkpoint_path = Path(checkpoint_dir) / filename
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    
    torch.save({
        'iter_num': iter_num,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'config': config,
    }, checkpoint_path)
    
    return checkpoint_path


def load_checkpoint(checkpoint_path, model, optimizer=None):
    """Load model checkpoint."""
    checkpoint = torch.load(checkpoint_path, map_location='cpu')
    model.load_state_dict(checkpoint['model_state_dict'])
    
    if optimizer is not None and 'optimizer_state_dict' in checkpoint:
        optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
    
    return checkpoint.get('iter_num', 0), checkpoint.get('config', None)


if __name__ == "__main__":
    print("Checkpointing module loaded successfully")
