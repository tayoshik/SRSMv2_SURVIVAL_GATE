#!/usr/bin/env python3
"""GEN3 cheap falsification: micro-task MT-SUBJ (GEN3_HYPOTHESES.md) + candidate attention variants.

MT-SUBJ: 30 events "AB v CD;" then "?" + x (x stated LAST). Exactly one event has target x; label = its verb
(s / c / k). Distractor verbs uniform over 'sckrpnw' (uninformative); in half the items distractor targets are
near-miss IDs (share one letter with x). Relevant event: near (distance <= 36) or far (distance >= 90), 50 / 50.
--qfirst (diagnostic H46): the subject is also stated FIRST ("x?" prefix), oracle unchanged.

Arms (tiny model: d 64, 2 layers, 4 heads; head at the last position):
  TG       causal softmax, full            TL       causal softmax, window 16
  SF2      frozen SF2Attention (w 16, k 16)
  QSAL     H27: SF2 with query-conditioned salience sal_tj = <Pq h_t, Pk h_j> / sqrt(r) (r 16)
  ASSOC    H38: SF2 with the vector state channel replaced by a gated associative state
           S_t = (1 - f_t) S_{t-1} + g_t k_t v_t^T, read o_t = S_t q_t  (g_t = SF2's laminar-gated write gate)
  READOUT  H28: SF2 + one softmax read at the decision position over the final states
Probes: far / near accuracy; SF2 / QSAL top-k hit rate of the relevant event at the decision position (last layer);
ASSOC write-clamp (g = 0 on the relevant event) accuracy drop; READOUT attention mass on the relevant event.
Memory guard: exits if RSS > 1.5 GB (DOE-L O-L2 rule). Usage: python mt_subj.py ARM SEED [--qfirst] [--steps N]
"""
from __future__ import annotations

import json
import math
import random
import resource
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "SF2"))
from srsm_sf2_attention import SF2Attention  # noqa: E402  (frozen)

LET = "abcdefghijklmnop"
IDS = [a + b for a in LET for b in LET if a != b]
VERBS, LABELS = "sckrpnw", "sck"
N_EV, LW = 30, 6
T = N_EV * LW + 3
RSS_LIMIT_MB = 1400  # fix B2: SF2-family runs need ~1.1 GB; one SF2-family run at a time (run_mt.sh lane A)
VOCAB = sorted(set(LET + VERBS + ";?"))
STOI = {c: i for i, c in enumerate(VOCAB)}


def opt(name, default, cast=int):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


# ------------------------------------------------------------------ data
def example(rng, qfirst=False):
    x = rng.choice(IDS)
    far = rng.random() < 0.5
    near_lines = [i for i in range(N_EV) if (T - 1) - LW * i <= 36]
    far_lines = [i for i in range(N_EV) if (T - 1) - LW * i >= 90]
    rel = rng.choice(far_lines if far else near_lines)
    hard = rng.random() < 0.5
    miss = [i for i in IDS if i != x and (i[0] == x[0]) != (i[1] == x[1])]
    others = [i for i in IDS if i != x]
    lines = []
    y = rng.randrange(3)
    for i in range(N_EV):
        if i == rel:
            lines.append(rng.choice([o for o in others]) + LABELS[y] + x + ";")
        else:
            tgt = rng.choice(miss if hard else others)
            act = rng.choice([o for o in others if o != tgt])
            lines.append(act + rng.choice(VERBS) + tgt + ";")
    text = "".join(lines) + "?" + x
    if qfirst:
        text = x + "?" + text[3:]      # keep T fixed: the first event loses its first 3 chars only if rel != 0
        if rel == 0:
            return example(rng, qfirst)
    return text, y, rel, far


def batchify(exs):
    ids = torch.tensor([[STOI[c] for c in t] for t, *_ in exs])
    y = torch.tensor([e[1] for e in exs])
    rel = torch.tensor([e[2] for e in exs])
    far = torch.tensor([e[3] for e in exs])
    return ids, y, rel, far


