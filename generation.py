"""
SRSM v2.0 Text Generation Module

Advanced text generation strategies.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


@torch.no_grad()
def generate_with_sampling(
    model: nn.Module,
    input_ids: torch.Tensor,
    max_new_tokens: int,
    temperature: float = 1.0,
    top_k: int = None,
    top_p: float = None,
    device: str = "cuda"
):
    """
    Generate text with sampling strategies.
    
    Args:
        model: SRSM language model
        input_ids: Initial tokens [1, T]
        max_new_tokens: Number of tokens to generate
        temperature: Sampling temperature
        top_k: Top-k sampling
        top_p: Nucleus (top-p) sampling
        device: Device to use
    
    Returns:
        Generated tokens [1, T + max_new_tokens]
    """
    model.eval()
    generated = input_ids.to(device)
    
    for _ in range(max_new_tokens):
        outputs = model(generated)
        logits = outputs['logits'][:, -1, :] / temperature
        
        # Apply top-k filtering
        if top_k is not None:
            indices_to_remove = logits < torch.topk(logits, top_k)[0][..., -1, None]
            logits[indices_to_remove] = float('-inf')
        
        # Apply top-p (nucleus) filtering
        if top_p is not None:
            sorted_logits, sorted_indices = torch.sort(logits, descending=True)
            cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
            
            sorted_indices_to_remove = cumulative_probs > top_p
            sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
            sorted_indices_to_remove[..., 0] = 0
            
            indices_to_remove = sorted_indices_to_remove.scatter(1, sorted_indices, sorted_indices_to_remove)
            logits[indices_to_remove] = float('-inf')
        
        # Sample
        probs = F.softmax(logits, dim=-1)
        next_token = torch.multinomial(probs, num_samples=1)
        
        generated = torch.cat([generated, next_token], dim=1)
    
    return generated


if __name__ == "__main__":
    print("Generation module loaded successfully")
