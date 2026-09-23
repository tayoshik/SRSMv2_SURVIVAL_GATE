"""
SRSM v2.0 Optimizer Module

Optimizer configuration for SRSM models.
"""

import torch
import torch.nn as nn
from typing import List


def configure_optimizers(model: nn.Module, learning_rate: float, weight_decay: float, betas: tuple):
    """
    Configure AdamW optimizer with weight decay.
    
    Separate parameters into decay/no-decay groups.
    """
    # Parameters that should have weight decay
    decay_params = []
    # Parameters that should NOT have weight decay
    nodecay_params = []
    
    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        
        # No weight decay for biases and layer norms
        if 'bias' in name or 'ln' in name or 'norm' in name:
            nodecay_params.append(param)
        else:
            decay_params.append(param)
    
    optim_groups = [
        {'params': decay_params, 'weight_decay': weight_decay},
        {'params': nodecay_params, 'weight_decay': 0.0},
    ]
    
    optimizer = torch.optim.AdamW(optim_groups, lr=learning_rate, betas=betas)
    
    return optimizer


if __name__ == "__main__":
    print("Optimizer module loaded successfully")
