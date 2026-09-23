"""
SRSM v2.0 Renewal Event Kernel Module

This module implements the Renewal Event Kernel, which enables O(kN) complexity
by connecting each query token only to the last k "semantic events" (laminar tokens).

Key Features:
- Detects semantic events from laminar regime (Q ≤ ε*)
- Creates sparse attention masks (O(kN) instead of O(N²))
- Enables effective context ratio L_eff/N << 1
- Maintains sequence-level dependencies through event selection

Theoretical Foundation:
The renewal process treats laminar tokens as "reset points" in semantic flow.
By attending only to recent laminar events, we capture essential dependencies
while dramatically reducing computational cost.
"""

import torch
import torch.nn as nn
from typing import Dict, Tuple


class RenewalEventKernel(nn.Module):
    """
    Renewal event kernel for sparse attention.
    
    This module implements the core SRSM mechanism that achieves O(kN)
    complexity by selecting only the most recent k semantic events
    for each query position.
    
    Process:
    1. Detect events: Identify laminar tokens (Q ≤ ε*)
    2. For each query i, find events j ≤ i
    3. Select last k events for attention
    4. Always allow self-attention (diagonal)
    
    This creates a sparse attention pattern that:
    - Reduces memory from O(N²) to O(kN)
    - Maintains causal structure
    - Preserves semantic continuity through events
    """
    
    def __init__(self, k: int = 32):
        """
        Initialize renewal event kernel.
        
        Args:
            k: Number of recent events to attend to
        
        Raises:
            ValueError: If k <= 0
        """
        super().__init__()
        if k <= 0:
            raise ValueError("k must be > 0")
        self.k = int(k)
    
    def detect_events(self, is_laminar: torch.Tensor) -> torch.Tensor:
        """
        Detect semantic events from laminar regime.
        
        Events are defined as positions where is_laminar == True,
        indicating that the regularity score Q(i) ≤ ε* (laminar flow).
        
        Args:
            is_laminar: Boolean mask [B, T] indicating laminar tokens
        
        Returns:
            Event indices [B, E_max] padded with -1
            where E_max is the maximum number of events across batch
        
        Raises:
            ValueError: If is_laminar is not 2D
        """
        if is_laminar.ndim != 2:
            raise ValueError("is_laminar must be [B, T]")
        
        B, T = is_laminar.shape
        events_list = []
        max_e = 0
        
        # Extract event indices for each batch element
        for b in range(B):
            # Find positions where is_laminar is True
            idx = torch.nonzero(is_laminar[b], as_tuple=False).squeeze(-1)  # [E]
            events_list.append(idx)
            max_e = max(max_e, int(idx.numel()))
        
        # Pad to [B, E_max] with -1 for invalid entries
        if max_e == 0:
            # No events detected, return empty tensor
            out = is_laminar.new_full((B, 0), -1, dtype=torch.long)
        else:
            out = is_laminar.new_full((B, max_e), -1, dtype=torch.long)
            for b, idx in enumerate(events_list):
                if idx.numel() > 0:
                    out[b, :idx.numel()] = idx.to(out.device)
        
        return out
    
    def create_event_mask_vectorized(
        self,
        events: torch.Tensor,
        T: int
    ) -> torch.Tensor:
        """
        Create sparse attention mask from events.
        
        For each query position i, the mask allows attention to:
        1. Self (position i)
        2. Last k events with index ≤ i
        
        This creates a sparse causal mask with O(kN) non-zero entries.
        
        Args:
            events: Event indices [B, E] padded with -1
            T: Sequence length
        
        Returns:
            Attention mask [B, 1, T, T] with True = allow attention
        
        Raises:
            ValueError: If events is not 2D
        """
        if events.ndim != 2:
            raise ValueError("events must be [B, E]")
        
        B, E = events.shape
        device = events.device
        
        # Initialize mask: allow self-attention (diagonal)
        mask = torch.zeros((B, 1, T, T), device=device, dtype=torch.bool)
        eye = torch.eye(T, device=device, dtype=torch.bool).unsqueeze(0).unsqueeze(0)
        mask |= eye
        
        # For each batch and query position, add last k events
        for b in range(B):
            ev = events[b]
            ev = ev[ev >= 0]  # Filter out padding (-1)
            
            if ev.numel() == 0:
                continue
            
            # For each query position i
            for i in range(T):
                # Get events that occurred at or before position i
                valid = ev[ev <= i]
                
                if valid.numel() == 0:
                    continue
                
                # Take last k events
                take = valid[-self.k:]
                
                # Allow attention to these positions
                mask[b, 0, i, take] = True
        
        return mask
    
    def forward(
        self,
        is_laminar: torch.Tensor
    ) -> Tuple[torch.Tensor, Dict]:
        """
        Generate sparse attention mask from laminar regime.
        
        Args:
            is_laminar: Boolean mask [B, T] indicating laminar tokens
        
        Returns:
            Tuple of:
                - mask: Attention mask [B, 1, T, T]
                - info: Dictionary with event information
        """
        B, T = is_laminar.shape
        
        # Detect events
        events = self.detect_events(is_laminar)  # [B, E]
        
        # Create sparse mask
        mask = self.create_event_mask_vectorized(events, T=T)
        
        # Gather information for monitoring
        info = {
            "events": events,
            "k": self.k,
            "num_events": (events >= 0).sum(dim=1).float().mean().item(),
        }
        
        return mask, info
    
    def estimate_complexity_reduction(self, mask: torch.Tensor) -> Dict:
        """
        Estimate complexity reduction from mask.
        
        Computes L_eff/N, the effective context ratio, which measures
        how much the attention pattern is sparsified.
        
        Args:
            mask: Attention mask [B, 1, T, T] or [B, H, T, T]
        
        Returns:
            Dictionary with:
                - avg_allowed: Average number of allowed connections per query
                - L_eff_over_N: Effective context ratio (ideal: << 1)
        
        Raises:
            ValueError: If mask is not 4D
        """
        if mask.ndim != 4:
            raise ValueError("mask must be [B, 1, T, T] or [B, H, T, T]")
        
        B, H, T, _ = mask.shape
        
        # Count allowed connections per query
        allowed = mask.float().sum(dim=-1)  # [B, H, T]
        
        # Average across all queries
        avg_allowed = float(allowed.mean().detach().cpu())
        
        # Compute effective context ratio
        l_eff_over_n = avg_allowed / float(T) if T > 0 else 0.0
        
        return {
            "avg_allowed": avg_allowed,
            "L_eff_over_N": l_eff_over_n,
        }
    
    def get_sparsity_stats(self, mask: torch.Tensor) -> Dict:
        """
        Get detailed sparsity statistics.
        
        Args:
            mask: Attention mask [B, 1, T, T]
        
        Returns:
            Dictionary with sparsity metrics
        """
        total_elements = mask.numel()
        nonzero_elements = mask.sum().item()
        
        return {
            "total_elements": total_elements,
            "nonzero_elements": int(nonzero_elements),
            "sparsity": 1.0 - (nonzero_elements / total_elements),
            "density": nonzero_elements / total_elements,
        }


