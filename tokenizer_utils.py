"""
SRSM v2.0 Tokenizer Utilities Module

Wrapper for tokenizer operations.
"""

class SimpleTokenizer:
    """Simple character-level tokenizer for testing."""
    
    def __init__(self, vocab):
        self.vocab = vocab
        self.char_to_idx = {ch: i for i, ch in enumerate(vocab)}
        self.idx_to_char = {i: ch for i, ch in enumerate(vocab)}
    
    def encode(self, text):
        """Encode text to token IDs."""
        return [self.char_to_idx.get(ch, 0) for ch in text]
    
    def decode(self, token_ids):
        """Decode token IDs to text."""
        return ''.join([self.idx_to_char.get(idx, '') for idx in token_ids])
    
    @property
    def vocab_size(self):
        return len(self.vocab)


def create_char_tokenizer(texts):
    """Create character-level tokenizer from texts."""
    vocab = sorted(set(''.join(texts)))
    return SimpleTokenizer(vocab)


if __name__ == "__main__":
    print("Tokenizer utilities module loaded successfully")
