#!/usr/bin/env python3
"""PC-SHIFT1 variants (GEN4/L1_DEV_CARD.md): TG with a causal one-token shift in every attention layer.
  mode "q":   q_t = q_t^base + W_prev . x_{t-1}                (the shift reaches the query only)
  mode "qkv": q, k, v computed from x_t + W_prev . x_{t-1}       (the shift reaches query, key and value)
x is the attention input (already LayerNorm-ed by the block) and x_{-1} = 0. W_prev is a bias-free Linear(d, d) set to 0
after the TG model and the aux head are built, so the start equals TG. Installed on module instances; GEN3/mt_subj.py unchanged."""
from __future__ import annotations

import math
import types

import torch
import torch.nn as nn


def _attend(self, q, k, v, B, L, D):
    i = torch.arange(L)
    m = i[None, :] <= i[:, None]
    if self.window:
        m = m & (i[None, :] > i[:, None] - self.window)
    s = (q @ k.transpose(-1, -2)) / math.sqrt(self.dh)
    a = s.masked_fill(~m, float("-inf")).softmax(-1)
    return self.o((a @ v).transpose(1, 2).reshape(B, L, D)), None


def fwd_shift_q(self, x):
    """mt_subj.Softmax.forward with the shift added to q (same equations otherwise)."""
    B, L, D = x.shape
    q, k, v = self.qkv(x).view(B, L, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
    prev = torch.cat([torch.zeros_like(x[:, :1]), x[:, :-1]], 1)
    q = q + self.shift(prev).view(B, L, self.h, self.dh).transpose(1, 2)
    return _attend(self, q, k, v, B, L, D)


def fwd_shift_qkv(self, x):
    """mt_subj.Softmax.forward with q, k, v computed from x_t + W_prev x_{t-1}."""
    B, L, D = x.shape
    prev = torch.cat([torch.zeros_like(x[:, :1]), x[:, :-1]], 1)
    q, k, v = self.qkv(x + self.shift(prev)).view(B, L, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
    return _attend(self, q, k, v, B, L, D)


FWD = {"q": fwd_shift_q, "qkv": fwd_shift_qkv}


def install_shift(model, mode="q"):
    """Adds a zero-initialised W_prev to each TG attention layer and switches its forward. Call after the aux head is built."""
    for b in model.blocks:
        att = b.attn
        att.shift = nn.Linear(att.h * att.dh, att.h * att.dh, bias=False)
        nn.init.zeros_(att.shift.weight)
        att.forward = types.MethodType(FWD[mode], att)
    return model
