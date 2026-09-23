"""
SRSM v2.0 Model Module

Main SRSM model consisting of:
- Token embeddings
- Position embeddings (optional, K41 provides positional bias)
- Stack of SRSM blocks
- Final layer normalization
"""

import torch
import torch.nn as nn
from typing import List, Optional
from config import SRSMConfig
from block import SRSMBlock
from attention import SRSMAttention
from feedforward import FeedForward
from regularity_monitor import RegularityMonitor, RegularityStats
from k41_scaling import K41ScalingBias
from renewal_kernel import RenewalEventKernel
from leray_hopf import LerayHopfProjector


class SRSMModel(nn.Module):
    """
    SRSM transformer model.
    
    Architecture:
        Embeddings -> Stack of SRSM blocks -> LayerNorm -> Output
    """
    
    def __init__(self, config: SRSMConfig, vocab_size: int):
        """
        Initialize SRSM model.
        
        Args:
            config: Model configuration
            vocab_size: Vocabulary size
        """
        super().__init__()
        self.config = config
        self.vocab_size = vocab_size
        
        # Token embeddings
        self.token_embedding = nn.Embedding(vocab_size, config.d_model)
        
        # Position embeddings (optional, can be disabled if relying on K41)
        self.pos_embedding = nn.Embedding(2048, config.d_model)
        
        # Create SRSM blocks
        self.blocks = nn.ModuleList([
            self._create_block(config) for _ in range(config.n_layers)
        ])
        
        # Final layer norm
        self.ln_f = nn.LayerNorm(config.d_model)
        
        # Dropout
        self.dropout = nn.Dropout(config.dropout)
        
        # Initialize weights
        self.apply(self._init_weights)
    
    def _create_block(self, config: SRSMConfig) -> SRSMBlock:
        """Create a single SRSM block with all components."""
        # Create shared or per-layer regularity monitor
        regularity = RegularityMonitor(
            d_model=config.d_model,
            eps_star=config.eps_star,
            sigma_q=config.sigma_q,
            w_geom_init=config.w_geom_init,
            w_freq_init=config.w_freq_init,
        )
        
        # Create K41 bias (can be shared across layers)
        k41 = K41ScalingBias(alpha=config.k41_alpha, strength=1.0)
        
        # Create renewal kernel (can be shared)
        renewal = RenewalEventKernel(k=config.renewal_k)
        
        # Create Leray-Hopf projector (can be shared)
        projector = LerayHopfProjector(eta=config.leray_eta)
        
        # Create attention
        attention = SRSMAttention(
            d_model=config.d_model,
            n_heads=config.n_heads,
            regularity=regularity,
            k41=k41,
            renewal=renewal,
            projector=projector,
            dropout=config.dropout,
        )
        
        # Create feedforward
        feedforward = FeedForward(
            d_model=config.d_model,
            d_ff=config.d_ff,
            dropout=config.dropout,
        )
        
        return SRSMBlock(
            d_model=config.d_model,
            attention=attention,
            feedforward=feedforward,
        )
    
    def _init_weights(self, module):
        """Initialize weights."""
        if isinstance(module, nn.Linear):
            torch.nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                torch.nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            torch.nn.init.normal_(module.weight, mean=0.0, std=0.02)
        elif isinstance(module, nn.LayerNorm):
            torch.nn.init.zeros_(module.bias)
            torch.nn.init.ones_(module.weight)
    
    def forward(
        self,
        input_ids: torch.Tensor,
        return_stats: bool = False,
    ) -> tuple[torch.Tensor, Optional[List[RegularityStats]]]:
        """
        Forward pass.
        
        Args:
            input_ids: Token indices [B, T]
            return_stats: Whether to return regularity statistics
        
        Returns:
            Tuple of:
                - Hidden states [B, T, D]
                - List of RegularityStats (if return_stats=True)
        """
        B, T = input_ids.shape
        device = input_ids.device
        
        # Token embeddings
        tok_emb = self.token_embedding(input_ids)  # [B, T, D]
        
        # Position embeddings
        positions = torch.arange(0, T, dtype=torch.long, device=device)
        pos_emb = self.pos_embedding(positions)  # [T, D]
        
        # Combine embeddings
        hidden_states = self.dropout(tok_emb + pos_emb)
        
        # Pass through blocks
        all_stats = [] if return_stats else None
        
        for block in self.blocks:
            hidden_states, stats = block(hidden_states)
            if return_stats:
                all_stats.append(stats)
        
        # Final layer norm
        hidden_states = self.ln_f(hidden_states)
        
        return hidden_states, all_stats
    
    def get_num_params(self) -> int:
        """Get total number of parameters."""
        return sum(p.numel() for p in self.parameters())


class SRSMForLM(nn.Module):
    """
    SRSM model for language modeling.
    
    Adds a language modeling head on top of SRSM model.
    """
    
    def __init__(self, config: SRSMConfig, vocab_size: int):
        """
        Initialize SRSM language model.
        
        Args:
            config: Model configuration
            vocab_size: Vocabulary size
        """
        super().__init__()
        self.model = SRSMModel(config, vocab_size)
        self.lm_head = nn.Linear(config.d_model, vocab_size, bias=False)
        
        # Tie weights with token embedding
        self.lm_head.weight = self.model.token_embedding.weight
    
    def forward(
        self,
        input_ids: torch.Tensor,
        labels: Optional[torch.Tensor] = None,
        return_stats: bool = False,
    ):
        """
        Forward pass with language modeling loss.
        
        Args:
            input_ids: Token indices [B, T]
            labels: Target labels [B, T] (optional)
            return_stats: Whether to return regularity statistics
        
        Returns:
            Dictionary with:
                - logits: [B, T, V]
                - loss: Scalar (if labels provided)
                - stats: List of RegularityStats (if return_stats=True)
        """
        hidden_states, stats = self.model(input_ids, return_stats=return_stats)
        logits = self.lm_head(hidden_states)
        
        loss = None
        if labels is not None:
            # Shift logits and labels for next-token prediction
            shift_logits = logits[..., :-1, :].contiguous()
            shift_labels = labels[..., 1:].contiguous()
            loss = nn.functional.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
                ignore_index=-100,
            )
        
        return {
            "logits": logits,
            "loss": loss,
            "stats": stats,
        }


if __name__ == "__main__":
    from config_presets import SRSMConfigPresets
    
    # Create tiny model for testing
    config = SRSMConfigPresets.tiny()
    vocab_size = 50257  # GPT-2 vocab size
    
    model = SRSMForLM(config, vocab_size)
    print(f"Model parameters: {model.model.get_num_params():,}")
    
    # Test forward
    input_ids = torch.randint(0, vocab_size, (2, 32))
    labels = torch.randint(0, vocab_size, (2, 32))
    
    output = model(input_ids, labels=labels, return_stats=True)
    print(f"Logits shape: {output['logits'].shape}")
    print(f"Loss: {output['loss'].item():.4f}")
    print(f"Num layers with stats: {len(output['stats'])}")
