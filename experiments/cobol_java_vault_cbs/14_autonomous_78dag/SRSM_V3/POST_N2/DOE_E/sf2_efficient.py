#!/usr/bin/env python3
"""SF2_EFFICIENT — the same SF2 attention (SF2/srsm_sf2_attention.py, frozen) computed without any T x T tensor.

Same class parameters and state_dict as SF2Attention (it subclasses it and reuses normalize() and cap() unchanged),
so a frozen SF2 checkpoint loads as is. Only the computation order changes:
  F  causal EMA            exact chunked scan (C x C block + carry) instead of the T x T lower-triangular matrix
  C  far top-k selection   exact prefix top-k: carry the top-k of the far prefix across query chunks, so every
                           query chooses among (carried top-k) + (new far positions) instead of a T x T score row
     attention             each query gathers only its local window (w) + its k selected far keys (S = w + k slots);
                           normalize() / cap() act row-wise, so they run unchanged on the S slots
  G  state channel         exact chunked scan of m_t = (1 - g_t) m_{t-1} + g_t u_t (same log-keep clamp)
Cost O(T * (w + k + C) * D) time, O(C * (w + k) * D) attention working memory per chunk, no T x T allocation.
Differences to the dense reference: floating-point summation order, and the choice among exactly tied salience
values (topk tie order). Both are measured by the DOE-E equivalence gate (doe_e_equivalence.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "SF2"))
from srsm_sf2_attention import SF2Attention  # noqa: E402  (frozen reference; imported, never modified)


class SF2EfficientAttention(SF2Attention):
    def __init__(self, *args, chunk=64, **kw):
        super().__init__(*args, **kw)
        self.chunk = chunk

    @classmethod
    def from_dense(cls, dense: SF2Attention, chunk=64):
        new = cls(dense.d_model, dense.n_heads, window=dense.window, topk=dense.topk, dropout=dense.drop.p,
                  eps_star=dense.eps_star, sigma_q=dense.sigma_q, ema_decay=dense.ema_decay, eta=dense.eta,
                  chunk=chunk, **dense.flags)
        new.load_state_dict(dense.state_dict())
        return new.to(next(dense.parameters()).device)

    # ---------------------------------------------------------------- F
    def _ema(self, h):
        """ema_t = sum_{j<=t} (1-a) a^(t-j) h_j, exactly as the dense form, by chunks with a carry."""
        B, T, D = h.shape
        C, a = self.chunk, self.ema_decay
        i = torch.arange(C, device=h.device, dtype=h.dtype)
        Wc = torch.tril((a ** (i[:, None] - i[None, :]).clamp(min=0)) * (1 - a))
        decay = a ** (i + 1)
        out, carry = [], h.new_zeros(B, D)
        for s in range(0, T, C):
            n = min(C, T - s)
            blk = torch.einsum("ts,bsd->btd", Wc[:n, :n], h[:, s:s + n]) + decay[:n, None] * carry[:, None, :]
            out.append(blk)
            carry = blk[:, -1]
        return torch.cat(out, 1)

    def laminar(self, h):
        dh = torch.zeros_like(h)
        dh[:, 1:] = h[:, 1:] - h[:, :-1]
        q = self.w_geom * dh.pow(2).mean(-1) + self.w_freq * (h - self._ema(h)).pow(2).mean(-1)
        return torch.sigmoid((self.eps_star - q) / self.sigma_q), q

    # ---------------------------------------------------------------- C
    @torch.no_grad()
    def _prefix_topk(self, sal):
        """For each query t: indices of the top-k salience values among far positions j <= t - window.
        Returns idx [B, T, k] (long) and ok [B, T, k] (bool; False where fewer than k far positions exist)."""
        B, T = sal.shape
        k, w, C = self.topk, self.window, self.chunk
        idx = torch.zeros(B, T, k, dtype=torch.long, device=sal.device)
        ok = torch.zeros(B, T, k, dtype=torch.bool, device=sal.device)
        cv = torch.full((B, k), float("-inf"), dtype=sal.dtype, device=sal.device)   # carried top-k (values)
        ci = torch.zeros(B, k, dtype=torch.long, device=sal.device)                   # carried top-k (positions)
        for s in range(0, T, C):
            e = min(s + C, T)
            lo, hi = max(0, s - w), e - 1 - w                    # new far candidates for this chunk: j in [lo, hi]
            if hi >= lo:
                nj = torch.arange(lo, hi + 1, device=sal.device)
                pv, pi = torch.cat([cv, sal[:, lo:hi + 1]], 1), torch.cat([ci, nj.expand(B, -1)], 1)
            else:
                pv, pi = cv, ci
            t = torch.arange(s, e, device=sal.device)
            allowed = pi[:, None, :] <= (t - w)[None, :, None]
            vals = pv[:, None, :].expand(B, e - s, pv.shape[1]).masked_fill(~allowed, float("-inf"))
            tv, tp = vals.topk(k, dim=-1)
            idx[:, s:e] = pi.gather(1, tp.reshape(B, -1)).view(B, e - s, k)
            ok[:, s:e] = tv > float("-inf")
            cv, cp = pv.topk(k, dim=-1)
            ci = pi.gather(1, cp)
        return idx, ok

    # ---------------------------------------------------------------- G
    def state(self, h, lam):
        g = torch.sigmoid(self.gate(h)).squeeze(-1)
        if lam is not None:
            g = g * lam
        u = self.u_proj(h)
        logkeep = torch.log1p(-g.clamp(max=1 - 1e-6))
        B, T, D = u.shape
        C = self.chunk
        tri = torch.tril(torch.ones(C, C, dtype=torch.bool, device=h.device))
        out, carry = [], u.new_zeros(B, D)
        for s in range(0, T, C):
            n = min(C, T - s)
            L = torch.cumsum(logkeep[:, s:s + n], 1)                                  # within-chunk L'_t
            expo = (L[:, :, None] - L[:, None, :]).masked_fill(~tri[None, :n, :n], float("-inf"))
            W = torch.exp(expo) * g[:, None, s:s + n]
            blk = torch.einsum("btj,bjd->btd", W, u[:, s:s + n]) + torch.exp(L)[:, :, None] * carry[:, None, :]
            out.append(blk)
            carry = blk[:, -1]
        return self.m_proj(torch.cat(out, 1))

    # ---------------------------------------------------------------- forward
    def forward(self, h):
        B, T, D = h.shape
        H, dh, w, C = self.n_heads, self.d_head, self.window, self.chunk
        lam = None
        if self.flags["stream_regularity"]:
            lam, _ = self.laminar(h)
        qh = self.q_proj(h).view(B, T, H, dh).transpose(1, 2)
        kh = self.k_proj(h).view(B, T, H, dh).transpose(1, 2)
        vh = self.v_proj(h).view(B, T, H, dh).transpose(1, 2)
        use_far = self.flags["salience_topk"]
        if use_far:
            sal = self.salience(h).squeeze(-1)
            if lam is not None:
                sal = sal * lam
            fidx, fok = self._prefix_topk(sal.detach())
            fval = sal.gather(1, fidx.view(B, -1)).view(B, T, self.topk)              # differentiable bias values
        offs = torch.arange(w - 1, -1, -1, device=h.device)                           # local slots t-w+1 .. t
        bidx = torch.arange(B, device=h.device)[:, None, None]
        outs = []
        for s in range(0, T, C):
            e = min(s + C, T)
            loc = torch.arange(s, e, device=h.device)[:, None] - offs[None, :]        # [n, w]
            sidx = loc.clamp(min=0)[None].expand(B, -1, -1)
            sok = (loc >= 0)[None].expand(B, -1, -1)
            far = bias = None
            if use_far:
                sidx = torch.cat([sidx, fidx[:, s:e]], -1)
                sok = torch.cat([sok, fok[:, s:e]], -1)
                far = torch.cat([torch.zeros_like(loc, dtype=torch.bool)[None].expand(B, -1, -1), fok[:, s:e]], -1)
                bias = torch.cat([torch.zeros(B, e - s, w, dtype=h.dtype, device=h.device),
                                  fval[:, s:e] * fok[:, s:e].to(h.dtype)], -1)
            kg = kh.permute(0, 2, 1, 3)[bidx, sidx]                                   # [B, n, S, H, dh]
            vg = vh.permute(0, 2, 1, 3)[bidx, sidx]
            sc = torch.einsum("bhnd,bnshd->bhns", qh[:, :, s:e], kg) * dh ** -0.5
            if bias is not None:
                sc = sc + bias[:, None]
            m = sok[:, None]
            wt = self.cap(self.normalize(sc, m, None if far is None else far[:, None]), m)
            outs.append(torch.einsum("bhns,bnshd->bhnd", self.drop(wt), vg))
        out = self.o_proj(torch.cat(outs, 2).transpose(1, 2).contiguous().view(B, T, D))
        if self.flags["state_channel"]:
            out = out + self.state(h, lam)
        self.last = {"laminar_mean": None if lam is None else float(lam.mean().detach())}
        return out, None

    def selected_far(self, h):
        """Diagnostic: the far positions selected per query (for the selected-event equivalence check)."""
        lam = self.laminar(h)[0] if self.flags["stream_regularity"] else None
        sal = self.salience(h).squeeze(-1)
        if lam is not None:
            sal = sal * lam
        return self._prefix_topk(sal.detach())
