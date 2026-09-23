"""
SRSM v2.0 Leray-Hopf Projector Module

This module implements the Leray-Hopf projection mechanism, which enforces
energy inequalities on attention distributions. Named after the mathematical
Leray-Hopf projection in fluid dynamics, this component prevents excessive
"peaking" in attention weights, ensuring stability and regularity.

Key Features:
- Detects excessive peaking in attention probabilities
- Smooths peaked distributions by redistributing mass
- Maintains row-stochastic property (∑_j attn_ij = 1)
- Prevents energy blow-up analogous to fluid dynamics
"""

import torch
import torch.nn as nn
from typing import Optional, Tuple


class LerayHopfProjector(nn.Module):
    """
    Projects attention probabilities to prevent excessive peaking.
    
    The Leray-Hopf projection enforces an energy inequality by limiting
    the maximum attention weight in each row. When a row has a peak
    exceeding the threshold (1 - η), the excess mass is redistributed
    uniformly across all positions.
    
    This is analogous to the Leray-Hopf projection in the Navier-Stokes
    equations, which ensures energy dissipation in fluid flows.
    
    Mathematical formulation:
    - Threshold: τ = max(max_j(a_ij) - (1 - η), 0)
    - If τ > 0, redistribute excess mass uniformly
    - Ensure ∑_j a_ij = 1 after projection
    """
    
    def __init__(self, eta: float = 0.05, clamp_min: float = 1e-9):
        """
        Initialize Leray-Hopf projector.
        
        Args:
            eta: Projection strength parameter (default: 0.05)
                 Smaller eta allows more peaking, larger eta enforces more smoothing
            clamp_min: Minimum value for numerical stability (default: 1e-9)
        
        Raises:
            ValueError: If eta < 0
        """
        super().__init__()
        if eta < 0:
            raise ValueError("eta must be >= 0")
        
        self.eta = float(eta)
        self.clamp_min = float(clamp_min)
    
    def compute_threshold(self, attn_probs: torch.Tensor) -> torch.Tensor:
        """
        Compute threshold for each attention row.
        
        The threshold measures how much the maximum attention weight
        exceeds the allowed peak of (1 - η).
        
        Args:
            attn_probs: Attention probabilities [B, H, T, T]
                       Row-stochastic (sum over last dim = 1)
        
        Returns:
            Threshold per row [B, H, T, 1]
        
        Raises:
            ValueError: If attn_probs is not 4D
        """
        if attn_probs.ndim != 4:
            raise ValueError("attn_probs must be [B, H, T, T]")
        
        # Compute maximum attention weight per row
        row_max = attn_probs.max(dim=-1, keepdim=True).values  # [B, H, T, 1]
        
        # Allowed maximum peak
        allowed = 1.0 - self.eta
        
        # Compute excess (how much we need to reduce)
        threshold = torch.clamp(row_max - allowed, min=0.0)
        
        return threshold
    
    def project_scores(
        self,
        scores: torch.Tensor,
        threshold: torch.Tensor
    ) -> torch.Tensor:
        """
        Project attention scores using temperature scaling.
        
        This is an alternative projection method that scales scores
        before softmax to prevent peaking. Can be used instead of
        the main forward method for pre-softmax scores.
        
        Args:
            scores: Pre-softmax attention scores [B, H, T, T]
            threshold: Threshold per row [B, H, T, 1]
        
        Returns:
            Projected scores [B, H, T, T]
        
        Raises:
            ValueError: If shapes don't match
        """
        if scores.shape[:3] != threshold.shape[:3] or threshold.shape[-1] != 1:
            raise ValueError("shape mismatch in project_scores")
        
        # Temperature scaling: T = 1 + threshold
        # Higher threshold -> higher temperature -> more smoothing
        temperature = 1.0 + threshold
        
        return scores / temperature
    
    def forward(self, attn_probs: torch.Tensor, valid_mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        """
        Apply Leray-Hopf projection to attention probabilities.

        Process:
        1. Identify rows with excessive peaking
        2. Compute excess mass to redistribute
        3. Remove excess from peak position
        4. Redistribute uniformly across all positions
        5. Renormalize to maintain row-stochastic property

        Args:
            attn_probs: Attention probabilities [B, H, T, T]
                       Assumed to be >=0 and row-stochastic
            valid_mask: Optional boolean mask [B, 1, T, T] (broadcastable to
                attn_probs), True at positions the caller's attention mask
                actually allows. When provided, excess mass is redistributed
                ONLY across valid positions (divided by the per-row valid
                count, not the full sequence length T) and invalid positions
                are forced to exactly 0. Without this, redistributing
                `excess / T` uniformly across ALL T columns - including
                positions a causal/renewal mask disallowed, which softmax
                had already driven to ~0 - reintroduces a nonzero weight on
                disallowed (e.g. future) positions, leaking their value
                vectors into the attention output. This was found by the
                Bootstrap Step B0 causality audit as a SECOND, independent
                non-causal defect beyond the regularity-monitor FFT leak
                (see 10_reports/BOOTSTRAP_STEP_B0_REPORT.md): it survived
                even after the FFT fix, because it does not depend on the
                renewal mask's event selection at all, only on this
                module's own unconditional `excess / T` term. Passing
                valid_mask fixes this; omitting it preserves the original
                (non-causal) formula for backward-compatible/standalone use.

        Returns:
            Projected attention probabilities [B, H, T, T]
            Row-stochastic and with limited peaking

        Raises:
            ValueError: If attn_probs is not 4D
        """
        if attn_probs.ndim != 4:
            raise ValueError("attn_probs must be [B, H, T, T]")

        if valid_mask is not None:
            vm = valid_mask.to(attn_probs.dtype)
            x = attn_probs * vm
            x = x / x.sum(dim=-1, keepdim=True).clamp(min=self.clamp_min)
        else:
            # Ensure numerical stability and row-stochastic property
            x = torch.clamp(attn_probs, min=self.clamp_min)
            x = x / x.sum(dim=-1, keepdim=True)

        # Compute threshold for each row
        threshold = self.compute_threshold(x)  # [B, H, T, 1]

        # Find maximum values and their positions
        row_max, argmax = x.max(dim=-1, keepdim=True)  # [B, H, T, 1]

        # Compute excess mass to redistribute
        excess = torch.clamp(row_max - (1.0 - self.eta), min=0.0)

        # Clone to avoid in-place modification issues
        x_projected = x.clone()

        # Remove excess from peak position
        x_projected.scatter_add_(-1, argmax, -excess)

        if valid_mask is not None:
            # Redistribute excess ONLY across valid (causally-allowed)
            # positions; invalid positions never receive any mass.
            valid_count = vm.sum(dim=-1, keepdim=True).clamp(min=1.0)
            x_projected = x_projected + (excess / valid_count) * vm
            x_projected = torch.clamp(x_projected, min=0.0) * vm
            x_projected = x_projected / x_projected.sum(dim=-1, keepdim=True).clamp(min=self.clamp_min)
        else:
            # Redistribute excess uniformly across all positions (legacy,
            # non-causal when attn_probs came from a masked/causal softmax)
            T = x.shape[-1]
            x_projected = x_projected + (excess / T)

            # Ensure non-negativity and renormalize
            x_projected = torch.clamp(x_projected, min=self.clamp_min)
            x_projected = x_projected / x_projected.sum(dim=-1, keepdim=True)

        return x_projected
    
    def get_projection_stats(self, attn_probs: torch.Tensor) -> dict:
        """
        Compute statistics about the projection.
        
        Useful for monitoring and debugging.
        
        Args:
            attn_probs: Attention probabilities [B, H, T, T]
        
        Returns:
            Dictionary with statistics:
                - mean_peak: Mean of maximum attention weights
                - frac_projected: Fraction of rows that needed projection
                - mean_threshold: Mean threshold value
        """
        with torch.no_grad():
            row_max = attn_probs.max(dim=-1).values
            threshold = self.compute_threshold(attn_probs)
            
            mean_peak = row_max.mean().item()
            frac_projected = (threshold > 0).float().mean().item()
            mean_threshold = threshold.mean().item()
            
            return {
                "mean_peak": mean_peak,
                "frac_projected": frac_projected,
                "mean_threshold": mean_threshold,
            }


if __name__ == "__main__":
    # Example usage
    projector = LerayHopfProjector(eta=0.05)
    
    # Create sample attention probabilities with some peaked distributions
    B, H, T = 2, 8, 10
    attn_probs = torch.softmax(torch.randn(B, H, T, T) * 3, dim=-1)
    
    # Make some rows very peaked
    attn_probs[:, :, :3, :] = 0.0
    attn_probs[:, :, :3, 0] = 1.0  # First 3 rows point to first token
    
    print(f"Input shape: {attn_probs.shape}")
    print(f"Max attention weight: {attn_probs.max().item():.4f}")
    print(f"Min attention weight: {attn_probs.min().item():.6f}")
    
    # Apply projection
    projected = projector(attn_probs)
    
    print(f"\nAfter projection:")
    print(f"Max attention weight: {projected.max().item():.4f}")
    print(f"Row sums: min={projected.sum(-1).min():.6f}, max={projected.sum(-1).max():.6f}")
    
    # Get statistics
    stats = projector.get_projection_stats(attn_probs)
    print(f"\nProjection statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value:.4f}")
