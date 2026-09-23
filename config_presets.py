"""
SRSM v2.0 Configuration Presets Module (Modified - v4 - FINAL)

Correctly scaled w_geom and w_freq based on actual observed values:
- Observed: dh2 ≈ 500, tail ≈ 100 (from v2 results)
- Target: Q ≈ 0.02-0.04 < eps_star (0.05)
- Solution: w_geom = 0.00004, w_freq = 0.0001

This version should finally achieve frac_laminar > 0%!

Preset Sizes:
- Tiny: 256 dim, 4 layers (~5M parameters)
- Small: 512 dim, 8 layers (~40M parameters)
- Medium: 768 dim, 12 layers (~120M parameters)
- Large: 1024 dim, 24 layers (~350M parameters)
- XL: 2048 dim, 32 layers (~1.5B parameters)
"""

from config import SRSMConfig


class SRSMConfigPresets:
    """
    Preset configurations for SRSM models of different sizes.
    
    All presets maintain optimal ratios for:
    - d_ff = 4 * d_model
    - n_heads scales with model dimension
    - SRSM-specific hyperparameters correctly scaled to Q < eps_star
    """
    
    @staticmethod
    def tiny() -> SRSMConfig:
        """
        Tiny model configuration.
        
        Suitable for:
        - Quick prototyping
        - Limited compute resources
        - Educational purposes
        
        Returns:
            SRSMConfig for tiny model (~5M parameters)
        """
        return SRSMConfig(
            d_model=256,
            n_layers=4,
            n_heads=4,
            d_ff=1024,
            dropout=0.1,
            # SRSM-specific parameters (FIXED v4 - FINAL)
            eps_star=0.05,           # Original design value
            sigma_q=0.01,
            renewal_k=16,            # Reduced for smaller model
            k41_alpha=5/3,
            leray_eta=0.05,
            w_geom_init=0.00004,     # Correctly scaled: 0.00004 * 500 ≈ 0.02
            w_freq_init=0.0001,      # Correctly scaled: 0.0001 * 100 ≈ 0.01
            seed=1337,
            version="2.0.0",
        )

    @staticmethod
    def small() -> SRSMConfig:
        """
        Small model configuration.
        
        Suitable for:
        - Experimentation
        - Small to medium datasets
        - Single GPU training
        
        Returns:
            SRSMConfig for small model (~40M parameters)
        """
        return SRSMConfig(
            d_model=512,
            n_layers=8,
            n_heads=8,
            d_ff=2048,
            dropout=0.1,
            # SRSM-specific parameters (FIXED v4)
            eps_star=0.05,
            sigma_q=0.01,
            renewal_k=24,
            k41_alpha=5/3,
            leray_eta=0.05,
            w_geom_init=0.00004,
            w_freq_init=0.0001,
            seed=1337,
            version="2.0.0",
        )

    @staticmethod
    def medium() -> SRSMConfig:
        """
        Medium model configuration (default).
        
        Suitable for:
        - Standard benchmarks (WikiText-103, etc.)
        - Multi-GPU training
        - Production use cases
        
        Returns:
            SRSMConfig for medium model (~120M parameters)
        """
        return SRSMConfig(
            d_model=768,
            n_layers=12,
            n_heads=12,
            d_ff=3072,
            dropout=0.1,
            # SRSM-specific parameters (FIXED v4)
            eps_star=0.05,
            sigma_q=0.01,
            renewal_k=32,
            k41_alpha=5/3,
            leray_eta=0.05,
            w_geom_init=0.00004,
            w_freq_init=0.0001,
            seed=1337,
            version="2.0.0",
        )

    @staticmethod
    def large() -> SRSMConfig:
        """
        Large model configuration.
        
        Suitable for:
        - High-capacity requirements
        - Large datasets (Books3, etc.)
        - Distributed training
        
        Returns:
            SRSMConfig for large model (~350M parameters)
        """
        return SRSMConfig(
            d_model=1024,
            n_layers=24,
            n_heads=16,
            d_ff=4096,
            dropout=0.1,
            # SRSM-specific parameters (FIXED v4)
            eps_star=0.05,
            sigma_q=0.01,
            renewal_k=48,
            k41_alpha=5/3,
            leray_eta=0.05,
            w_geom_init=0.00004,
            w_freq_init=0.0001,
            seed=1337,
            version="2.0.0",
        )

    @staticmethod
    def xl() -> SRSMConfig:
        """
        Extra-large model configuration.
        
        Suitable for:
        - Maximum capacity
        - Very large datasets
        - Multi-node distributed training
        
        Note: Requires significant computational resources
        
        Returns:
            SRSMConfig for XL model (~1.5B parameters)
        """
        return SRSMConfig(
            d_model=2048,
            n_layers=32,
            n_heads=32,
            d_ff=8192,
            dropout=0.1,
            # SRSM-specific parameters (FIXED v4)
            eps_star=0.05,
            sigma_q=0.01,
            renewal_k=64,
            k41_alpha=5/3,
            leray_eta=0.05,
            w_geom_init=0.00004,
            w_freq_init=0.0001,
            seed=1337,
            version="2.0.0",
        )
    
    @staticmethod
    def get_all_presets() -> dict:
        """
        Get all available preset configurations.
        
        Returns:
            Dictionary mapping preset names to configurations
        """
        return {
            "tiny": SRSMConfigPresets.tiny(),
            "small": SRSMConfigPresets.small(),
            "medium": SRSMConfigPresets.medium(),
            "large": SRSMConfigPresets.large(),
            "xl": SRSMConfigPresets.xl(),
        }
    
    @staticmethod
    def from_name(name: str) -> SRSMConfig:
        """
        Get a preset configuration by name.
        
        Args:
            name: Preset name ("tiny", "small", "medium", "large", or "xl")
            
        Returns:
            SRSMConfig for the specified preset
            
        Raises:
            ValueError: If preset name is not recognized
        """
        presets = {
            "tiny": SRSMConfigPresets.tiny,
            "small": SRSMConfigPresets.small,
            "medium": SRSMConfigPresets.medium,
            "large": SRSMConfigPresets.large,
            "xl": SRSMConfigPresets.xl,
        }
        
        if name not in presets:
            raise ValueError(
                f"Unknown preset '{name}'. "
                f"Available presets: {list(presets.keys())}"
            )
        
        return presets[name]()


