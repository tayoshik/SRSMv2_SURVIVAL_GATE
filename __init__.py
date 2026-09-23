"""
SRSM v2.0 - Semantic Renewal Sequential Model

A Transformer alternative with O(kN) complexity and regularity guarantees.

Key Features:
- O(kN) complexity via Renewal Event Kernel
- Regularity monitoring and turbulence detection
- K41 scaling bias for positional encoding
- Leray-Hopf projection for energy inequality
- Mathematical guarantees on sequence-level stability

Modules:
- config: Model configuration
- model: Main SRSM model and language modeling head
- attention: SRSM attention mechanism
- regularity_monitor: Regularity monitoring
- renewal_kernel: Sparse O(kN) attention mask
- k41_scaling: Kolmogorov K41 positional bias
- leray_hopf: Energy inequality projection
- trainer: Training loop
- inference: Generation and evaluation

Example usage:
    from SRSMv2 import SRSMForLM, SRSMConfig
    
    config = SRSMConfig()
    model = SRSMForLM(config, vocab_size=50257)
    
    # Training
    from SRSMv2 import Trainer, TrainingConfig
    trainer = Trainer(model, train_loader, val_loader, optimizer, scheduler, TrainingConfig())
    trainer.train()
    
    # Inference
    from SRSMv2 import generate_with_sampling
    output = generate_with_sampling(model, input_ids, max_new_tokens=100)
"""

__version__ = "2.0.0"
__author__ = "SRSM Research Team"

# Core model components
from .config import SRSMConfig
from .config_presets import SRSMConfigPresets
from .model import SRSMModel, SRSMForLM

# Attention components
from .attention import SRSMAttention
from .regularity_monitor import RegularityMonitor, RegularityStats
from .renewal_kernel import RenewalEventKernel
from .k41_scaling import K41ScalingBias
from .leray_hopf import LerayHopfProjector

# Training
from .trainer import Trainer
from .training_config import TrainingConfig
from .optimizer import configure_optimizers
from .scheduler import CosineSchedulerWithWarmup

# Inference
from .inference import generate_greedy, compute_loss_on_dataset
from .generation import generate_with_sampling

# Utilities
from .utils import set_seed, count_parameters, get_device
from .metrics import compute_perplexity, compute_accuracy

__all__ = [
    # Config
    "SRSMConfig",
    "SRSMConfigPresets",
    
    # Models
    "SRSMModel",
    "SRSMForLM",
    
    # Components
    "SRSMAttention",
    "RegularityMonitor",
    "RegularityStats",
    "RenewalEventKernel",
    "K41ScalingBias",
    "LerayHopfProjector",
    
    # Training
    "Trainer",
    "TrainingConfig",
    "configure_optimizers",
    "CosineSchedulerWithWarmup",
    
    # Inference
    "generate_greedy",
    "generate_with_sampling",
    "compute_loss_on_dataset",
    
    # Utilities
    "set_seed",
    "count_parameters",
    "get_device",
    "compute_perplexity",
    "compute_accuracy",
]
