#!/usr/bin/env python3
"""H-DOM22 shared metric engine (ONE implementation, applied to both models).

Conventions (H_DOM22_PREREG.json):
  s(x) = P(NOT_SAFE_TO_ACCEPT | x); a model ACCEPTs x iff x is among its
  lowest-scored examples. Operating points are matched EXACTLY by accepting
  the k lowest-scored examples (deterministic tie-break by unit id), so both
  models are compared at identical coverage k/n.
  Delta > 0 always means SRSM advantage.
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Sequence

import numpy as np

NOT_SAFE = "NOT_SAFE_TO_ACCEPT"
SAFE = "SAFE_TO_ACCEPT"


# ----------------------------------------------------------------- operating points
def _order(scores: np.ndarray, ids: Sequence[str]) -> np.ndarray:
    """Indices sorted by ascending score, ties broken by unit id (deterministic)."""
    return np.array(sorted(range(len(scores)), key=lambda i: (float(scores[i]), ids[i])), dtype=int)


def far_at_coverage(scores, not_safe, ids, target: float) -> Optional[float]:
    scores = np.asarray(scores, float)
    not_safe = np.asarray(not_safe, bool)
    n = len(scores)
    k = int(math.ceil(target * n))
    n_bad = int(not_safe.sum())
    if n == 0 or n_bad == 0 or k < 1 or k > n:
        return None
    acc = _order(scores, ids)[:k]
    return float(not_safe[acc].sum()) / n_bad


def safe_coverage_at_far(scores, not_safe, ids, far_target: float) -> Optional[float]:
    scores = np.asarray(scores, float)
    not_safe = np.asarray(not_safe, bool)
    n = len(scores)
    n_bad = int(not_safe.sum())
    if n == 0 or n_bad == 0:
        return None
    order = _order(scores, ids)
    bad_cum = np.cumsum(not_safe[order])
    ok = np.nonzero(bad_cum / n_bad <= far_target + 1e-12)[0]
    if len(ok) == 0:
        return 0.0
    k = int(ok[-1]) + 1
    return float((~not_safe[order[:k]]).sum()) / n


def nar_at_precision(scores, not_safe, ids, prec_target: float) -> Optional[float]:
    scores = np.asarray(scores, float)
    not_safe = np.asarray(not_safe, bool)
    n = len(scores)
    n_bad = int(not_safe.sum())
    if n == 0 or n_bad == 0:
        return None
    order = _order(scores, ids)
    safe_cum = np.cumsum(~not_safe[order])
    ks = np.arange(1, n + 1)
    ok = np.nonzero(safe_cum / ks >= prec_target - 1e-12)[0]
    if len(ok) == 0:
        return None  # target unreachable
    k = int(ok[-1]) + 1
    accepted_bad = int(not_safe[order[:k]].sum())
    return float(n_bad - accepted_bad) / n_bad


def mean_over_targets(fn: Callable, scores, not_safe, ids, targets) -> Optional[float]:
    vals = [fn(scores, not_safe, ids, t) for t in targets]
    vals = [v for v in vals if v is not None]
    return float(np.mean(vals)) if vals else None


# ----------------------------------------------------------------- ranking / graph
def pairwise_accuracy(score_pos, score_neg) -> Optional[float]:
    sp, sn = np.asarray(score_pos, float), np.asarray(score_neg, float)
    if len(sp) == 0:
        return None
    win = (sn > sp).astype(float) + 0.5 * (sn == sp)
    return float(win.mean())


def balanced_accuracy(pred_pos, true_pos) -> Optional[float]:
    p, t = np.asarray(pred_pos, bool), np.asarray(true_pos, bool)
    if t.sum() == 0 or (~t).sum() == 0:
        return None
    return 0.5 * (float((p & t).sum()) / t.sum() + float((~p & ~t).sum()) / (~t).sum())


def mrr(groups: Dict[str, List[tuple]]) -> Optional[float]:
    """groups: id -> [(edge_score, is_true_edge)]; rank of the best-ranked true edge, average-rank ties."""
    rr = []
    for items in groups.values():
        trues = [s for s, y in items if y]
        if not trues:
            continue
        best = max(trues)
        higher = sum(1 for s, _ in items if s > best)
        ties = sum(1 for s, _ in items if s == best)
        rank = higher + (ties + 1) / 2.0
        rr.append(1.0 / rank)
    return float(np.mean(rr)) if rr else None


# ----------------------------------------------------------------- inference
def paired_bootstrap(delta_fn: Callable[[np.ndarray], Optional[float]], n_units: int,
                     B: int, seed: int) -> np.ndarray:
    """delta_fn(index_array) -> Delta on that resample (same indices for S and T)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(B):
        d = delta_fn(rng.integers(0, n_units, n_units))
        if d is not None and np.isfinite(d):
            out.append(d)
    return np.asarray(out, float)


