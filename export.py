"""
SRSM v2.0 Model Export Module

Export models for deployment.
"""

import torch
import torch.nn as nn
from pathlib import Path


def export_to_torchscript(model: nn.Module, example_input: torch.Tensor, save_path: str):
    """Export model to TorchScript format."""
    model.eval()
    traced = torch.jit.trace(model, example_input)
    torch.jit.save(traced, save_path)
    print(f"Model exported to TorchScript: {save_path}")


def export_state_dict(model: nn.Module, save_path: str):
    """Export model state dict."""
    torch.save(model.state_dict(), save_path)
    print(f"State dict saved: {save_path}")


if __name__ == "__main__":
    print("Export module loaded successfully")
