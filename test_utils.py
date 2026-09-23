"""
SRSM v2.0 Test Utilities Module

Utilities for testing SRSM components.
"""

import torch


def create_dummy_input(batch_size: int, seq_len: int, vocab_size: int):
    """Create dummy input for testing."""
    return torch.randint(0, vocab_size, (batch_size, seq_len))


def create_dummy_hidden_states(batch_size: int, seq_len: int, d_model: int):
    """Create dummy hidden states for testing."""
    return torch.randn(batch_size, seq_len, d_model)


def assert_output_shape(output: torch.Tensor, expected_shape: tuple):
    """Assert output has expected shape."""
    assert output.shape == expected_shape, f"Expected {expected_shape}, got {output.shape}"


def run_model_test(model, input_ids):
    """Run basic model forward test."""
    try:
        outputs = model(input_ids)
        print("✓ Forward pass successful")
        return True
    except Exception as e:
        print(f"✗ Forward pass failed: {e}")
        return False


if __name__ == "__main__":
    print("Test utilities module loaded successfully")