if __name__ == "__main__":
    # Example usage
    print("SRSM Configuration Presets (Modified - v4 - FINAL)\n" + "=" * 50)
    print("Based on empirical observations:")
    print("  dh2 ≈ 500, tail ≈ 100")
    print("  Target: Q ≈ 0.02-0.04 < eps_star (0.05)")
    print("=" * 50)
    
    for name, config in SRSMConfigPresets.get_all_presets().items():
        print(f"\n{name.upper()}:")
        print(f"  d_model: {config.d_model}")
        print(f"  n_layers: {config.n_layers}")
        print(f"  n_heads: {config.n_heads}")
        print(f"  d_ff: {config.d_ff}")
        print(f"  renewal_k: {config.renewal_k}")
        print(f"  eps_star: {config.eps_star}")
        print(f"  w_geom_init: {config.w_geom_init}")
        print(f"  w_freq_init: {config.w_freq_init}")
        
        # Expected Q value based on observed dh2≈500, tail≈100
        expected_q = config.w_geom_init * 500 + config.w_freq_init * 100
        print(f"  Expected Q (dh2≈500, tail≈100): {expected_q:.4f}")
        print(f"  Q vs eps_star: {expected_q:.4f} vs {config.eps_star:.4f}")
        if expected_q < config.eps_star:
            expected_frac = (config.eps_star - expected_q) / config.eps_star * 100
            print(f"  → Should be LAMINAR ✅ (expect ~{expected_frac:.0f}% laminar)")
        else:
            print(f"  → Will be TURBULENT ❌")
        
        # Estimate parameter count
        head_dim = config.d_model // config.n_heads
        params_per_layer = (
            4 * config.d_model * config.d_model +  # Q, K, V, O projections
            2 * config.d_model * config.d_ff +      # FFN
            4 * config.d_model                       # Layer norms
        )
        total_params = params_per_layer * config.n_layers
        print(f"  Est. parameters: ~{total_params / 1e6:.1f}M")
