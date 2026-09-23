"""
SRSM v2.0 Kolmogorov K41 Scaling Bias Module

This module implements positional bias based on Kolmogorov's K41 turbulence theory.
The bias follows a power-law decay with distance: bias ∝ -|i-j|^(-α) where α = 5/3
is the Kolmogorov scaling exponent.

Key Features:
- Power-law positional bias following K41 theory
- Logarithmic transformation for numerical stability
- Caching mechanism for efficiency
- Reduces hyperparameter count vs learned positional embeddings

Mathematical Background:
The Kolmogorov 5/3 law describes energy cascade in turbulent flows:
E(k) ∝ k^(-5/3) where k is wavenumber. We apply this to positional bias,
creating a natural inductive bias that encodes distance relationships
without requiring learned parameters.
"""

import torch
import torch.nn as nn
from typing import Dict, Tuple


class K41ScalingBias(nn.Module):
    """
    Kolmogorov K41 scaling bias for attention mechanism.
    
    Adds a position-dependent bias to attention scores based on the
    Kolmogorov 5/3 power law from turbulence theory:
    
    bias[i,j] = -strength * α * log(|i-j| + ε)
    
    This creates a preference for nearby tokens while allowing long-range
    dependencies, with a natural power-law decay that requires no learning.
    
    Attributes:
        alpha: Scaling exponent (default: 5/3, Kolmogorov value)
        strength: Overall strength of the bias
        eps: Small constant for numerical stability
    """
    
    def __init__(
        self,
        alpha: float = 5.0 / 3.0,
        strength: float = 1.0,
        eps: float = 1e-6
    ):
        """
        Initialize K41 scaling bias.
        
        Args:
            alpha: Power-law exponent (default: 5/3)
            strength: Multiplicative strength parameter
            eps: Epsilon for numerical stability
        """
        super().__init__()
        self.alpha = float(alpha)
        self.strength = float(strength)
        self.eps = float(eps)
        
        # Cache for precomputed biases
        # Key: (T, device, dtype) -> Value: bias tensor [1, 1, T, T]
        self._cache: Dict[Tuple, torch.Tensor] = {}
    
    def _distance_matrix(
        self,
        T: int,
        device: torch.device,
        dtype: torch.dtype
    ) -> torch.Tensor:
        """
        Compute pairwise distance matrix |i - j|.
        
        Args:
            T: Sequence length
            device: Target device
            dtype: Target dtype
        
        Returns:
            Distance matrix [T, T] where entry [i,j] = |i - j|
        """
        idx = torch.arange(T, device=device, dtype=dtype)
        dist = (idx[:, None] - idx[None, :]).abs()
        return dist
    
    def precompute_bias(
        self,
        T: int,
        device: torch.device,
        dtype: torch.dtype
    ) -> torch.Tensor:
        """
        Precompute and cache K41 bias matrix.
        
        The bias follows: bias[i,j] = -strength * alpha * log(|i-j| + eps)
        
        Uses caching to avoid recomputation for the same sequence length.
        
        Args:
            T: Sequence length
            device: Target device
            dtype: Target dtype
        
        Returns:
            Bias tensor [1, 1, T, T] ready for broadcasting
        """
        # Check cache
        key = (T, str(device), str(dtype))
        if key in self._cache:
            return self._cache[key]
        
        # Compute distance matrix
        dist = self._distance_matrix(T, device=device, dtype=dtype)  # [T, T]
        
        # Clamp minimum distance to 1.0 to avoid excessive bias for adjacent tokens
        # This prevents the bias from dominating attention scores
        dist = torch.clamp(dist, min=1.0)
        
        # Apply K41 power-law via logarithm for numerical stability
        # bias = -strength * alpha * log(distance)
        # This is equivalent to (distance)^(-alpha) in log-space
        bias = -self.strength * self.alpha * torch.log(dist + self.eps)
        
        # Reshape for broadcasting: [1, 1, T, T]
        # Can be added to scores of shape [B, H, T, T]
        bias = bias.unsqueeze(0).unsqueeze(0)
        
        # Cache for future use
        self._cache[key] = bias
        
        return bias
    
    def forward(self, scores: torch.Tensor) -> torch.Tensor:
        """
        Add K41 bias to attention scores.
        
        Args:
            scores: Pre-softmax attention scores [B, H, T, T]
        
        Returns:
            Biased scores [B, H, T, T]
        
        Raises:
            ValueError: If scores is not 4D
        """
        if scores.ndim != 4:
            raise ValueError("scores must be [B, H, T, T]")
        
        B, H, T, _ = scores.shape
        
        # Get or compute bias
        bias = self.precompute_bias(T, device=scores.device, dtype=scores.dtype)
        
        # Add bias (broadcasts automatically)
        return scores + bias
    
    def clear_cache(self) -> None:
        """Clear the bias cache."""
        self._cache.clear()
    
    def get_cache_size(self) -> int:
        """Get the number of cached bias matrices."""
        return len(self._cache)
    
    def get_bias_stats(self, T: int, device: torch.device, dtype: torch.dtype) -> dict:
        """
        Get statistics about the bias matrix for a given sequence length.
        
        Args:
            T: Sequence length
            device: Target device  
            dtype: Target dtype
        
        Returns:
            Dictionary with statistics:
                - mean: Mean bias value
                - std: Standard deviation
                - min: Minimum bias value
                - max: Maximum bias value
        """
        bias = self.precompute_bias(T, device, dtype)
        
        return {
            "mean": bias.mean().item(),
            "std": bias.std().item(),
            "min": bias.min().item(),
            "max": bias.max().item(),
        }


if __name__ == "__main__":
    # Example usage
    k41_bias = K41ScalingBias(alpha=5.0/3.0, strength=1.0)
    
    # Create sample attention scores
    B, H, T = 2, 8, 16
    scores = torch.randn(B, H, T, T)
    
    print(f"Input scores shape: {scores.shape}")
    print(f"Scores range: [{scores.min():.3f}, {scores.max():.3f}]")
    
    # Apply K41 bias
    biased_scores = k41_bias(scores)
    
    print(f"\nBiased scores shape: {biased_scores.shape}")
    print(f"Biased scores range: [{biased_scores.min():.3f}, {biased_scores.max():.3f}]")
    
    # Get bias statistics
    stats = k41_bias.get_bias_stats(T, device=scores.device, dtype=scores.dtype)
    print(f"\nK41 bias statistics for T={T}:")
    for key, value in stats.items():
        print(f"  {key}: {value:.4f}")
    
    # Check caching
    print(f"\nCache size: {k41_bias.get_cache_size()}")
    _ = k41_bias(scores)  # Should use cached version
    print(f"Cache size after reuse: {k41_bias.get_cache_size()}")
    
    # Visualize bias pattern
    print("\nBias pattern (first 8x8 block):")
    bias = k41_bias.precompute_bias(T, device=scores.device, dtype=scores.dtype)
    print(bias[0, 0, :8, :8])
