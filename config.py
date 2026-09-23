"""
SRSM v2.0 Configuration Module

This module defines the configuration class for the SRSM (Semantic Renewal Sequential Model),
a Transformer alternative with O(N) or O(kN) complexity.

Key Features:
- Model architecture parameters (d_model, n_layers, n_heads, etc.)
- SRSM-specific hyperparameters (renewal_k, k41_alpha, leray_eta)
- Regularity monitoring weights
- Configuration validation and serialization
"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict
import json


@dataclass
class SRSMConfig:
    """
    Configuration class for SRSM 2.0 model.
    
    Attributes:
        d_model: Model dimension (embedding size)
        n_layers: Number of transformer-like layers
        n_heads: Number of attention heads
        d_ff: Feed-forward network dimension
        dropout: Dropout probability
        
        eps_star: Regularity threshold (ε*)
        sigma_q: Noise parameter for Q monitoring
        renewal_k: Number of recent semantic events to attend to
        k41_alpha: Kolmogorov K41 scaling exponent (default: 5/3)
        leray_eta: Leray-Hopf projection strength
        
        w_geom_init: Initial weight for geometric regularity
        w_freq_init: Initial weight for frequency regularity
        
        seed: Random seed for reproducibility
        version: Model version string
    """
    
    # Model architecture
    d_model: int = 768
    n_layers: int = 12
    n_heads: int = 12
    d_ff: int = 3072
    dropout: float = 0.1

    # SRSM-specific hyperparameters
    eps_star: float = 0.05
    sigma_q: float = 0.01
    renewal_k: int = 32
    k41_alpha: float = 5.0 / 3.0
    leray_eta: float = 0.05

    # Regularity monitoring weights
    w_geom_init: float = 1.0
    w_freq_init: float = 1.0

    # Reproducibility
    seed: int = 1337
    version: str = "2.0.0"

    def __post_init__(self):
        """Validate configuration parameters."""
        # Model architecture validation
        if self.d_model <= 0:
            raise ValueError("d_model must be > 0")
        if self.n_layers <= 0:
            raise ValueError("n_layers must be > 0")
        if self.n_heads <= 0:
            raise ValueError("n_heads must be > 0")
        if self.d_model % self.n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads")
        if self.d_ff <= 0:
            raise ValueError("d_ff must be > 0")
        if not (0.0 <= self.dropout < 1.0):
            raise ValueError("dropout must be in [0, 1)")
        
        # SRSM hyperparameters validation
        if self.eps_star <= 0.0:
            raise ValueError("eps_star must be > 0")
        if self.sigma_q <= 0.0:
            raise ValueError("sigma_q must be > 0")
        if self.renewal_k <= 0:
            raise ValueError("renewal_k must be > 0")
        if self.k41_alpha <= 0.0:
            raise ValueError("k41_alpha must be > 0")
        if self.leray_eta < 0.0:
            raise ValueError("leray_eta must be >= 0")

    def to_dict(self) -> Dict:
        """
        Convert configuration to dictionary.
        
        Returns:
            Dictionary representation of the configuration
        """
        return asdict(self)

    def save_pretrained(self, out_dir: str | Path) -> None:
        """
        Save configuration to a directory.
        
        Args:
            out_dir: Output directory path
        """
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        config_path = out / "srsm_config.json"
        config_path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    @staticmethod
    def from_pretrained(path: str | Path) -> "SRSMConfig":
        """
        Load configuration from a file or directory.
        
        Args:
            path: Path to configuration file or directory containing it
            
        Returns:
            SRSMConfig instance
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
        """
        p = Path(path)
        if p.is_dir():
            p = p / "srsm_config.json"
        if not p.exists():
            raise FileNotFoundError(f"Configuration file not found: {p}")
        
        config_dict = json.loads(p.read_text(encoding="utf-8"))
        return SRSMConfig(**config_dict)
    
    def get_head_dim(self) -> int:
        """Get the dimension of each attention head."""
        return self.d_model // self.n_heads
    
    def __repr__(self) -> str:
        """String representation of the configuration."""
        return (
            f"SRSMConfig(d_model={self.d_model}, n_layers={self.n_layers}, "
            f"n_heads={self.n_heads}, renewal_k={self.renewal_k}, "
            f"version={self.version})"
        )


if __name__ == "__main__":
    # Example usage
    config = SRSMConfig()
    print(config)
    print(f"\nHead dimension: {config.get_head_dim()}")
    
    # Save and load
    config.save_pretrained("/tmp/srsm_test")
    loaded_config = SRSMConfig.from_pretrained("/tmp/srsm_test")
    print(f"\nLoaded config: {loaded_config}")
