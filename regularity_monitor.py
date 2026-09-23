"""
SRSM v2.0 Regularity Monitor Module

This module implements the regularity monitoring mechanism, which is a key
component of SRSM 2.0. It computes regularity scores Q(i) and turbulence
gates τ(i) to detect and control semantic turbulence in hidden states.

Key Features:
- Geometric regularity: Monitors L2 norm changes in hidden states
- Frequency regularity: Monitors high-frequency components via FFT
- Adaptive gating: Computes sigmoid gates for renewal kernel selection
- Running statistics: Tracks mean and variance of Q scores
"""

from dataclasses import dataclass
from typing import Tuple, Dict
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class RegularityStats:
    """
    Statistics about regularity scores and laminar flow.
    
    Attributes:
        mean_q: Mean regularity score Q(i) across sequence
        mean_tau: Mean turbulence gate τ(i) across sequence
        frac_laminar: Fraction of tokens in laminar regime (Q <= ε*)
    """
    mean_q: float
    mean_tau: float
    frac_laminar: float
    
    def __repr__(self) -> str:
        return (
            f"RegularityStats(Q={self.mean_q:.4f}, "
            f"τ={self.mean_tau:.4f}, "
            f"laminar={self.frac_laminar:.2%})"
        )


class RegularityMonitor(nn.Module):
    """
    Monitors regularity of hidden states and computes turbulence gates.
    
    This module implements the core regularity theory from SRSM 2.0:
    - Computes Q(i) = w_geom * E|Δh|² + w_freq * E_tail
    - Computes τ(i) = σ((Q - ε*) / σ_Q)
    - Identifies laminar (Q ≤ ε*) vs turbulent (Q > ε*) tokens
    
    The weights w_geom and w_freq are learnable parameters, allowing
    the model to adaptively balance geometric and frequency-based
    regularity measures.
    """
    
    def __init__(
        self,
        d_model: int,
        eps_star: float,
        sigma_q: float,
        w_geom_init: float = 1.0,
        w_freq_init: float = 1.0,
    ):
        """
        Initialize regularity monitor.
        
        Args:
            d_model: Model dimension (not directly used, for compatibility)
            eps_star: Regularity threshold ε*
            sigma_q: Noise parameter σ_Q for sigmoid scaling
            w_geom_init: Initial weight for geometric regularity
            w_freq_init: Initial weight for frequency regularity
        """
        super().__init__()
        self.eps_star = float(eps_star)
        self.sigma_q = float(sigma_q)
        
        # Learnable weights for regularity components
        self.w_geom = nn.Parameter(torch.tensor(float(w_geom_init)))
        self.w_freq = nn.Parameter(torch.tensor(float(w_freq_init)))
        
        # Running statistics for monitoring
        self.register_buffer("running_mean_q", torch.zeros(()), persistent=True)
        self.register_buffer("running_var_q", torch.ones(()), persistent=True)
    
    def compute_local_statistics(self, hidden_states: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Compute local statistics from hidden states.
        
        Args:
            hidden_states: Hidden states [B, T, D]
            
        Returns:
            Dictionary containing:
                - dh2: Squared norm of hidden state changes [B, T]
        """
        if hidden_states.ndim != 3:
            raise ValueError("hidden_states must be [B, T, D]")
        
        B, T, D = hidden_states.shape
        
        if T < 2:
            # Cannot compute differences, return zeros
            dh2 = hidden_states.new_zeros(B, T)
        else:
            # Compute differences Δh = h[i+1] - h[i]
            dh = hidden_states[:, 1:, :] - hidden_states[:, :-1, :]
            # Compute squared L2 norm
            dh2 = (dh * dh).mean(dim=-1)  # [B, T-1]
            # Pad to match sequence length
            dh2 = F.pad(dh2, (1, 0), value=0.0)  # [B, T]
        
        return {"dh2": dh2}
    
    def _tail_energy_fft(
        self,
        hidden_states: torch.Tensor,
        tail_frac: float = 0.25
    ) -> torch.Tensor:
        """
        Compute tail energy as a proxy for high-frequency components.
        
        Uses FFT along the sequence dimension to measure high-frequency
        content, which correlates with turbulent behavior.
        
        Args:
            hidden_states: Hidden states [B, T, D]
            tail_frac: Fraction of spectrum considered as "tail" (default: 25%)
            
        Returns:
            Tail energy scores [B, T]
        """
        B, T, D = hidden_states.shape
        
        if T < 4:
            # Too short for meaningful FFT
            return hidden_states.new_zeros(B, T)
        
        # Compute FFT along sequence dimension
        X = torch.fft.rfft(hidden_states, dim=1)  # [B, T', D]
        
        # Compute power spectrum
        power = (X.real**2 + X.imag**2).mean(dim=-1)  # [B, T']
        
        # Extract tail (high-frequency components)
        cut = int(power.shape[1] * (1.0 - tail_frac))
        tail = power[:, cut:].mean(dim=-1, keepdim=True)  # [B, 1]
        
        # Broadcast to sequence length
        return tail.expand(B, T)  # [B, T]
    
    def compute_regularity_scores(self, hidden_states: torch.Tensor) -> torch.Tensor:
        """
        Compute regularity scores Q(i).
        
        Q(i) = w_geom * E|Δh|² + w_freq * E_tail
        
        Args:
            hidden_states: Hidden states [B, T, D]
            
        Returns:
            Regularity scores [B, T]
        """
        # Geometric component: norm of differences
        stats = self.compute_local_statistics(hidden_states)
        dh2 = stats["dh2"]  # [B, T]
        
        # Frequency component: tail energy
        tail = self._tail_energy_fft(hidden_states)  # [B, T]
        
        # Combine with learnable weights
        q = self.w_geom * dh2 + self.w_freq * tail
        
        # Handle numerical issues
        q = torch.nan_to_num(q, nan=0.0, posinf=1e6, neginf=0.0)
        
        return q
    
    def compute_tau(self, q_scores: torch.Tensor) -> torch.Tensor:
        """
        Compute turbulence gates τ(i).
        
        τ(i) = σ((Q - ε*) / σ_Q)
        
        Args:
            q_scores: Regularity scores [B, T]
            
        Returns:
            Turbulence gates in [0, 1] [B, T]
        """
        # Normalized distance from threshold
        z = (q_scores - self.eps_star) / self.sigma_q
        
        # Sigmoid activation
        tau = torch.sigmoid(z)
        
        # Ensure values are in [0, 1]
        return tau.clamp(0.0, 1.0)
    
    def update_running_stats(
        self,
        q_scores: torch.Tensor,
        momentum: float = 0.01
    ) -> None:
        """
        Update running statistics for Q scores.
        
        Args:
            q_scores: Current regularity scores [B, T]
            momentum: Update momentum (default: 0.01)
        """
        with torch.no_grad():
            mean = q_scores.mean()
            var = q_scores.var(unbiased=False)
            
            # Exponential moving average
            self.running_mean_q.mul_(1 - momentum).add_(momentum * mean)
            self.running_var_q.mul_(1 - momentum).add_(momentum * var)
    
    def forward(
        self,
        hidden_states: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, RegularityStats]:
        """
        Forward pass: compute regularity scores, gates, and statistics.
        
        Args:
            hidden_states: Hidden states [B, T, D]
            
        Returns:
            Tuple of:
                - q_scores: Regularity scores [B, T]
                - is_laminar: Boolean mask for laminar tokens [B, T]
                - stats: RegularityStats object
        """
        # Compute regularity scores
        q = self.compute_regularity_scores(hidden_states)  # [B, T]
        
        # Compute turbulence gates
        tau = self.compute_tau(q)  # [B, T]
        
        # Identify laminar regime
        is_laminar = (q <= self.eps_star)  # [B, T] bool
        
        # Update running statistics
        self.update_running_stats(q)
        
        # Compute summary statistics
        mean_q = float(q.mean().detach().cpu())
        mean_tau = float(tau.mean().detach().cpu())
        frac_laminar = float(is_laminar.float().mean().detach().cpu())
        
        stats = RegularityStats(mean_q, mean_tau, frac_laminar)
        
        return q, is_laminar, stats


if __name__ == "__main__":
    # Example usage
    monitor = RegularityMonitor(
        d_model=768,
        eps_star=0.05,
        sigma_q=0.01,
    )
    
    # Simulate hidden states
    hidden_states = torch.randn(2, 10, 768)
    
    # Compute regularity
    q, is_laminar, stats = monitor(hidden_states)
    
    print(f"Q scores shape: {q.shape}")
    print(f"Laminar mask shape: {is_laminar.shape}")
    print(f"Statistics: {stats}")
    print(f"Laminar tokens: {is_laminar.sum().item()} / {is_laminar.numel()}")