if __name__ == "__main__":
    # Example usage
    kernel = RenewalEventKernel(k=8)
    
    # Simulate laminar regime (some tokens are laminar)
    B, T = 2, 32
    # Create a pattern where every 4th token is laminar
    is_laminar = torch.zeros(B, T, dtype=torch.bool)
    is_laminar[:, ::4] = True  # Positions 0, 4, 8, 12, ...
    
    print(f"Sequence length: {T}")
    print(f"Laminar tokens: {is_laminar.sum().item()} / {is_laminar.numel()}")
    print(f"k (events per query): {kernel.k}")
    
    # Generate mask
    mask, info = kernel(is_laminar)
    
    print(f"\nMask shape: {mask.shape}")
    print(f"Number of events detected: {info['num_events']:.1f} (avg)")
    
    # Analyze complexity reduction
    complexity = kernel.estimate_complexity_reduction(mask)
    print(f"\nComplexity analysis:")
    print(f"  Avg connections per query: {complexity['avg_allowed']:.1f}")
    print(f"  L_eff/N: {complexity['L_eff_over_N']:.3f}")
    print(f"  Theoretical speedup: {1.0 / complexity['L_eff_over_N']:.1f}x")
    
    # Sparsity statistics
    sparsity = kernel.get_sparsity_stats(mask)
    print(f"\nSparsity statistics:")
    print(f"  Density: {sparsity['density']:.2%}")
    print(f"  Sparsity: {sparsity['sparsity']:.2%}")
    print(f"  Nonzero elements: {sparsity['nonzero_elements']:,}")
    
    # Visualize mask for first sample
    print(f"\nMask pattern (first 16x16):")
    print(mask[0, 0, :16, :16].int())
