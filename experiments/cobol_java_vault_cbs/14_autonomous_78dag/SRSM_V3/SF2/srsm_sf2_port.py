#!/usr/bin/env python3
"""SF2 port variants (GEN4/SF2_PORT_CARD.md; owner permission 2026-11-12 to modify SF2).
The frozen srsm_sf2_attention.py is NOT modified; these subclasses are installed on built SF2 modules by class reassignment,
so every frozen parameter keeps its seeded initial value. Added parameters are created afterwards from a separate generator.

SF2Shift  (condition b): q, k, v are computed from h_t + W_prev h_{t-1} (W_prev zero-initialised; causal one-token shift,
          as L1 PC-SHIFT1). Salience, laminar and the state channel still read the unshifted h (card decision 4).
SF2QSel   (condition a): query-conditioned far selection plus separate normalisation of the selected far keys.
          selector score s(t, j) = sal_j (* laminar_j, frozen) + <U [h_t ; h_{t-1}], V h_j> / sqrt(r);  U zero-init, V ~ N(0, 0.02)
          top-k over far keys by s(t, j); the selected keys get s(t, j) as an additive score bias (frozen: sal_j).
          Separate normalisation (card decision 3): local and selected-far keys are normalised separately (positive and signed
          channels alike) and mixed as (1 - rho) local + rho far, rho = sigmoid(far_gate) (frozen parameter, init -4).
Switches: SF2Shift.shift_on; SF2QSel.qsel_on, SF2QSel.sepnorm_on. With all switches off the forward equals frozen SF2 exactly."""
from __future__ import annotations

import torch
import torch.nn as nn

from srsm_sf2_attention import SF2Attention

R_SEL = 16


def _prev(h):
    p = torch.zeros_like(h)
    p[:, 1:] = h[:, :-1]
    return p


class SF2Shift(SF2Attention):
    shift_on = True

    def forward(self, h):
        B, T, D = h.shape
        lam = q = None
        if self.flags["stream_regularity"]:
            lam, q = self.laminar(h)
        mask, bias, far = self.allowed_mask(h, lam)
        hs = h + self.shift(_prev(h)) if self.shift_on else h
        qh = self.q_proj(hs).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        kh = self.k_proj(hs).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        vh = self.v_proj(hs).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        scores = qh @ kh.transpose(-2, -1) * self.d_head ** -0.5
        if bias is not None:
            scores = scores + bias
        w = self.cap(self.normalize(scores, mask, far), mask)
        out = (self.drop(w) @ vh).transpose(1, 2).contiguous().view(B, T, D)
        out = self.o_proj(out)
        if self.flags["state_channel"]:
            out = out + self.state(h, lam)
        self.last = {"laminar_mean": None if lam is None else float(lam.mean().detach())}
        return out, None


class SF2QSel(SF2Attention):
    qsel_on = True
    sepnorm_on = True

    def allowed_mask(self, h, lam):
        if not self.qsel_on:
            return super().allowed_mask(h, lam)
        B, T, _ = h.shape
        i = torch.arange(T, device=h.device)
        causal = i[None, :] <= i[:, None]
        local = causal & (i[None, :] > i[:, None] - self.window)
        sal = self.salience(h).squeeze(-1)
        if lam is not None:
            sal = sal * lam
        qv = self.sel_u(torch.cat([h, _prev(h)], -1))             # [B, T, r]
        kv = self.sel_v(h)                                         # [B, T, r]
        s = sal[:, None, :] + (qv @ kv.transpose(1, 2)) * R_SEL ** -0.5   # [B, T(query), T(key)]
        far = causal & ~local
        cand = s.masked_fill(~far[None], float("-inf"))
        top = cand.topk(min(self.topk, T), dim=-1).indices
        sel = torch.zeros(B, T, T, dtype=torch.bool, device=h.device).scatter_(-1, top, True) & far[None]
        return (local[None] | sel)[:, None], (s * sel.float())[:, None], sel[:, None]

    def normalize(self, scores, mask, far=None):
        if not self.sepnorm_on or far is None:
            return super().normalize(scores, mask, far)
        rho = torch.sigmoid(self.far_gate)
        loc = mask & ~far

        def part(m):
            s = scores.masked_fill(~m, float("inf"))
            mn = s.min(-1, keepdim=True).values
            pos = (scores - mn).clamp(min=0).masked_fill(~m, 0.0)
            pos = pos / (pos.sum(-1, keepdim=True) + 1e-6)
            raw = scores.masked_fill(~m, 0.0)
            return pos, raw / (raw.abs().sum(-1, keepdim=True) + 1e-6)

        pl, sl = part(loc)
        pf, sf = part(far)
        pos = (1 - rho) * pl + rho * pf
        if not self.flags["signed_dual"]:
            return pos
        signed = (1 - rho) * sl + rho * sf
        m = torch.sigmoid(self.mix)[None, :, None, None]
        return (1 - m) * pos + m * signed


def install(model, cond, seed):
    """cond in {'B', 'a', 'b'}: class reassignment of every SF2Attention block; added parameters after the frozen ones."""
    if cond == "B":
        return model
    g = torch.Generator().manual_seed(1_000_003 * seed + 17)
    for blk in model.blocks:
        att = blk.attn
        assert type(att) is SF2Attention
        d = att.d_model
        if cond == "b":
            att.shift = nn.Linear(d, d, bias=False)
            nn.init.zeros_(att.shift.weight)
            att.__class__ = SF2Shift
        elif cond == "a":
            att.sel_u = nn.Linear(2 * d, R_SEL, bias=False)
            att.sel_v = nn.Linear(d, R_SEL, bias=False)
            nn.init.zeros_(att.sel_u.weight)
            with torch.no_grad():
                att.sel_v.weight.copy_(torch.randn(att.sel_v.weight.shape, generator=g) * 0.02)
            att.__class__ = SF2QSel
        else:
            raise ValueError(cond)
    return model
