"""
SRSM v2.0 Visualization Module

Utilities for visualizing model behavior and training progress.
"""

import torch
import matplotlib.pyplot as plt
import numpy as np


def plot_attention_pattern(attention_weights: torch.Tensor, save_path: str = None):
    """
    Visualize attention pattern.
    
    Args:
        attention_weights: [H, T, T] or [T, T]
        save_path: Path to save figure
    """
    if attention_weights.dim() == 3:
        # Average over heads
        attn = attention_weights.mean(0).cpu().numpy()
    else:
        attn = attention_weights.cpu().numpy()
    
    plt.figure(figsize=(10, 8))
    plt.imshow(attn, cmap='viridis', aspect='auto')
    plt.colorbar(label='Attention Weight')
    plt.xlabel('Key Position')
    plt.ylabel('Query Position')
    plt.title('Attention Pattern')
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    else:
        plt.show()
    plt.close()


def plot_regularity_scores(q_scores: torch.Tensor, eps_star: float, save_path: str = None):
    """Plot regularity scores Q(i) over sequence."""
    q = q_scores.cpu().numpy()
    
    plt.figure(figsize=(12, 4))
    plt.plot(q, label='Q(i)', alpha=0.7)
    plt.axhline(y=eps_star, color='r', linestyle='--', label=f'ε* = {eps_star}')
    plt.fill_between(range(len(q)), 0, eps_star, alpha=0.2, color='green', label='Laminar regime')
    plt.xlabel('Position')
    plt.ylabel('Regularity Score')
    plt.title('Regularity Scores Q(i)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    else:
        plt.show()
    plt.close()


if __name__ == "__main__":
    print("Visualization module loaded successfully")
