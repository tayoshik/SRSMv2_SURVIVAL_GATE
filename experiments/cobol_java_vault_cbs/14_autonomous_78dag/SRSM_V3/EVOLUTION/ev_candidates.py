#!/usr/bin/env python3
"""Evolution Lab generation-1 candidates. Each is a subclass of the frozen SF2 v1 attention
(`SF2/srsm_sf2_attention.py`, dd5e6bd, not modified). Every new parameter is initialised so that the
candidate computes exactly SF2's function at initialisation (single-cause variants).

CAND-SF2-001  StreamingSF2       same function, O(T*(w+k)) attention, chunked scans for EMA/state
CAND-SF2-002  UncertaintyGateSF2  per-query far-key gate rho_i = sigmoid(b + <w, h_i>)  (b=-4, w=0)
CAND-SF2-003  StateAdmissionSF2   salience_j += beta * ||dm_j|| / mean||dm||  (beta=0)
CAND-SF2-004  PolaritySF2         support/opposition value streams split by pi_j = tanh(<c,h_j>) (out proj 0)
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "SF2"))
from srsm_sf2_attention import SF2Attention  # noqa: E402


# ------------------------------------------------------------------ CAND-SF2-002
class UncertaintyGateSF2(SF2Attention):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.rho_w = nn.Linear(self.d_model, 1, bias=False)
        nn.init.zeros_(self.rho_w.weight)
        self._h = None

    def normalize(self, scores, mask, far=None):
        s = scores.masked_fill(~mask, float("inf"))
        mn = s.min(-1, keepdim=True).values
        pos = (scores - mn).clamp(min=0).masked_fill(~mask, 0.0)
        scale = None
        if far is not None:
            rho = torch.sigmoid(self.far_gate + self.rho_w(self._h).squeeze(-1))       # [B, T] per query
            self.last_rho = rho.detach()
            scale = torch.where(far, rho[:, None, :, None], torch.ones((), dtype=scores.dtype))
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

    def forward(self, h):
        self._h = h
        return super().forward(h)


# ------------------------------------------------------------------ CAND-SF2-003
class StateAdmissionSF2(SF2Attention):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.beta = nn.Parameter(torch.tensor(0.0))

    def state_change(self, h, lam):
        g = torch.sigmoid(self.gate(h)).squeeze(-1)
        if lam is not None:
            g = g * lam
        u = self.u_proj(h)
        logkeep = torch.log1p(-g.clamp(max=1 - 1e-6))
        L = torch.cumsum(logkeep, dim=1)
        T = h.shape[1]
        causal = torch.tril(torch.ones(T, T, dtype=torch.bool, device=h.device))
        W = torch.exp((L[:, :, None] - L[:, None, :]).masked_fill(~causal[None], float("-inf"))) * g[:, None, :]
        m = torch.einsum("btj,bjd->btd", W, u)                     # pre-projection state
        dm = torch.diff(m, dim=1, prepend=torch.zeros_like(m[:, :1])).norm(dim=-1)
        run_mean = torch.cumsum(dm, 1) / torch.arange(1, T + 1, device=h.device, dtype=dm.dtype)  # causal
        return dm / (run_mean + 1e-6)

    def allowed_mask(self, h, lam):
        B, T, _ = h.shape
        i = torch.arange(T, device=h.device)
        causal = i[None, :] <= i[:, None]
        local = causal & (i[None, :] > i[:, None] - self.window)
        sal = self.salience(h).squeeze(-1) + self.beta * self.state_change(h, lam)
        self.last_state_change_weight = float(self.beta.detach())
        if lam is not None:
            sal = sal * lam
        far = causal & ~local
        cand = sal[:, None, :].expand(B, T, T).masked_fill(~far[None], float("-inf"))
        top = cand.topk(min(self.topk, T), dim=-1).indices
        sel = torch.zeros(B, T, T, dtype=torch.bool, device=h.device).scatter_(-1, top, True) & far[None]
        return (local[None] | sel)[:, None], (sal[:, None, None, :] * sel[:, None].float()), sel[:, None]


# ------------------------------------------------------------------ CAND-SF2-004
class PolaritySF2(SF2Attention):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.polarity = nn.Linear(self.d_model, 1, bias=False)
        self.pol_out = nn.Linear(2 * self.d_model, self.d_model, bias=False)
        nn.init.zeros_(self.pol_out.weight)

    def forward(self, h):
        B, T, D = h.shape
        lam = None
        if self.flags["stream_regularity"]:
            lam, _ = self.laminar(h)
        mask, bias, far = self.allowed_mask(h, lam)
        qh = self.q_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        kh = self.k_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        vh = self.v_proj(h).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        scores = qh @ kh.transpose(-2, -1) * self.d_head ** -0.5
        if bias is not None:
            scores = scores + bias
        w = self.drop(self.cap(self.normalize(scores, mask, far), mask))
        out = self.o_proj((w @ vh).transpose(1, 2).contiguous().view(B, T, D))
        pi = torch.tanh(self.polarity(h)).squeeze(-1)[:, None, :, None]   # [B,1,T,1]
        self.last_polarity = pi.detach().squeeze()
        sup = (w @ (pi.clamp(min=0) * vh)).transpose(1, 2).contiguous().view(B, T, D)
        opp = (w @ ((-pi).clamp(min=0) * vh)).transpose(1, 2).contiguous().view(B, T, D)
        out = out + self.pol_out(torch.cat([sup, opp], -1))
        if self.flags["state_channel"]:
            out = out + self.state(h, lam)
        return out, None


# ------------------------------------------------------------------ CAND-SF2-001
class StreamingSF2(SF2Attention):
    """Same function as SF2 (all flags on), computed without T x T tensors.
    EMA / state: chunked linear scans (chunk C). Far selection: running top-k of the query-independent
    salience, merged chunk by chunk. Attention: gather of w local + k far keys per query."""
    CHUNK = 64

    def _ema(self, h):
        a, C = self.ema_decay, self.CHUNK
        B, T, D = h.shape
        outs, carry = [], h.new_zeros(B, D)
        for s in range(0, T, C):
            x = h[:, s:s + C]
            n = x.shape[1]
            t = torch.arange(n, device=h.device, dtype=h.dtype)
            w = torch.tril((a ** (t[:, None] - t[None, :]).clamp(min=0)) * (1 - a))
            o = torch.einsum("ts,bsd->btd", w, x) + (a ** (t + 1))[None, :, None] * carry[:, None]
            outs.append(o)
            carry = o[:, -1]
        return torch.cat(outs, 1)

    def laminar(self, h):
        dh = torch.zeros_like(h)
        dh[:, 1:] = h[:, 1:] - h[:, :-1]
        q = self.w_geom * dh.pow(2).mean(-1) + self.w_freq * (h - self._ema(h)).pow(2).mean(-1)
        return torch.sigmoid((self.eps_star - q) / self.sigma_q), q

    def state(self, h, lam):
        g = torch.sigmoid(self.gate(h)).squeeze(-1)
        if lam is not None:
            g = g * lam
        u = self.u_proj(h)
        B, T, D = u.shape
        C = self.CHUNK
        outs, carry = [], u.new_zeros(B, D)
        logkeep_all = torch.log1p(-g.clamp(max=1 - 1e-6))
        for s in range(0, T, C):
            gg, uu, lk = g[:, s:s + C], u[:, s:s + C], logkeep_all[:, s:s + C]
            n = gg.shape[1]
            L = torch.cumsum(lk, 1)
            causal = torch.tril(torch.ones(n, n, dtype=torch.bool, device=h.device))
            W = torch.exp((L[:, :, None] - L[:, None, :]).masked_fill(~causal[None], float("-inf"))) * gg[:, None, :]
            o = torch.einsum("btj,bjd->btd", W, uu) + torch.exp(L)[:, :, None] * carry[:, None]
            outs.append(o)
            carry = o[:, -1]
        return self.m_proj(torch.cat(outs, 1))

    def _far_topk(self, sal):
        """For each query i: indices of the top-k salience among far positions j <= i - window.
        Returns idx [B, T, k] and validity [B, T, k]."""
        B, T = sal.shape
        k, w, C = self.topk, self.window, self.CHUNK
        idx_out = torch.zeros(B, T, k, dtype=torch.long, device=sal.device)
        val_out = torch.zeros(B, T, k, dtype=torch.bool, device=sal.device)
        cur_v = sal.new_full((B, k), float("-inf"))
        cur_i = torch.zeros(B, k, dtype=torch.long, device=sal.device)
        # far limit for query i is L_i = i - w; process limits in chunks of C
        for s in range(0, T, C):
            rows = torch.arange(s, min(s + C, T), device=sal.device)
            lim = rows - w                                       # last allowed far index per row
            lo = s - w                                           # positions < lo are already in cur
            new_pos = torch.arange(max(lo, 0), max(int(lim[-1]) + 1, 0), device=sal.device)
            if new_pos.numel():
                nv = sal[:, new_pos]                              # [B, n]
                allowed = new_pos[None, :] <= lim[:, None]        # [R, n]
                cand_v = torch.cat([cur_v[:, None].expand(B, len(rows), k),
                                    nv[:, None].expand(B, len(rows), -1).masked_fill(~allowed[None], float("-inf"))], -1)
                cand_i = torch.cat([cur_i[:, None].expand(B, len(rows), k), new_pos[None, None].expand(B, len(rows), -1)], -1)
            else:
                cand_v = cur_v[:, None].expand(B, len(rows), k)
                cand_i = cur_i[:, None].expand(B, len(rows), k)
            kk = min(k, cand_v.shape[-1])
            tv, ti = cand_v.topk(kk, dim=-1)
            idx_out[:, rows, :kk] = cand_i.gather(-1, ti)
            val_out[:, rows, :kk] = torch.isfinite(tv)
            if new_pos.numel():  # advance the running top-k with every position up to the chunk's last limit
                all_v = torch.cat([cur_v, nv], -1)
                all_i = torch.cat([cur_i, new_pos[None].expand(B, -1)], -1)
                tv2, ti2 = all_v.topk(k, dim=-1)
                cur_v, cur_i = tv2, all_i.gather(-1, ti2)
        return idx_out, val_out

    def forward(self, h):
        B, T, D = h.shape
        H, dh_, w, k = self.n_heads, self.d_head, self.window, self.topk
        lam, _ = self.laminar(h)
        sal = self.salience(h).squeeze(-1) * lam                     # [B, T]
        fidx, fval = self._far_topk(sal)                              # [B, T, k]
        t = torch.arange(T, device=h.device)
        lidx = t[:, None] - torch.arange(w - 1, -1, -1, device=h.device)[None, :]   # [T, w]
        lval = (lidx >= 0)[None].expand(B, T, w)
        idx = torch.cat([lidx.clamp(min=0)[None].expand(B, T, w), fidx], -1)       # [B, T, w+k]
        valid = torch.cat([lval, fval], -1)
        is_far = torch.cat([torch.zeros(B, T, w, dtype=torch.bool, device=h.device), fval], -1)
        qh = self.q_proj(h).view(B, T, H, dh_).transpose(1, 2)                      # [B,H,T,d]
        kh = self.k_proj(h).view(B, T, H, dh_).transpose(1, 2)
        vh = self.v_proj(h).view(B, T, H, dh_).transpose(1, 2)
        # gather keys/values per query without a T x T expansion
        flat = idx.reshape(B, 1, T * (w + k), 1).expand(B, H, T * (w + k), dh_)
        kg = torch.gather(kh, 2, flat).view(B, H, T, w + k, dh_)
        vg = torch.gather(vh, 2, flat).view(B, H, T, w + k, dh_)
        scores = (qh[:, :, :, None, :] * kg).sum(-1) * dh_ ** -0.5                  # [B,H,T,w+k]
        salg = torch.gather(sal, 1, idx.reshape(B, -1)).view(B, T, w + k)
        scores = scores + (salg * is_far)[:, None]
        mask = valid[:, None]
        farm = is_far[:, None]
        wts = self.cap(self.normalize(scores, mask, farm), mask)
        out = (self.drop(wts)[..., None] * vg).sum(-2)                              # [B,H,T,d]
        out = self.o_proj(out.transpose(1, 2).contiguous().view(B, T, D))
        return out + self.state(h, lam), None


CANDIDATES = {"CAND_SF2_001": StreamingSF2, "CAND_SF2_002": UncertaintyGateSF2,
              "CAND_SF2_003": StateAdmissionSF2, "CAND_SF2_004": PolaritySF2}
