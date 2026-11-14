#!/usr/bin/env python3
"""SF2 C1 (GEN4/SF2_C1_CARD.md; owner approval 2026-11-15). Condition (b) of the SF2 port plus one unified softmax over the
allowed set (local window 16 + salience top-16 far keys), with no far gate and no signed channel. Selection, salience bias,
laminar, peak_cap and the state channel are as frozen SF2. srsm_sf2_attention.py and srsm_sf2_port.py are NOT modified;
SF2C1 is installed on built SF2 modules by class reassignment (as srsm_sf2_port.install), so every frozen parameter keeps its
seeded initial value; the shift is added from the same generator draw as condition (b).
far_gate and mix stay in the state dict but receive no gradient (unused).
Switch: SF2C1.unified_on (off -> forward equals SF2Shift exactly). Descriptive oracle hook: SF2C1.force ([B, T] bool or None)
adds 1e9 to the selection score of the forced positions (as h95_diag), used only by the descriptive diagnostics."""
from __future__ import annotations

import torch
import torch.nn as nn

from srsm_sf2_attention import SF2Attention
from srsm_sf2_port import SF2Shift


class SF2C1(SF2Shift):
    unified_on = True
    force = None

    def allowed_mask(self, h, lam):
        if self.force is None:
            return super().allowed_mask(h, lam)
        B, T, _ = h.shape
        i = torch.arange(T, device=h.device)
        causal = i[None, :] <= i[:, None]
        local = causal & (i[None, :] > i[:, None] - self.window)
        sal = self.salience(h).squeeze(-1)
        if lam is not None:
            sal = sal * lam
        far = causal & ~local
        cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
        cand = cand + (self.force[:, None, :] & far[None]).float() * 1e9
        top = cand.topk(min(self.topk, T), dim=-1).indices
        sel = torch.zeros(B, T, T, dtype=torch.bool, device=h.device).scatter_(-1, top, True) & far[None]
        return (local[None] | sel)[:, None], (sal[:, None, None, :] * sel[:, None].float()), sel[:, None]

    def normalize(self, scores, mask, far=None):
        if not self.unified_on:
            return super().normalize(scores, mask, far)
        return torch.softmax(scores.masked_fill(~mask, float("-inf")), dim=-1)


def install(model):
    """Class reassignment of every SF2Attention block; the shift is created and zero-initialised exactly as condition (b)
    (srsm_sf2_port.install), so the initial state equals that of (b) for the same seed."""
    for blk in model.blocks:
        att = blk.attn
        assert type(att) is SF2Attention
        att.shift = nn.Linear(att.d_model, att.d_model, bias=False)
        nn.init.zeros_(att.shift.weight)
        att.__class__ = SF2C1
    return model
