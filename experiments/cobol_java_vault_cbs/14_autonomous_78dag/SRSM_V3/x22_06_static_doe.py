#!/usr/bin/env python3
"""X22-06 static complementarity DOE: 8 variants x 22 fixed conditions.

This is a mechanism diagnostic. Binary pass/fail means the formula satisfies a
pre-registered static criterion. It is not predictive semantic correctness.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np


HERE = Path(__file__).resolve().parent
PREREG = HERE / "X22_06_STATIC_DOE_PREREG.json"
RESULT = HERE / "X22_06_STATIC_DOE_RESULT.json"
EPS = 1e-12
Formula = Callable[[np.ndarray, np.ndarray], np.ndarray]


def _l1(values: np.ndarray) -> np.ndarray:
    return values / (np.abs(values).sum() + EPS)


def _positive(values: np.ndarray) -> np.ndarray:
    return values / (values.sum() + EPS)


def x05(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    shifted = scores - scores.max()
    values = np.exp(shifted)
    return values / values.sum()


def x06(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    return _positive(np.maximum(scores, 0.0))


def x07(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    return _l1(scores)


def x08(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    return 0.5 * x06(scores, distance) + 0.5 * x07(scores, distance)


def x09(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    return _positive(np.maximum(scores - scores.mean(), 0.0))


def _local(scores: np.ndarray, width: int = 4) -> np.ndarray:
    mask = np.arange(len(scores)) >= len(scores) - width
    return _positive(np.where(mask, np.maximum(scores, 0.0), 0.0))


def x10(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    near = distance <= np.median(distance)
    far = ~near
    positive = np.maximum(scores, 0.0)
    near_values = positive * near
    far_values = positive * far
    near_norm = _positive(near_values) if near_values.sum() > 0 else near_values
    far_norm = _positive(far_values) if far_values.sum() > 0 else far_values
    return 0.7 * near_norm + 0.3 * far_norm


def x11(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    return 0.5 * _local(scores) + 0.5 * x06(scores, distance)


def x12(scores: np.ndarray, distance: np.ndarray) -> np.ndarray:
    values = np.maximum(scores, 0.0)
    keep = max(1, len(scores) // 4)
    if len(scores) > keep:
        drop = np.argsort(values)[:-keep]
        values = values.copy()
        values[drop] = 0.0
    return _positive(values)


VARIANTS: dict[str, Formula] = {
    "X05": x05, "X06": x06, "X07": x07, "X08": x08,
    "X09": x09, "X10": x10, "X11": x11, "X12": x12,
}
COMPLEXITY = {key: "O(n)" for key in VARIANTS} | {"X12": "O(n log n)"}
COMPLEXITY_RANK = {"O(n)": 1, "O(n log n)": 2}


def distance(n: int) -> np.ndarray:
    return np.arange(n - 1, -1, -1, dtype=float)


def apply(formula: Formula, scores: np.ndarray, dist: np.ndarray | None = None) -> np.ndarray:
    dist = distance(len(scores)) if dist is None else dist
    weights = np.asarray(formula(scores.astype(float), dist.astype(float)), dtype=float)
    if weights.shape != scores.shape:
        raise ValueError("shape mismatch")
    return weights


def stable(weights: np.ndarray) -> bool:
    return bool(np.isfinite(weights).all() and np.abs(weights).sum() <= 1.000001)


def record(passed: bool, **metrics: Any) -> dict[str, Any]:
    return {"passed": bool(passed), "metrics": metrics}


def evaluate(formula: Formula, variant: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}

    w = apply(formula, np.zeros(8))
    out["S01"] = record(stable(w), l1=float(np.abs(w).sum()))

    w = apply(formula, np.linspace(-5.0, -0.1, 8))
    out["S02"] = record(stable(w) and np.abs(w).sum() > 1e-6, l1=float(np.abs(w).sum()))

    scores = np.zeros(8); scores[3] = 5.0
    w = apply(formula, scores)
    out["S03"] = record(stable(w) and int(np.argmax(w)) == 3 and abs(w[3]) >= 0.5, target_mass=float(abs(w[3])))

    scores = np.zeros(8); scores[3] = -5.0
    w = apply(formula, scores)
    out["S04"] = record(stable(w) and w[3] < 0 and abs(w[3]) >= 0.4, target_weight=float(w[3]))

    base = np.array([0.8, -0.4, 0.2, 1.1, -0.7, 0.5, -0.2, 0.1])
    perturbed = base.copy(); perturbed[3] += 0.01
    delta = float(np.linalg.norm(apply(formula, perturbed) - apply(formula, base)))
    out["S05"] = record(0.0 < delta < 0.1, l2_delta=delta)

    base_w = apply(formula, base)
    for sid, scale in (("S06", 0.25), ("S07", 4.0), ("S08", 16.0)):
        delta = float(np.linalg.norm(apply(formula, base * scale) - base_w))
        out[sid] = record(delta <= 1e-8, l2_from_unscaled=delta)

    near = np.zeros(16); near[-1] = 5.0
    far = np.zeros(16); far[0] = 5.0
    near_mass = float(abs(apply(formula, near)[-1]))
    far_mass = float(abs(apply(formula, far)[0]))
    out["S09"] = record(abs(near_mass - far_mass) <= 0.05, near_mass=near_mass, far_mass=far_mass)

    masses = {}
    for n in (16, 32, 64, 128, 256):
        scores = np.zeros(n); scores[0] = 4.0
        masses[str(n)] = float(abs(apply(formula, scores)[0]))
    ratio = masses["256"] / (masses["16"] + EPS)
    out["S10"] = record(ratio >= 0.8, retained_ratio=ratio, target_mass=masses)

    base = np.zeros(16); base[0] = 4.0
    injected = np.concatenate([base, np.full(240, 0.1)])
    before = float(abs(apply(formula, base)[0])); after = float(abs(apply(formula, injected)[0]))
    ratio = after / (before + EPS)
    out["S11"] = record(ratio >= 0.8, retained_ratio=ratio, before=before, after=after)

    scores = np.array([0.1, -0.2, 1.3, 0.4, -0.5, 1.3, 0.2, -0.1])
    w = apply(formula, scores, np.zeros(8))
    delta = float(abs(w[2] - w[5]))
    out["S12"] = record(delta <= 1e-10, duplicate_delta=delta)

    scores = np.zeros(32); scores[0] = 4.0
    mass = float(abs(apply(formula, scores)[0]))
    out["S13"] = record(mass >= 0.25, far_target_mass=mass)

    scores = np.zeros(16); scores[0] = 5.0; scores[-1] = 4.5
    w = apply(formula, scores)
    far_mass, local_mass = float(abs(w[0])), float(abs(w[-1]))
    out["S14"] = record(far_mass >= 0.25 and local_mass >= 0.25, far_mass=far_mass, local_mass=local_mass)

    scores = np.zeros(8); scores[2] = 5.0; scores[5] = -5.0
    w = apply(formula, scores)
    out["S15"] = record(w[2] >= 0.25 and w[5] <= -0.25, positive_weight=float(w[2]), negative_weight=float(w[5]))

    scores = np.ones(8); scores[4] = 1e6
    w = apply(formula, scores)
    out["S16"] = record(stable(w) and int(np.argmax(np.abs(w))) == 4, l1=float(np.abs(w).sum()), target_mass=float(abs(w[4])))

    prefix = np.array([0.2, -0.1, 0.7, 1.2, -0.4, 0.3])
    future_a = np.array([100.0, -100.0]); future_b = np.array([-1e6, 1e6])
    prefix_a = apply(formula, np.concatenate([prefix, future_a])[:len(prefix)])
    prefix_b = apply(formula, np.concatenate([prefix, future_b])[:len(prefix)])
    causal_delta = float(np.linalg.norm(prefix_a - prefix_b))
    out["S17"] = record(causal_delta <= 1e-12, causal_prefix_delta=causal_delta)

    scores = np.array([1e-300, -1e-300, 2e-300, -2e-300, 0.0, 1e-300, 0.0, -1e-300])
    w = apply(formula, scores)
    out["S18"] = record(stable(w), l1=float(np.abs(w).sum()))

    scores = np.array([-0.9, 0.4, -0.1, 1.2, -0.7, 0.8, -0.2, 0.3, -1.1, 0.6, -0.4, 0.2])
    w = apply(formula, scores)
    sparsity = float(np.mean(np.abs(w) <= 1e-12))
    out["S19"] = record(sparsity >= 0.25, sparsity=sparsity)

    scores = np.array([1.2, 0.9, 0.7, 0.6, 0.2, 0.1, -0.1, -0.2, 0.8, 0.4, 0.3, 0.2, 0.1, -0.3, 0.5, 0.6])
    w = apply(formula, scores)
    far_mass = float(np.abs(w[:4]).sum())
    out["S20"] = record(far_mass >= 0.20, far_quartile_mass=far_mass)

    out["S21"] = record(COMPLEXITY[variant] == "O(n)", declared_complexity=COMPLEXITY[variant])

    scores = np.array([0.2, -0.5, 1.0, 0.7, -0.1, 0.3, -0.4, 0.9])
    w = apply(formula, scores, distance(8))
    out["S22"] = record(stable(w), stateless=True, fixed_shape=w.shape == scores.shape, accepts_distance=True)
    return out


def phi(errors_a: list[int], errors_b: list[int]) -> float | None:
    a = np.asarray(errors_a, dtype=float); b = np.asarray(errors_b, dtype=float)
    if a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def benchmark(formula: Formula) -> float:
    scores = np.linspace(-1.0, 1.0, 256)
    dist = distance(256)
    for _ in range(100):
        formula(scores, dist)
    samples = []
    for _ in range(9):
        start = time.perf_counter_ns()
        for _ in range(1000):
            formula(scores, dist)
        samples.append((time.perf_counter_ns() - start) / 1000 / 1000)
    return float(np.median(samples))


def main() -> None:
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    if prereg["variants"] != list(VARIANTS) or prereg["n_static_cells"] != 176:
        raise ValueError("pre-registration does not match implementation")
    per_variant = {variant: evaluate(formula, variant) for variant, formula in VARIANTS.items()}
    ids = [f"S{i:02d}" for i in range(1, 23)]
    passed = {v: [bool(per_variant[v][sid]["passed"]) for sid in ids] for v in VARIANTS}
    runtime = {v: benchmark(fn) for v, fn in VARIANTS.items()}

    individual: dict[str, Any] = {}
    for variant in VARIANTS:
        pass_count = sum(passed[variant])
        unique = sum(
            passed[variant][i] and not any(passed[other][i] for other in VARIANTS if other != variant)
            for i in range(22)
        )
        control_rescue = 0 if variant == "X05" else sum(
            passed[variant][i] and not passed["X05"][i] for i in range(22)
        )
        individual[variant] = {
            "pass_count": pass_count,
            "pass_rate": pass_count / 22,
            "failed_conditions": [sid for sid, ok in zip(ids, passed[variant]) if not ok],
            "unique_rescue_count": unique,
            "unique_rescue_rate": unique / 22,
            "control_rescue_count": control_rescue,
            "declared_complexity": COMPLEXITY[variant],
            "median_runtime_us_n256": runtime[variant],
        }

    pairwise: dict[str, Any] = {}
    for i in VARIANTS:
        pairwise[i] = {}
        for j in VARIANTS:
            j_fail = [k for k in range(22) if not passed[j][k]]
            rescue = None if not j_fail else sum(passed[i][k] for k in j_fail) / len(j_fail)
            pairwise[i][j] = {
                "p_i_pass_given_j_fails": rescue,
                "raw_rescue_count": None if not j_fail else sum(passed[i][k] for k in j_fail),
                "j_fail_count": len(j_fail),
                "error_phi": phi([int(not x) for x in passed[i]], [int(not x) for x in passed[j]]),
            }

    kill = {}
    for variant in [f"X{i:02d}" for i in range(6, 13)]:
        correlations = [
            pairwise[variant][other]["error_phi"]
            for other in [f"X{i:02d}" for i in range(6, 13)] if other != variant
            if pairwise[variant][other]["error_phi"] is not None
        ]
        conditions = {
            "worse_pass_rate_than_X05": individual[variant]["pass_rate"] < individual["X05"]["pass_rate"],
            "no_S17_S18_advantage": not any(per_variant[variant][sid]["passed"] and not per_variant["X05"][sid]["passed"] for sid in ("S17", "S18")),
            "unique_rescue_zero": individual[variant]["unique_rescue_count"] == 0,
            "high_error_correlation": bool(correlations) and max(correlations) >= 0.90,
            "higher_declared_cost_than_X05": COMPLEXITY_RANK[COMPLEXITY[variant]] > COMPLEXITY_RANK[COMPLEXITY["X05"]],
        }
        kill[variant] = {"exclude": all(conditions.values()), "conditions": conditions, "max_error_phi": max(correlations) if correlations else None}

    output = {
        "experiment_id": prereg["experiment_id"],
        "evidence_class": prereg["evidence_class"],
        "n_variants": 8,
        "n_conditions": 22,
        "n_cells": 176,
        "individual": individual,
        "pairwise_8x8": pairwise,
        "pairwise_softmaxfree_7x7": {i: {j: pairwise[i][j] for j in [f"X{k:02d}" for k in range(6, 13)]} for i in [f"X{k:02d}" for k in range(6, 13)]},
        "kill_rule": kill,
        "per_cell": per_variant,
        "interpretation": "Static formula capability and complementarity only; no predictive superiority claim.",
    }
    RESULT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"individual": individual, "kill_rule": kill}, indent=2))


if __name__ == "__main__":
    main()