# ------------------------------------------------------------------ attention variants
class Softmax(nn.Module):
    def __init__(self, d, h, window=None):
        super().__init__()
        self.h, self.dh, self.window = h, d // h, window
        self.qkv, self.o = nn.Linear(d, 3 * d, bias=False), nn.Linear(d, d, bias=False)

    def forward(self, x):
        B, L, D = x.shape
        q, k, v = self.qkv(x).view(B, L, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
        i = torch.arange(L)
        m = i[None, :] <= i[:, None]
        if self.window:
            m = m & (i[None, :] > i[:, None] - self.window)
        s = (q @ k.transpose(-1, -2)) / math.sqrt(self.dh)
        a = s.masked_fill(~m, float("-inf")).softmax(-1)
        return self.o((a @ v).transpose(1, 2).reshape(B, L, D)), None


class QSal(SF2Attention):
    """H27: salience depends on the query position: sal_tj = <Pq h_t, Pk h_j> / sqrt(r) (laminar-weighted)."""
    def __init__(self, *a, r=16, **kw):
        super().__init__(*a, **kw)
        d = self.d_model
        self.pq, self.pk, self.r = nn.Linear(d, r, bias=False), nn.Linear(d, r, bias=False), r

    def allowed_mask(self, h, lam):
        B, L, _ = h.shape
        i = torch.arange(L, device=h.device)
        causal = i[None, :] <= i[:, None]
        local = causal & (i[None, :] > i[:, None] - self.window)
        sal = (self.pq(h) @ self.pk(h).transpose(1, 2)) / math.sqrt(self.r)       # [B, T, T]
        if lam is not None:
            sal = sal * lam[:, None, :]
        far = causal & ~local
        cand = sal.masked_fill(~far[None], float("-inf"))
        top = cand.topk(min(self.topk, L), dim=-1).indices
        sel = torch.zeros(B, L, L, dtype=torch.bool, device=h.device).scatter_(-1, top, True) & far[None]
        self._sel = sel
        return (local[None] | sel)[:, None], (sal * sel.float())[:, None], sel[:, None]


class Assoc(SF2Attention):
    """H38: SF2 with the vector state channel replaced by a gated associative (outer-product) state."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        d = self.d_model
        self.ak, self.av, self.aq = (nn.Linear(d, d, bias=False) for _ in range(3))
        self.forget = nn.Linear(d, self.n_heads)
        nn.init.constant_(self.forget.bias, -4.0)   # slow forgetting at init
        self.clamp_write = None                      # probe: bool [B, T] positions whose write is forced to 0

    def state(self, h, lam):
        B, L, D = h.shape
        H, dh = self.n_heads, self.d_head
        g = torch.sigmoid(self.gate(h)).squeeze(-1)
        if lam is not None:
            g = g * lam
        if self.clamp_write is not None:
            g = g.masked_fill(self.clamp_write, 0.0)
        f = torch.sigmoid(self.forget(h))                                   # [B, T, H]
        logkeep = torch.log1p(-f.clamp(max=1 - 1e-6)).transpose(1, 2)        # [B, H, T]
        Lc = torch.cumsum(logkeep, -1)
        causal = torch.tril(torch.ones(L, L, dtype=torch.bool, device=h.device))
        dec = torch.exp((Lc[..., :, None] - Lc[..., None, :]).masked_fill(~causal, float("-inf")))
        k = F.normalize(self.ak(h).view(B, L, H, dh), dim=-1).transpose(1, 2)
        v = self.av(h).view(B, L, H, dh).transpose(1, 2)
        q = F.normalize(self.aq(h).view(B, L, H, dh), dim=-1).transpose(1, 2)
        w = (q @ k.transpose(-1, -2)) * dec * g[:, None, None, :]           # o_t = sum_j dec(t,j) g_j (q_t.k_j) v_j
        return self.m_proj((w @ v).transpose(1, 2).reshape(B, L, D))


# ------------------------------------------------------------------ model
class Block(nn.Module):
    def __init__(self, d, attn):
        super().__init__()
        self.n1, self.n2, self.attn = nn.LayerNorm(d), nn.LayerNorm(d), attn
        self.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(self, x):
        x = x + self.attn(self.n1(x))[0]
        return x + self.mlp(self.n2(x))


class Net(nn.Module):
    def __init__(self, arm, d=64, layers=2, heads=4):
        super().__init__()
        self.arm = arm
        self.emb, self.pos = nn.Embedding(len(VOCAB), d), nn.Embedding(T, d)

        def attn():
            if arm == "TG":
                return Softmax(d, heads)
            if arm == "TL":
                return Softmax(d, heads, window=16)
            if arm == "QSAL":
                return QSal(d, heads, window=16, topk=16, dropout=0.0)
            if arm == "ASSOC":
                return Assoc(d, heads, window=16, topk=16, dropout=0.0)
            return SF2Attention(d, heads, window=16, topk=16, dropout=0.0)      # SF2, READOUT
        self.blocks = nn.ModuleList(Block(d, attn()) for _ in range(layers))
        self.nf, self.head = nn.LayerNorm(d), nn.Linear(d, 3)
        if arm == "READOUT":
            self.rq, self.rk, self.rv = (nn.Linear(d, d, bias=False) for _ in range(3))

    def forward(self, ids):
        x = self.emb(ids) + self.pos(torch.arange(ids.shape[1]))[None]
        for b in self.blocks:
            x = b(x)
        x = self.nf(x)
        z = x[:, -1]
        self._read = None
        if self.arm == "READOUT":
            a = ((self.rq(z)[:, None] * self.rk(x)).sum(-1) / math.sqrt(x.shape[-1])).softmax(-1)   # [B, T]
            self._read = a
            z = z + (a[..., None] * self.rv(x)).sum(1)
        return self.head(z)


# ------------------------------------------------------------------ probes
def rel_mask(rel, L):
    m = torch.zeros(len(rel), L, dtype=torch.bool)
    for b, r in enumerate(rel.tolist()):
        m[b, r * LW:(r + 1) * LW] = True
    return m


@torch.no_grad()
def evaluate(model, data, probe=True):
    model.eval()
    out = {"acc": 0.0, "acc_far": 0.0, "acc_near": 0.0}
    n = nf = nn_ = 0
    hit, hit_n, chance, readmass, clamp_acc = 0.0, 0, 0.0, 0.0, 0.0
    for i in range(0, len(data), 100):
        ids, y, rel, far = batchify(data[i:i + 100])
        pred = model(ids).argmax(-1)
        ok = (pred == y).float()
        out["acc"] += float(ok.sum()); n += len(y)
        out["acc_far"] += float(ok[far].sum()); nf += int(far.sum())
        out["acc_near"] += float(ok[~far].sum()); nn_ += int((~far).sum())
        if not probe:
            continue
        rm = rel_mask(rel, ids.shape[1])
        last = model.blocks[-1].attn
        if model.arm in ("SF2", "QSAL") and far.any():
            # selected far keys at the decision position, last layer
            if model.arm == "QSAL":
                sel = last._sel[:, -1]
            else:
                h = model.blocks[-1].n1(_hidden_before_last(model, ids))
                lam = last.laminar(h)[0] if last.flags["stream_regularity"] else None
                sel = last.allowed_mask(h, lam)[2][:, 0, -1]
            got = (sel & rm).sum(-1).float() / LW                 # share of the relevant event's chars selected
            hit += float(got[far].sum()); hit_n += int(far.sum())
            chance += float(far.sum()) * last.topk / (ids.shape[1] - last.window)
        if model.arm == "READOUT":
            readmass += float((model._read * rm).sum(-1).sum())
        if model.arm == "ASSOC":
            for b in model.blocks:
                b.attn.clamp_write = rm
            clamp_acc += float((model(ids).argmax(-1) == y).float().sum())
            for b in model.blocks:
                b.attn.clamp_write = None
    out = {"acc": out["acc"] / n, "acc_far": out["acc_far"] / max(nf, 1), "acc_near": out["acc_near"] / max(nn_, 1)}
    if hit_n:
        out["topk_hit_far"] = hit / hit_n
        out["topk_hit_chance_far"] = chance / hit_n
    if model.arm == "READOUT":
        out["readout_mass_on_relevant"] = readmass / n
        out["readout_mass_uniform"] = LW / T
    if model.arm == "ASSOC":
        out["acc_write_clamped"] = clamp_acc / n
    model.train()
    return out


def _hidden_before_last(model, ids):
    x = model.emb(ids) + model.pos(torch.arange(ids.shape[1]))[None]
    for b in model.blocks[:-1]:
        x = b(x)
    return x


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


# ------------------------------------------------------------------ main
def main():
    arm, seed = sys.argv[1], int(sys.argv[2])
    qfirst = "--qfirst" in sys.argv
    steps, bs, lr = opt("--steps", 4000), 16, 3e-4
    torch.set_num_threads(opt("--threads", 2))
    tag = f"{arm}{'_QF' if qfirst else ''}_s{seed}"
    out = HERE / "RESULTS" / f"MT_SUBJ_{tag}.json"
    out.parent.mkdir(exist_ok=True)
    rng = random.Random(f"GEN3-MT-data-{qfirst}")
    train = [example(rng, qfirst) for _ in range(32768)]
    rv, rt = random.Random(f"GEN3-MT-val-{qfirst}"), random.Random(f"GEN3-MT-test-{qfirst}")   # fix B1 (run 1: one RNG per item)
    val = [example(rv, qfirst) for _ in range(2000)]
    test = [example(rt, qfirst) for _ in range(2000)]
    torch.manual_seed(seed)
    model = Net(arm)
    opt_ = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.0, betas=(0.9, 0.95))
    order = random.Random(f"GEN3-MT-order-{seed}")
    curve, t0, best, best_state = [], time.time(), -1.0, None
    for step in range(1, steps + 1):
        ids, y, _, _ = batchify(order.sample(train, bs))
        loss = F.cross_entropy(model(ids), y)
        opt_.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt_.step()
        if rss_mb() > RSS_LIMIT_MB:
            raise SystemExit(f"STOP: RSS {rss_mb():.0f} MB > {RSS_LIMIT_MB} MB (O-L2 guard)")
        if step % 500 == 0:
            v = evaluate(model, val, probe=False)
            curve.append({"step": step, "loss": float(loss.detach()), **v, "s": round(time.time() - t0)})
            print(json.dumps(curve[-1]), flush=True)
            if v["acc"] > best:
                best, best_state = v["acc"], {k: t.clone() for k, t in model.state_dict().items()}
    model.load_state_dict(best_state)
    # output-only addition (run 2b, before any run-2 result was read): best checkpoint + per-item TEST logits
    # for the EXPLORATORY_STABILITY_AUDIT far-evidence AUC; computation, data, budget and metrics are unchanged
    torch.save({"arm": arm, "seed": seed, "qfirst": qfirst, "state": best_state}, out.with_suffix(".pt"))
    model.eval()
    with torch.no_grad():
        logits = torch.cat([model(batchify(test[i:i + 100])[0]) for i in range(0, len(test), 100)])
    model.train()
    (out.parent / f"MT_SUBJ_{tag}_test_logits.json").write_text(json.dumps(
        {"logits": logits.tolist(), "y": [e[1] for e in test], "far": [bool(e[3]) for e in test],
         "rel_line": [e[2] for e in test]}) + "\n")
    res = {"arm": arm, "seed": seed, "qfirst": qfirst, "steps": steps, "batch": bs, "lr": lr,
           "params": sum(p.numel() for p in model.parameters()), "curve": curve, "best_val": best,
           "test": evaluate(model, test), "seconds": round(time.time() - t0), "max_rss_mb": round(rss_mb())}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("TEST", json.dumps(res["test"]))


if __name__ == "__main__":
    main()
