"""
SRSM v2.0 Block Module

A single SRSM block consisting of:
1. Layer normalization
2. SRSM attention
3. Residual connection
4. Layer normalization
5. Feed-forward network  
6. Residual connection
"""

import torch
import torch.nn as nn
from typing import Optional
from attention import SRSMAttention
from feedforward import FeedForward
from regularity_monitor import RegularityStats


class SRSMBlock(nn.Module):
    """
    SRSM transformer block.
    
    Architecture (Pre-LN variant):
        x -> LN -> Attention -> Add(x) -> LN -> FFN -> Add -> output
    """
    
    def __init__(
        self,
        d_model: int,
        attention: SRSMAttention,
        feedforward: FeedForward,
    ):
        """
        Initialize SRSM block.
        
        Args:
            d_model: Model dimension
            attention: SRSMAttention instance
            feedforward: FeedForward instance
        """
        super().__init__()
        self.attention = attention
        self.feedforward = feedforward
        
        # Layer normalization
        self.ln1 = nn.LayerNorm(d_model)
        self.ln2 = nn.LayerNorm(d_model)
    
    def forward(
        self,
        hidden_states: torch.Tensor
    ) -> tuple[torch.Tensor, Optional[RegularityStats]]:
        """
        Forward pass.
        
        Args:
            hidden_states: Input tensor [B, T, D]
        
        Returns:
            Tuple of:
                - Output tensor [B, T, D]
                - RegularityStats from attention
        """
        # Attention block with pre-norm
        residual = hidden_states
        hidden_states = self.ln1(hidden_states)
        attn_out, reg_stats = self.attention(hidden_states)
        hidden_states = residual + attn_out
        
        # FFN block with pre-norm
        residual = hidden_states
        hidden_states = self.ln2(hidden_states)
        ffn_out = self.feedforward(hidden_states)
        hidden_states = residual + ffn_out
        
        return hidden_states, reg_stats


if __name__ == "__main__":
    from config import SRSMConfig
    from regularity_monitor import RegularityMonitor
    from k41_scaling import K41ScalingBias
    from renewal_kernel import RenewalEventKernel
    from leray_hopf import LerayHopfProjector
    
    config = SRSMConfig()
    
    # Initialize components
    regularity = RegularityMonitor(config.d_model, config.eps_star, config.sigma_q)
    k41 = K41ScalingBias(alpha=config.k41_alpha)
    renewal = RenewalEventKernel(k=config.renewal_k)
    projector = LerayHopfProjector(eta=config.leray_eta)
    
    attention = SRSMAttention(
        d_model=config.d_model,
        n_heads=config.n_heads,
        regularity=regularity,
        k41=k41,
        renewal=renewal,
        projector=projector,
    )
    
    feedforward = FeedForward(config.d_model, config.d_ff)
    
    block = SRSMBlock(config.d_model, attention, feedforward)
    
    # Test forward
    x = torch.randn(2, 32, config.d_model)
    y, stats = block(x)
    print(f"Input: {x.shape}, Output: {y.shape}")
    print(f"Stats: {stats}")
