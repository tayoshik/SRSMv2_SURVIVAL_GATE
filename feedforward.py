"""
SRSM v2.0 Feed-Forward Network Module

Standard position-wise feed-forward network with GELU activation.
This is a standard Transformer component used in SRSM blocks.
"""

import torch
import torch.nn as nn


class FeedForward(nn.Module):
    """
    Position-wise feed-forward network.
    
    Architecture:
        Linear(d_model -> d_ff) -> GELU -> Dropout -> Linear(d_ff -> d_model) -> Dropout
    """
    
    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        """
        Initialize feed-forward network.
        
        Args:
            d_model: Model dimension
            d_ff: Hidden dimension (typically 4 * d_model)
            dropout: Dropout probability
        """
        super().__init__()
        self.fc1 = nn.Linear(d_model, d_ff)
        self.fc2 = nn.Linear(d_ff, d_model)
        self.dropout = nn.Dropout(dropout)
        self.activation = nn.GELU()
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            x: Input tensor [B, T, D]
        
        Returns:
            Output tensor [B, T, D]
        """
        x = self.fc1(x)
        x = self.activation(x)
        x = self.dropout(x)
        x = self.fc2(x)
        x = self.dropout(x)
        return x


if __name__ == "__main__":
    ff = FeedForward(d_model=768, d_ff=3072)
    x = torch.randn(2, 32, 768)
    y = ff(x)
    print(f"Input: {x.shape}, Output: {y.shape}")
