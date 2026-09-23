"""
SRSM v2.0 Utilities Module

General utility functions.
"""

import torch
import random
import numpy as np


def set_seed(seed: int):
    """Set random seed for reproducibility."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def count_parameters(model: torch.nn.Module) -> int:
    """Count trainable parameters."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def get_device():
    """Get available device."""
    return "cuda" if torch.cuda.is_available() else "cpu"


def format_time(seconds: float) -> str:
    """Format seconds as human-readable time."""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"


if __name__ == "__main__":
    print("Utils module loaded successfully")
