"""
SRSM v2.0 Inference Module

Utilities for model inference and evaluation.
"""

import torch
import torch.nn as nn


@torch.no_grad()
def generate_greedy(model: nn.Module, input_ids: torch.Tensor, max_new_tokens: int, device: str = "cuda"):
    """
    Generate text using greedy decoding.
    
    Args:
        model: SRSM language model
        input_ids: Initial tokens [B, T]
        max_new_tokens: Number of tokens to generate
        device: Device to use
    
    Returns:
        Generated token IDs [B, T + max_new_tokens]
    """
    model.eval()
    generated = input_ids.to(device)
    
    for _ in range(max_new_tokens):
        # Get predictions
        outputs = model(generated)
        logits = outputs['logits']
        
        # Get next token (greedy)
        next_token = logits[:, -1, :].argmax(dim=-1, keepdim=True)
        
        # Append to sequence
        generated = torch.cat([generated, next_token], dim=1)
    
    return generated


@torch.no_grad()
def compute_loss_on_dataset(model: nn.Module, dataloader, max_batches: int = None, device: str = "cuda"):
    """Compute average loss on a dataset."""
    model.eval()
    total_loss = 0
    num_batches = 0
    
    for batch in dataloader:
        if max_batches and num_batches >= max_batches:
            break
        
        input_ids = batch['input_ids'].to(device)
        labels = batch['labels'].to(device)
        
        outputs = model(input_ids, labels=labels)
        total_loss += outputs['loss'].item()
        num_batches += 1
    
    return total_loss / num_batches if num_batches > 0 else float('inf')


if __name__ == "__main__":
    print("Inference module loaded successfully")
