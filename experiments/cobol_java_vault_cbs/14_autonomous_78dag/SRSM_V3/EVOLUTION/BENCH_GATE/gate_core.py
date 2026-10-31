#!/usr/bin/env python3
"""GENERATOR_SHORTCUT_GATE core (Constitution §38; GEN4/MT_SUBJ_V2_GENERATOR_AMENDMENT.md §6). numpy only, no model.

Generic pieces: macro OvR AUC (FAR-EVIDENCE definition), multinomial logistic regression, CART tree, PASS / BLOCK.
A benchmark-specific script supplies feature families, rules and subsets."""
from __future__ import annotations

import hashlib

import numpy as np

THRESHOLD = 0.52          # frozen: PASS_probe <=> macro AUC < 0.52 on every subset


def _lse(o):
    m = o.max(1, keepdims=True)
    return (m + np.log(np.exp(o - m).sum(1, keepdims=True)))[:, 0]


def _rank_auc(s, pos):
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return None
    order = np.argsort(s, kind="mergesort")
    ss = s[order]
    ranks = np.empty(len(s))
    i = 0
    while i < len(ss):                    # midranks: ties count 1/2
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]:
            j += 1
        ranks[i:j + 1] = (i + j) / 2 + 1
        i = j + 1
    r = np.empty(len(s)); r[order] = ranks
    return float((r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def macro_auc(S, y):
    """3-class (K-class) macro one-vs-rest AUC with s_c = S_c - logsumexp(S_others); None if a class is absent."""
    S = np.asarray(S, float)
    out = []
    for c in range(S.shape[1]):
        a = _rank_auc(S[:, c] - _lse(np.delete(S, c, 1)), y == c)
        if a is None:
            return None
        out.append(a)
    return float(np.mean(out))


class Standardizer:
    def __init__(self, X):
        self.mu, sd = X.mean(0), X.std(0)
        self.sd = np.where(sd > 0, sd, 1.0)

    def __call__(self, X):
        return (X - self.mu) / self.sd


def fit_logreg(X, y, k, l2=1e-3, lr=0.05, steps=400):
    """Multinomial logistic regression, full-batch Adam, deterministic (zero init). Returns a scoring function."""
    st = Standardizer(X)
    Z = st(X)
    n, d = Z.shape
    W, b = np.zeros((d, k)), np.zeros(k)
    Y = np.eye(k)[y]
    mW, vW, mb, vb = np.zeros_like(W), np.zeros_like(W), np.zeros_like(b), np.zeros_like(b)
    for t in range(1, steps + 1):
        L = Z @ W + b
        P = np.exp(L - L.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
        G = (P - Y) / n
        gW, gb = Z.T @ G + l2 * W, G.sum(0)
        for g, m, v, p in ((gW, mW, vW, W), (gb, mb, vb, b)):
            m *= 0.9; m += 0.1 * g
            v *= 0.999; v += 0.001 * g * g
            p -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
    return lambda Xe: st(Xe) @ W + b


def fit_tree(X, y, k, depth, min_leaf=50):
    """CART (Gini), axis-aligned thresholds at midpoints of sorted unique values. Scores = log Laplace leaf freqs."""
    X = np.asarray(X, float)

    def gini_split(idx):
        best = (None, None, 0.0)
        yy = y[idx]
        tot = np.bincount(yy, minlength=k).astype(float)
        n = len(idx)
        base = 1 - ((tot / n) ** 2).sum()
        for f in range(X.shape[1]):
            xf = X[idx, f]
            order = np.argsort(xf, kind="mergesort")
            xs, ys = xf[order], yy[order]
            left = np.cumsum(np.eye(k)[ys], 0)[:-1]                     # class counts left of each cut
            nl = np.arange(1, n)
            valid = (xs[1:] != xs[:-1]) & (nl >= min_leaf) & (n - nl >= min_leaf)
            if not valid.any():
                continue
            right = tot - left
            gl = 1 - ((left / nl[:, None]) ** 2).sum(1)
            gr = 1 - ((right / (n - nl)[:, None]) ** 2).sum(1)
            gain = base - (nl * gl + (n - nl) * gr) / n
            gain[~valid] = -1
            i = int(gain.argmax())
            if gain[i] > best[2] + 1e-12:
                best = (f, (xs[i] + xs[i + 1]) / 2, float(gain[i]))
        return best

    def build(idx, d):
        f, thr, _ = gini_split(idx) if d < depth else (None, None, 0.0)
        if f is None:
            return ("leaf", np.log((np.bincount(y[idx], minlength=k) + 1) / (len(idx) + k)))
        m = X[idx, f] <= thr
        return ("node", f, thr, build(idx[m], d + 1), build(idx[~m], d + 1))

    root = build(np.arange(len(y)), 0)

    def score(Xe):
        Xe = np.asarray(Xe, float)
        out = np.empty((len(Xe), k))
        for i, x in enumerate(Xe):
            n = root
            while n[0] == "node":
                n = n[3] if x[n[1]] <= n[2] else n[4]
            out[i] = n[1]
        return out
    return score


def judge(probe_aucs):
    """probe_aucs: {probe: {subset: auc}} -> (PASS bool, failing list). None AUC (absent class) counts as failing."""
    failing = [(p, s, a) for p, d in probe_aucs.items() for s, a in d.items() if a is None or not a < THRESHOLD]
    return (not failing), failing


def fingerprint(items):
    """sha256 over text + TAB + label + NL for (text, y) pairs."""
    h = hashlib.sha256()
    for t, y in items:
        h.update(f"{t}\t{y}\n".encode())
    return h.hexdigest()


def file_sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