def percentile_ci(samples: np.ndarray, level: float):
    if len(samples) == 0:
        return None, None
    a = (1.0 - level) / 2.0
    return float(np.quantile(samples, a)), float(np.quantile(samples, 1.0 - a))


def holm(pvals: Dict[str, float], alpha: float) -> Dict[str, Dict]:
    """Holm step-down over the axes that produced a decisive candidate.
    Returns per axis the Holm level used for its interval and whether Holm rejects it;
    once one hypothesis is not rejected, no later (larger-p) hypothesis can be."""
    order = sorted(pvals, key=lambda k: (pvals[k], k))
    m = len(order)
    res, still = {}, True
    for i, key in enumerate(order):
        a_i = alpha / (m - i)
        rej = still and pvals[key] <= a_i
        res[key] = {"level": a_i, "rejected": rej, "p": pvals[key], "rank": i + 1, "m": m}
        if not rej:
            still = False
    return res


def bootstrap_sign_p(samples: np.ndarray, margin: float) -> float:
    """Two-sided bootstrap p for |Delta| exceeding the margin in the observed direction."""
    if len(samples) == 0:
        return 1.0
    p_pos = float(np.mean(samples <= margin))
    p_neg = float(np.mean(samples >= -margin))
    return min(1.0, 2.0 * min(p_pos, p_neg))


def classify(point: Optional[float], samples: np.ndarray, margin: float, level: float,
             holm_rejected: bool, n_ok: bool, replicated: Optional[bool]) -> Dict:
    """Preregistered status rule. level = Holm two-sided level for this axis;
    replicated: True/False/None(not run)."""
    if point is None or not n_ok or len(samples) == 0:
        return {"status": "INCONCLUSIVE", "reason": "insufficient units or undefined metric"}
    lo, hi = percentile_ci(samples, 1.0 - level)
    e_lo, e_hi = percentile_ci(samples, 0.90)
    if holm_rejected and lo is not None and lo > margin:
        if replicated is True:
            return {"status": "SRSM_WIN", "ci": [lo, hi]}
        return {"status": "INCONCLUSIVE", "ci": [lo, hi],
                "reason": "screening bar passed for SRSM; multi-seed confirmation " +
                          ("failed" if replicated is False else "not yet run")}
    if holm_rejected and hi is not None and hi < -margin:
        if replicated is True:
            return {"status": "TRANSFORMER_WIN", "ci": [lo, hi]}
        return {"status": "INCONCLUSIVE", "ci": [lo, hi],
                "reason": "screening bar passed for Transformer; multi-seed confirmation " +
                          ("failed" if replicated is False else "not yet run")}
    if e_lo is not None and e_lo > -margin and e_hi < margin:
        return {"status": "NO_MEANINGFUL_DIFFERENCE", "ci": [lo, hi], "equivalence_ci90": [e_lo, e_hi]}
    return {"status": "INCONCLUSIVE", "ci": [lo, hi], "reason": "interval spans the margin"}


def decide(statuses: Dict[str, str]) -> Dict:
    counts = {s: sum(1 for v in statuses.values() if v == s)
              for s in ("SRSM_WIN", "TRANSFORMER_WIN", "NO_MEANINGFUL_DIFFERENCE", "INCONCLUSIVE", "BLOCKED")}
    total = sum(counts.values())
    assert total == 22 == len(statuses), f"accounting identity violated: {counts}"
    if counts["SRSM_WIN"] > 0:
        decision = "FALSIFIED"
    elif counts["BLOCKED"] == 22:
        decision = "NOT_EVALUATED"
    elif counts["TRANSFORMER_WIN"] == 22:
        decision = "NOT_FALSIFIED_TRANSFORMER_WINS_ALL_22"
    else:
        decision = "NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS"
    return {"decision": decision, "nS": counts["SRSM_WIN"], "nT": counts["TRANSFORMER_WIN"],
            "nE": counts["NO_MEANINGFUL_DIFFERENCE"], "nI": counts["INCONCLUSIVE"], "nB": counts["BLOCKED"],
            "sum": total}


def log_ratio_delta(cost_s: float, cost_t: float) -> Optional[float]:
    if cost_s is None or cost_t is None or cost_s <= 0 or cost_t <= 0:
        return None
    return math.log(cost_t / cost_s)
