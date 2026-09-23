"""
SRSM v2.0 Metrics Module

Evaluation metrics for language modeling.
"""

import torch
import math


def compute_perplexity(loss: float) -> float:
    """Compute perplexity from cross-entropy loss."""
    return math.exp(min(loss, 100))  # Cap to prevent overflow


def compute_accuracy(logits: torch.Tensor, labels: torch.Tensor) -> float:
    """Compute token-level accuracy."""
    predictions = logits.argmax(dim=-1)
    mask = (labels != -100)
    correct = (predictions == labels) & mask
    return (correct.sum() / mask.sum()).item() if mask.sum() > 0 else 0.0


if __name__ == "__main__":
    print("Metrics module loaded successfully")
