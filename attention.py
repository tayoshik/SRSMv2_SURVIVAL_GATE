"""
SRSM v2.0 Attention Module

This module integrates all SRSM components into a unified attention mechanism:
- Regularity monitoring
- K41 scaling bias
- Renewal event kernel (O(kN) sparsity)
- Leray-Hopf projection

The SRSM attention mechanism replaces Transformer's O(N²) self-attention
with an O(kN) structured attention that maintains regularity guarantees.
"""

import torch
import torch.nn as nn
from typing import Tuple, Optional
from regularity_monitor import RegularityMonitor, RegularityStats
from k41_scaling import K41ScalingBias
from renewal_kernel import RenewalEventKernel
from leray_hopf import LerayHopfProjector


class SRSMAttention(nn.Module):
    """
    SRSM attention mechanism with regularity-based sparse attention.
    
    This module combines:
    1. Regularity monitoring: Detects turbulence and computes Q, τ
    2. Standard QKV projections and scaled dot-product
    3. K41 positional bias: Power-law distance encoding
    4. Renewal kernel: Sparse O(kN) attention mask
    5. Leray-Hopf projection: Energy inequality enforcement
    
    The forward pass follows this pipeline:
    hidden_states -> RegularityMonitor -> Q/K/V -> scores + K41 bias
    -> Renewal mask -> softmax -> Leray-Hopf -> dropout -> output
    """
    
    def __init__(
        self,
        d_model: int,
        n_heads: int,
        regularity: RegularityMonitor,
        k41: K41ScalingBias,
        renewal: RenewalEventKernel,
        projector: LerayHopfProjector,
        dropout: float = 0.1,
        normalization: str = "softmax",
    ):
        """
        Initialize SRSM attention.

        Args:
            d_model: Model dimension
            n_heads: Number of attention heads
            regularity: RegularityMonitor instance
            k41: K41ScalingBias instance
            renewal: RenewalEventKernel instance
            projector: LerayHopfProjector instance
            dropout: Dropout probability
            normalization: "softmax" (default - unchanged production
                behavior) or "shifted_l1" (mask-aware, softmax-free
                normalization used only by the Step B-SF controlled A/B
                experiment - see attention_normalization_diagnostics
                below and 10_reports/SOFTMAXFREE_AB_REPORT.md). Changing
                this is the ONLY architectural difference the Step B-SF
                trial introduces; every other component is untouched.

        Raises:
            ValueError: If d_model is not divisible by n_heads
        """
        super().__init__()
        if d_model % n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads")
        if normalization not in ("softmax", "shifted_l1"):
            raise ValueError(f"normalization must be 'softmax' or 'shifted_l1', got {normalization!r}")
        self.normalization = normalization
        
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_head = self.d_model // self.n_heads
        
        # SRSM components
        self.regularity = regularity
        self.k41 = k41
        self.renewal = renewal
        self.projector = projector
        
        # Standard attention projections
        self.q_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.k_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.v_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.o_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        
        self.attn_dropout = nn.Dropout(dropout)
        
        # Debug information (stored for analysis)
        self.last_regularity_scores = None
        self.last_turbulence_gates = None
        self.last_event_info = None
        self.last_complexity = None
        self.last_attention_diagnostics = None
    
    def _qkv(
        self,
        hidden_states: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Project hidden states to Q, K, V and reshape for multi-head attention.
        
        Args:
            hidden_states: Input tensor [B, T, D]
        
        Returns:
            Tuple of (Q, K, V) each [B, H, T, d_head]
        
        Raises:
            ValueError: If hidden_states shape is incorrect
        """
        if hidden_states.ndim != 3:
            raise ValueError("hidden_states must be [B, T, D]")
        
        B, T, D = hidden_states.shape
        if D != self.d_model:
            raise ValueError(f"Expected d_model={self.d_model}, got {D}")
        
        # Project to Q, K, V
        q = self.q_proj(hidden_states)  # [B, T, D]
        k = self.k_proj(hidden_states)
        v = self.v_proj(hidden_states)
        
        # Reshape to multi-head format
        q = q.view(B, T, self.n_heads, self.d_head).transpose(1, 2)  # [B, H, T, d_head]
        k = k.view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        v = v.view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        
        return q, k, v
    
    def _scores(self, q: torch.Tensor, k: torch.Tensor) -> torch.Tensor:
        """
        Compute scaled dot-product attention scores.
        
        Args:
            q: Query tensor [B, H, T, d_head]
            k: Key tensor [B, H, T, d_head]
        
        Returns:
            Attention scores [B, H, T, T]
        """
        if q.ndim != 4 or k.ndim != 4:
            raise ValueError("q and k must be [B, H, T, d_head]")
        
        # Scaled dot-product
        scale = self.d_head ** -0.5
        scores = torch.matmul(q, k.transpose(-2, -1)) * scale  # [B, H, T, T]
        
        return scores
    
    def _apply_k41(self, scores: torch.Tensor) -> torch.Tensor:
        """
        Apply K41 positional bias to scores.
        
        Args:
            scores: Attention scores [B, H, T, T]
        
        Returns:
            Biased scores [B, H, T, T]
        """
        return self.k41(scores)
    
    def _apply_renewal(
        self,
        scores: torch.Tensor,
        is_laminar: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, dict, dict]:
        """
        Apply renewal event mask for sparse O(kN) attention.

        Args:
            scores: Attention scores [B, H, T, T]
            is_laminar: Laminar regime mask [B, T]

        Returns:
            Tuple of:
                - Masked scores [B, H, T, T]
                - mask: Boolean attention mask [B, 1, T, T] (True = allowed).
                  Returned so the caller can also pass it to the Leray-Hopf
                  projector - see _apply_leray_hopf.
                - Event info dictionary
                - Complexity reduction dictionary
        """
        B, H, T, _ = scores.shape

        # Generate sparse mask
        mask, info = self.renewal(is_laminar)  # mask: [B, 1, T, T]

        # Apply mask: False -> -inf
        neg_inf = torch.finfo(scores.dtype).min
        masked = scores.masked_fill(~mask, neg_inf)

        # Estimate complexity reduction
        complexity = self.renewal.estimate_complexity_reduction(mask)

        return masked, mask, info, complexity
    
    def _normalize_attention(self, scores: torch.Tensor, allowed_mask: torch.Tensor) -> torch.Tensor:
        """
        Convert masked attention scores into attention probabilities.

        Dispatches on self.normalization. `allowed_mask` uses the same
        semantics as the renewal mask returned by _apply_renewal: True =
        attention to that key position is allowed. Always includes the
        diagonal (renewal_kernel.py's RenewalEventKernel.create_event_mask_vectorized
        already ORs in `eye`, so self-attention is guaranteed allowed here
        too - no need to redo it).

        Args:
            scores: Attention scores [B, H, T, T], already masked-filled at
                disallowed positions by _apply_renewal (softmax mode reads
                this directly; shifted_l1 mode also works correctly on it -
                see docstring below).
            allowed_mask: Boolean mask [B, 1, T, T], True = allowed.

        Returns:
            Attention probabilities [B, H, T, T].
        """
        if self.normalization == "softmax":
            probs = torch.softmax(scores, dim=-1)
            with torch.no_grad():
                self.last_attention_diagnostics = self._compute_diagnostics(probs, allowed_mask, fallback_mask=None)
            return probs
        return self._shifted_l1_normalize(scores, allowed_mask)

    def _shifted_l1_normalize(self, scores: torch.Tensor, allowed_mask: torch.Tensor) -> torch.Tensor:
        """
        Mask-aware shifted-L1 normalization (softmax-free).

        For each row: shift allowed scores by the row's minimum ALLOWED
        score so every allowed entry is >= 0, clamp to >=0 (a no-op after
        the shift except for float rounding), zero out disallowed entries,
        then L1-normalize. Rows with (near-)zero total mass after shifting
        (all allowed scores equal, so shifted==0 everywhere) fall back to a
        uniform distribution over allowed positions rather than dividing by
        ~0. This never touches a disallowed position: it is masked to 0.0
        both before and after normalization, and the fallback (uniform) is
        also restricted to allowed positions only, so causality established
        by the Bootstrap Step B0 fix is preserved by construction (verified
        empirically too - see test_srsm_causality.py results for this mode).
        """
        scores_for_min = scores.masked_fill(~allowed_mask, float("inf"))
        min_allowed = scores_for_min.min(dim=-1, keepdim=True).values
        min_allowed = torch.where(
            torch.isfinite(min_allowed), min_allowed, torch.zeros_like(min_allowed)
        )

        shifted = scores - min_allowed
        shifted = shifted.masked_fill(~allowed_mask, 0.0)
        shifted = torch.clamp(shifted, min=0.0)

        denom = shifted.sum(dim=-1, keepdim=True)

        mask_f = allowed_mask.to(dtype=shifted.dtype)
        allowed_count = mask_f.sum(dim=-1, keepdim=True)
        uniform = mask_f / torch.clamp(allowed_count, min=1.0)

        eps = max(torch.finfo(shifted.dtype).eps, 1e-6)
        fallback_mask = denom <= eps
        normalized = shifted / (denom + eps)

        attn_probs = torch.where(fallback_mask, uniform, normalized)

        with torch.no_grad():
            self.last_attention_diagnostics = self._compute_diagnostics(attn_probs, allowed_mask, fallback_mask)
        return attn_probs

    def _compute_diagnostics(self, attn_probs: torch.Tensor, allowed_mask: torch.Tensor, fallback_mask) -> dict:
        """Attention diagnostics for the Step B-SF A/B comparison. Never used for any pass/fail gate."""
        eps = 1e-12
        p = attn_probs.clamp(min=0.0)
        entropy = -(p * (p + eps).log()).sum(dim=-1)  # [B, H, T]
        max_prob = p.max(dim=-1).values  # [B, H, T]
        allowed_count = allowed_mask.to(dtype=p.dtype).sum(dim=-1)  # [B, 1, T] -> broadcast
        row_sum = p.sum(dim=-1)
        nan_count = int(torch.isnan(attn_probs).sum().item())
        inf_count = int(torch.isinf(attn_probs).sum().item())
        zero_row_count = int((row_sum < 1e-9).sum().item())
        masked_leak = float(p.masked_select(~allowed_mask.expand_as(p)).abs().sum().item()) if (~allowed_mask).any() else 0.0
        return {
            "attention_max_probability_mean": float(max_prob.mean().item()),
            "attention_entropy_mean": float(entropy.mean().item()),
            "fallback_rate": float(fallback_mask.float().mean().item()) if fallback_mask is not None else 0.0,
            "allowed_count_mean": float(allowed_count.float().mean().item()),
            "row_sum_mean": float(row_sum.mean().item()),
            "nan_count": nan_count,
            "inf_count": inf_count,
            "zero_probability_row_count": zero_row_count,
            "masked_position_probability_leak": masked_leak,
        }

    def _apply_leray_hopf(self, attn_probs: torch.Tensor, valid_mask: torch.Tensor) -> torch.Tensor:
        """
        Apply Leray-Hopf projection to attention probabilities.

        Args:
            attn_probs: Attention probabilities [B, H, T, T]
            valid_mask: Boolean renewal/causal mask [B, 1, T, T] (True =
                allowed). Passed through so redistributed excess mass never
                lands on a disallowed (e.g. future) position - see
                LerayHopfProjector.forward docstring and the Bootstrap
                Step B0 causality audit.

        Returns:
            Projected probabilities [B, H, T, T]
        """
        return self.projector(attn_probs, valid_mask=valid_mask)
    
    def _stash_debug_info(self, q_scores, tau, event_info, complexity):
        """Store debug information for analysis."""
        self.last_regularity_scores = q_scores.detach()
        self.last_turbulence_gates = tau.detach()
        self.last_event_info = event_info
        self.last_complexity = complexity
    
    def forward(
        self,
        hidden_states: torch.Tensor
    ) -> Tuple[torch.Tensor, Optional[RegularityStats]]:
        """
        SRSM attention forward pass.
        
        Pipeline:
        1. Regularity monitoring -> Q(i), τ(i), is_laminar
        2. QKV projections -> scaled dot-product scores
        3. Add K41 positional bias
        4. Apply renewal mask (O(kN) sparsification)
        5. Softmax -> attention probabilities
        6. Leray-Hopf projection (energy inequality)
        7. Dropout -> weighted sum of values -> output projection
        
        Args:
            hidden_states: Input tensor [B, T, D]
        
        Returns:
            Tuple of:
                - Output tensor [B, T, D]
                - RegularityStats object (optional)
        """
        B, T, D = hidden_states.shape
        
        # Step 1: Regularity monitoring
        q_scores, is_laminar, reg_stats = self.regularity(hidden_states)
        tau = self.regularity.compute_tau(q_scores)
        
        # Step 2: QKV and attention scores
        q, k, v = self._qkv(hidden_states)  # [B, H, T, d_head]
        scores = self._scores(q, k)  # [B, H, T, T]
        
        # Step 3: K41 positional bias
        scores = self._apply_k41(scores)
        
        # Step 4: Renewal mask (O(kN) sparsity)
        scores, renewal_mask, event_info, complexity = self._apply_renewal(scores, is_laminar)

        # Step 5: Normalize (softmax, or mask-aware shifted-L1 for the
        # Step B-SF controlled A/B experiment - see self.normalization)
        attn_probs = self._normalize_attention(scores, renewal_mask)  # [B, H, T, T]

        # Step 6: Leray-Hopf projection
        attn_probs = self._apply_leray_hopf(attn_probs, renewal_mask)
        
        # Step 7: Dropout and weighted sum
        attn_probs = self.attn_dropout(attn_probs)
        
        # Weighted sum of values
        attn_out = torch.matmul(attn_probs, v)  # [B, H, T, d_head]
        
        # Merge heads
        attn_out = attn_out.transpose(1, 2).contiguous()  # [B, T, H, d_head]
        attn_out = attn_out.view(B, T, D)  # [B, T, D]
        
        # Output projection
        output = self.o_proj(attn_out)
        
        # Store debug info
        self._stash_debug_info(q_scores, tau, event_info, complexity)
        
        return output, reg_stats


if __name__ == "__main__":
    # Example usage
    from config import SRSMConfig
    
    config = SRSMConfig()
    
    # Initialize components
    regularity = RegularityMonitor(
        d_model=config.d_model,
        eps_star=config.eps_star,
        sigma_q=config.sigma_q,
    )
    k41 = K41ScalingBias(alpha=config.k41_alpha)
    renewal = RenewalEventKernel(k=config.renewal_k)
    projector = LerayHopfProjector(eta=config.leray_eta)
    
    # Initialize attention
    attention = SRSMAttention(
        d_model=config.d_model,
        n_heads=config.n_heads,
        regularity=regularity,
        k41=k41,
        renewal=renewal,
        projector=projector,
        dropout=config.dropout,
    )
    
    # Forward pass
    hidden_states = torch.randn(2, 32, config.d_model)
    output, stats = attention(hidden_states)
    
    print(f"Input shape: {hidden_states.shape}")
    print(f"Output shape: {output.shape}")
    print(f"Regularity stats: {stats}")
    print(f"L_eff/N: {attention.last_complexity['L_eff_over_N']:.3f}")
