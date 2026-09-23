"""
SRSM v2.0 Preprocessing Module

Data preprocessing utilities.
"""

import torch
from typing import List


def tokenize_text(text: str, tokenizer) -> List[int]:
    """Tokenize text using provided tokenizer."""
    return tokenizer.encode(text)


def prepare_dataset(texts: List[str], tokenizer, max_length: int = None):
    """Prepare dataset from list of texts."""
    all_tokens = []
    for text in texts:
        tokens = tokenize_text(text, tokenizer)
        if max_length:
            tokens = tokens[:max_length]
        all_tokens.extend(tokens)
    
    return torch.tensor(all_tokens, dtype=torch.long)


def create_batches(data: torch.Tensor, batch_size: int, block_size: int):
    """Create batches for training."""
    n_batches = len(data) // (batch_size * block_size)
    data = data[:n_batches * batch_size * block_size]
    data = data.view(batch_size, -1)
    
    batches = []
    for i in range(0, data.size(1) - block_size, block_size):
        input_ids = data[:, i:i+block_size]
        labels = data[:, i+1:i+block_size+1]
        batches.append({'input_ids': input_ids, 'labels': labels})
    
    return batches


if __name__ == "__main__":
    print("Preprocessing module loaded successfully")
