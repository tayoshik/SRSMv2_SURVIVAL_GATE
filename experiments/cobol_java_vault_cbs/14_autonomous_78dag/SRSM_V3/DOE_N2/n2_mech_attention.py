#!/usr/bin/env python3
"""DOE-N2 mechanism-transplant arms: full causal softmax attention (T_GLOBAL, exactly
FixedWindowCausalAttention with window MAX_LEN+1) plus up to four SRSM-derived mechanisms. Every
mechanism enters through a zero-initialised parameter, so every arm computes exactly T_GLOBAL's
function at initialisation and any difference after training is attributable to the mechanism.

M1 learned semantic salience     scores_ij += s_j,  s_j = <a, h_j>            (a = 0 at init)
   (transplanted as a learned key prior over all causal keys; SF2's top-k restriction is NOT
    transplanted because full attention already sees every key - the information-selection role
    is what is tested)
M2 signed evidence               w = (1 - m) * softmax + m * signed, signed = raw / ||raw||_1 over
                                 allowed keys (can be negative), m per head (m = 0 at init)
M3 dual polarity channels        out += W_p [sum_j w_ij relu(pi_j) v_j || sum_j w_ij relu(-pi_j) v_j],
                                 pi_j = tanh(<c, h_j>)                          (W_p = 0 at init)
M4 gated state memory            out += W_m m_t, m_t = (1 - g_t) m_{t-1} + g_t W_u h_t,
                                 g_t = sigmoid(W_g h_t)                         (W_m = 0 at init)
Chunked linear scan for M4 (no T x T state kernel).
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "11_tools"))
from n29_transformer_control_attention import FixedWindowCausalAttention  # noqa: E402

FLAGS = ("M1", "M2", "M3", "M4")


def design():
    """2^(4-1) Resolution IV half fraction, M4 = M1*M2*M3 (+/-1 coding); arm 0 is T_GLOBAL."""
    arms = []
    for m1 in (0, 1):
        for m2 in (0, 1):
            for m3 in (0, 1):
                m4 = int(((2 * m1 - 1) * (2 * m2 - 1) * (2 * m3 - 1)) > 0)
                arms.append({"M1": m1, "M2": m2, "M3": m3, "M4": m4})
    arms.sort(key=lambda a: (sum(a.values()), tuple(a.values())))
    for a in arms:
        a["arm"] = "TG" + ("".join(f for f in FLAGS if a[f]) and "+" + "+".join(f for f in FLAGS if a[f]) or "")
    return arms


class MechAttention(FixedWindowCausalAttention):
    CHUNK = 64

    def __init__(self, d_model, n_heads, window_size, dropout=0.1, M1=0, M2=0, M3=0, M4=0):
        super().__init__(d_model=d_model, n_heads=n_heads, window_size=window_size, dropout=dropout)
        self.flags = {"M1": M1, "M2": M2, "M3": M3, "M4": M4}
        if M1:
            self.salience = nn.Linear(d_model, 1, bias=False); nn.init.zeros_(self.salience.weight)
        if M2:
            self.mix = nn.Parameter(torch.zeros(n_heads))
        if M3:
            self.polarity = nn.Linear(d_model, 1, bias=False)
            self.pol_out = nn.Linear(2 * d_model, d_model, bias=False); nn.init.zeros_(self.pol_out.weight)
        if M4:
            self.gate = nn.Linear(d_model, 1)
            self.u_proj = nn.Linear(d_model, d_model, bias=False)
            self.m_proj = nn.Linear(d_model, d_model, bias=False); nn.init.zeros_(self.m_proj.weight)

    def state(self, h):
        g = torch.sigmoid(self.gate(h)).squeeze(-1)
        u = self.u_proj(h)
        B, T, D = u.shape
        lk = torch.log1p(-g.clamp(max=1 - 1e-6))
        outs, carry = [], u.new_zeros(B, D)
        for s in range(0, T, self.CHUNK):
            gg, uu, L = g[:, s:s + self.CHUNK], u[:, s:s + self.CHUNK], torch.cumsum(lk[:, s:s + self.CHUNK], 1)
            n = gg.shape[1]
            causal = torch.tril(torch.ones(n, n, dtype=torch.bool, device=h.device))
            W = torch.exp((L[:, :, None] - L[:, None, :]).masked_fill(~causal[None], float("-inf"))) * gg[:, None, :]
            o = torch.einsum("btj,bjd->btd", W, uu) + torch.exp(L)[:, :, None] * carry[:, None]
            outs.append(o); carry = o[:, -1]
        return self.m_proj(torch.cat(outs, 1))

    def forward(self, hidden_states):
        h = hidden_states
        B, T, D = h.shape
        q = self.q_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        k = self.k_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        v = self.v_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        scores = torch.matmul(q, k.transpose(-2, -1)) * self.d_head ** -0.5
        if self.flags["M1"]:
            scores = scores + self.salience(h).squeeze(-1)[:, None, None, :]
        mask = self._window_mask(T, h.device)
        probs = torch.softmax(scores.masked_fill(~mask, torch.finfo(scores.dtype).min), dim=-1)
        if self.flags["M2"]:
            raw = scores.masked_fill(~mask, 0.0)
            signed = raw / (raw.abs().sum(-1, keepdim=True) + 1e-6)
            m = self.mix[None, :, None, None]
            probs = (1 - m) * probs + m * signed
        w = self.attn_dropout(probs)
        out = self.o_proj(torch.matmul(w, v).transpose(1, 2).contiguous().view(B, T, D))
        if self.flags["M3"]:
            pi = torch.tanh(self.polarity(h)).squeeze(-1)[:, None, :, None]
            sup = torch.matmul(w, pi.clamp(min=0) * v).transpose(1, 2).contiguous().view(B, T, D)
            opp = torch.matmul(w, (-pi).clamp(min=0) * v).transpose(1, 2).contiguous().view(B, T, D)
            out = out + self.pol_out(torch.cat([sup, opp], -1))
        if self.flags["M4"]:
            out = out + self.state(h)
        return out, None
