#!/usr/bin/env python3
"""Unit tests for gate_core (sensitivity / null behaviour of the probes). Run: python test_gate_core.py"""
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_core as G  # noqa: E402


def brute_auc(s, pos):
    p, n = s[pos], s[~pos]
    return np.mean([(a > b) + 0.5 * (a == b) for a, b in itertools.product(p, n)])


def test_auc_matches_bruteforce():
    rng = np.random.default_rng(0)
    for _ in range(20):
        s = rng.integers(0, 4, 60).astype(float)
        pos = rng.random(60) < 0.4
        assert abs(G._rank_auc(s, pos) - brute_auc(s, pos)) < 1e-12


def test_macro_auc_perfect_and_null():
    y = np.repeat([0, 1, 2], 200)
    assert G.macro_auc(np.eye(3)[y] * 5, y) == 1.0
    assert G.macro_auc(np.zeros((600, 3)), y) == 0.5


def test_logreg_detects_weak_count_signal_and_not_noise():
    rng = np.random.default_rng(1)
    n = 20000
    y = rng.integers(0, 3, n)
    X = rng.poisson(4, (n, 3)).astype(float)
    X[np.arange(n), y] += 1                                    # W25-like "one extra count"
    f = G.fit_logreg(X[:n // 2], y[:n // 2], 3)
    assert G.macro_auc(f(X[n // 2:]), y[n // 2:]) > 0.6
    Xn = rng.poisson(4, (n, 40)).astype(float)
    f = G.fit_logreg(Xn[:n // 2], y[:n // 2], 3)
    assert G.macro_auc(f(Xn[n // 2:]), y[n // 2:]) < G.THRESHOLD


def test_tree_detects_threshold_and_not_noise():
    rng = np.random.default_rng(2)
    n = 6000
    y = rng.integers(0, 3, n)
    X = rng.random((n, 5))
    X[:, 2] = y + rng.random(n) * 0.5
    f = G.fit_tree(X[:n // 2], y[:n // 2], 3, depth=3)
    assert G.macro_auc(f(X[n // 2:]), y[n // 2:]) > 0.9
    f = G.fit_tree(rng.random((n, 5))[:n // 2], y[:n // 2], 3, depth=5)
    assert G.macro_auc(f(rng.random((n // 2, 5))), y[n // 2:]) < G.THRESHOLD


def test_judge():
    ok, fail = G.judge({"a": {"far": 0.51, "all": 0.5}})
    assert ok and not fail
    ok, fail = G.judge({"a": {"far": 0.52}, "b": {"all": None}})
    assert not ok and len(fail) == 2


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
