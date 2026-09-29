#!/usr/bin/env python3
"""DOE-3R Factor A, level A3: TRANSFORMER_CONTROL attention module.

A standard multi-head causal softmax attention block, restricted to a
FIXED backward window of exactly `window_size` positions (self +
preceding window_size-1), so its effective receptive field at the
readout position is identical in SIZE to SRSM's renewal_k window
(renewal_kernel.py's create_event_mask_vectorized: for query i, allow
self plus the last k events <= i; when is_laminar is saturated to 100%
True - the default eps_star=0.05 regime confirmed by D058/DOE-0 - every
position is an event, so the SRSM window collapses to exactly
[i-k+1, i], k positions total including self. This module reproduces
that exact window shape with plain softmax attention and none of
SRSM's regularity/K41/Leray-Hopf machinery, per D068's Factor A3
definition).

Matches SRSMBlock's required attention interface exactly:
    forward(hidden_states: [B,T,D]) -> (output: [B,T,D], reg_stats)
reg_stats is always None here - block.py never inspects it beyond
passing it through (verified by direct read of block.py forward).
"""
import torch
import torch.nn as nn


class FixedWindowCausalAttention(nn.Module):
    """Vanilla causal multi-head attention, windowed to `window_size`
    positions (self + preceding window_size-1). No K41 bias, no
    Leray-Hopf projection, no regularity/renewal gating."""

    def __init__(self, d_model: int, n_heads: int, window_size: int, dropout: float = 0.1):
        super().__init__()
        if d_model % n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads")
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_head = self.d_model // self.n_heads
        self.window_size = int(window_size)

        self.q_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.k_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.v_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.o_proj = nn.Linear(self.d_model, self.d_model, bias=False)
        self.attn_dropout = nn.Dropout(dropout)

        self._mask_cache_T = None
        self._mask_cache = None

    def _window_mask(self, T: int, device) -> torch.Tensor:
        """[1, 1, T, T] bool mask, True = allowed. allowed(i,j) iff
        max(0, i-window_size+1) <= j <= i (causal + fixed window)."""
        if self._mask_cache_T == T and self._mask_cache is not None and self._mask_cache.device == device:
            return self._mask_cache
        idx = torch.arange(T, device=device)
        i = idx.view(T, 1)
        j = idx.view(1, T)
        causal = j <= i
        windowed = j > (i - self.window_size)
        mask = (causal & windowed).view(1, 1, T, T)
        self._mask_cache_T = T
        self._mask_cache = mask
        return mask

    def forward(self, hidden_states: torch.Tensor):
        B, T, D = hidden_states.shape
        if D != self.d_model:
            raise ValueError(f"Expected d_model={self.d_model}, got {D}")

        q = self.q_proj(hidden_states).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        k = self.k_proj(hidden_states).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        v = self.v_proj(hidden_states).view(B, T, self.n_heads, self.d_head).transpose(1, 2)

        scale = self.d_head ** -0.5
        scores = torch.matmul(q, k.transpose(-2, -1)) * scale  # [B,H,T,T]

        mask = self._window_mask(T, hidden_states.device)  # [1,1,T,T]
        neg_inf = torch.finfo(scores.dtype).min
        scores = scores.masked_fill(~mask, neg_inf)

        attn_probs = torch.softmax(scores, dim=-1)
        attn_probs = self.attn_dropout(attn_probs)

        attn_out = torch.matmul(attn_probs, v)  # [B,H,T,d_head]
        attn_out = attn_out.transpose(1, 2).contiguous().view(B, T, D)
        output = self.o_proj(attn_out)
        return output, None


def _self_test():
    torch.manual_seed(0)
    d_model, n_heads, window = 16, 4, 5
    attn = FixedWindowCausalAttention(d_model, n_heads, window)
    attn.eval()
    T = 12
    x = torch.randn(1, T, d_model)

    # Causality: output at position i must be unchanged when future
    # positions (>i) are perturbed.
    i = 6
    x2 = x.clone()
    x2[:, i + 1:, :] += 100.0
    with torch.no_grad():
        out1, _ = attn(x)
        out2, _ = attn(x2)
    assert torch.allclose(out1[:, :i + 1], out2[:, :i + 1], atol=1e-5), "CAUSALITY VIOLATION"

    # Window size: mask row i should have exactly min(i+1, window) True entries.
    mask = attn._window_mask(T, x.device)[0, 0]
    for pos in range(T):
        expected = min(pos + 1, window)
        actual = int(mask[pos].sum().item())
        assert actual == expected, f"WINDOW SIZE MISMATCH at i={pos}: expected {expected}, got {actual}"
        lo = max(0, pos - window + 1)
        allowed_idx = mask[pos].nonzero(as_tuple=True)[0].tolist()
        assert allowed_idx == list(range(lo, pos + 1)), f"WINDOW CONTENT MISMATCH at i={pos}: {allowed_idx}"

    print("FixedWindowCausalAttention self-test PASSED: causality + exact window match verified")


if __name__ == "__main__":
    _self_test()
