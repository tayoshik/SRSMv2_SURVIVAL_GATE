#!/usr/bin/env python3
"""Generation-2 variants of SF2 v1 (frozen SF2 file not modified).
  SF2SoftmaxDiag  DIAGNOSTIC ONLY (not SoftmaxFree -> can never be an SRSM candidate): the positive channel
                  uses softmax over allowed keys instead of shifted-L1; everything else is SF2.
  SparsemaxSF2    CAND-SF2-005 (H22): the positive channel uses sparsemax over allowed keys (Martins &
                  Astudillo 2016: Euclidean projection onto the simplex; softmax-free, sparse, with a
                  non-degenerate Jacobian on its support); everything else (far gate, signed mix, cap,
                  salience top-k, state, regularity) is SF2.
  v0_init(model)  sets far_gate = 0 and mix = 0 (SF2 v0 initial state) - H16 control.
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "SF2"))
from srsm_sf2_attention import SF2Attention  # noqa: E402


def sparsemax(z, mask):
    """Sparsemax along the last dim, restricted to mask (True = allowed). Rows with no allowed key -> 0."""
    z = z.masked_fill(~mask, float("-inf"))
    zs, _ = torch.sort(z, dim=-1, descending=True)
    finite = torch.isfinite(zs)
    zs0 = torch.where(finite, zs, torch.zeros_like(zs))
    k = torch.arange(1, z.shape[-1] + 1, device=z.device, dtype=z.dtype)
    cs = torch.cumsum(zs0, -1)
    support = finite & (1 + k * zs0 > cs)
    kz = support.sum(-1, keepdim=True).clamp(min=1)
    tau = (torch.gather(cs, -1, kz - 1) - 1) / kz.to(z.dtype)
    out = torch.clamp(torch.where(mask, z, torch.full_like(z, -1e30)) - tau, min=0)
    return out * mask


class _PositiveChannelVariant(SF2Attention):
    def positive(self, scores, mask):
        raise NotImplementedError

    def normalize(self, scores, mask, far=None):
        pos = self.positive(scores, mask)
        scale = None
        if far is not None:
            scale = torch.where(far, torch.sigmoid(self.far_gate), torch.ones((), dtype=scores.dtype))
            pos = pos * scale
        pos = pos / (pos.sum(-1, keepdim=True) + 1e-6)
        if not self.flags["signed_dual"]:
            return pos
        raw = scores.masked_fill(~mask, 0.0)
        if scale is not None:
            raw = raw * scale
        signed = raw / (raw.abs().sum(-1, keepdim=True) + 1e-6)
        m = torch.sigmoid(self.mix)[None, :, None, None]
        return (1 - m) * pos + m * signed


class SF2SoftmaxDiag(_PositiveChannelVariant):
    def positive(self, scores, mask):
        return torch.softmax(scores.masked_fill(~mask, torch.finfo(scores.dtype).min), -1) * mask


class SparsemaxSF2(_PositiveChannelVariant):
    def positive(self, scores, mask):
        return sparsemax(scores, mask.expand_as(scores))


def v0_init(model):
    for b in model.structured.model.blocks:
        b.attention.far_gate.data.fill_(0.0)
        b.attention.mix.data.fill_(0.0)
    return model


GEN2 = {"SF2_SOFTMAX_DIAG": SF2SoftmaxDiag, "CAND_SF2_005": SparsemaxSF2}
