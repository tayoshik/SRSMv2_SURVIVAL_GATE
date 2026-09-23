"""
SRSM v2.0 Postprocessing Module

Output postprocessing utilities.
"""

import torch


def decode_tokens(token_ids: torch.Tensor, tokenizer) -> str:
    """Decode token IDs to text."""
    if token_ids.dim() > 1:
        token_ids = token_ids[0]  # Take first sequence if batched
    return tokenizer.decode(token_ids.tolist())


def clean_generated_text(text: str, remove_prompt: bool = True) -> str:
    """Clean generated text."""
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Remove incomplete sentences at the end
    if not text.endswith(('.', '!', '?')):
        last_punct = max(text.rfind('.'), text.rfind('!'), text.rfind('?'))
        if last_punct > 0:
            text = text[:last_punct + 1]
    
    return text.strip()


if __name__ == "__main__":
    print("Postprocessing module loaded successfully")
