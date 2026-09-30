#!/usr/bin/env python3
"""Reference router, arbiter, and complementarity metrics for SRSM-X22.

This module routes logical roles. It does not claim that the proposed neural
specialists exist or outperform a baseline. Registry status is returned with
every route so a proposed specialist cannot be mistaken for an executable one.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
REGISTRY_PATH = HERE / "X22_SPECIALIST_REGISTRY.json"
SOFTMAX_CONTROL_ID = "X05"
SOFTMAXFREE_IDS = {f"X{i:02d}" for i in range(6, 13)}
DISPOSITIONS = {
    "ACCEPT", "REJECT", "OPEN", "NEEDS_CLOSURE", "NEEDS_CROSS_CHECK",
    "CONTRADICTION_BETWEEN_EXPERTS",
}


def load_registry() -> dict[str, dict[str, Any]]:
    document = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    specialists = document["specialists"]
    by_id = {item["id"]: item for item in specialists}
    if len(specialists) != 22 or len(by_id) != 22:
        raise ValueError("X22 registry must contain exactly 22 unique specialists")
    expected = {f"X{i:02d}" for i in range(1, 23)}
    if set(by_id) != expected:
        raise ValueError("X22 registry IDs must be contiguous X01..X22")
    if by_id[SOFTMAX_CONTROL_ID].get("mechanism_family") != "SOFTMAX_CONTROL":
        raise ValueError("X05 must be the Softmax control")
    registered_softmaxfree = {
        specialist_id for specialist_id, item in by_id.items()
        if item.get("mechanism_family") == "SOFTMAXFREE"
    }
    if registered_softmaxfree != SOFTMAXFREE_IDS:
        raise ValueError("SoftmaxFree logical types must be exactly X06..X12")
    if any(not by_id[specialist_id].get("primary_formula_id") for specialist_id in SOFTMAXFREE_IDS):
        raise ValueError("every SoftmaxFree logical type requires a primary_formula_id")
    return by_id


def route_specialists(features: dict[str, Any], max_workers: int = 4) -> dict[str, Any]:
    """Select 2-4 worker roles plus X22 from static query features."""
    if not 1 <= max_workers <= 6:
        raise ValueError("max_workers must be between 1 and 6")
    registry = load_registry()
    context_mode = str(features.get("context_mode", "OPEN"))
    context_map = {
        "LOCAL": "X01", "CLOSURE": "X02", "P3_BUNDLED": "X03", "OPEN": "X21",
    }
    if context_mode not in context_map:
        raise ValueError("context_mode must be LOCAL, CLOSURE, P3_BUNDLED, or OPEN")

    ranked: list[tuple[int, str, str]] = []

    def add(priority: int, specialist_id: str, reason: str) -> None:
        if not any(item[1] == specialist_id for item in ranked):
            ranked.append((priority, specialist_id, reason))

    add(100, context_map[context_mode], f"context_mode={context_mode}")
    add(95, "X21", "OPEN and unsupported-certainty guard")

    family = str(features.get("error_family", "")).upper()
    family_map = {
        "WRONG_CONDITION": "X13", "CONDITION": "X13",
        "WRONG_TARGET": "X14", "WRONG_CONTROL_TARGET": "X14", "TARGET": "X14",
        "WRONG_SOURCE": "X15", "DATA_LINEAGE": "X15", "SOURCE": "X15",
        "OPERAND_REVERSAL": "X16", "WRONG_OPCODE": "X16", "ARITHMETIC": "X16",
    }
    if family in family_map:
        add(90, family_map[family], f"error_family={family}")

    if features.get("long_range_dependency"):
        add(85, "X04", "long-range decision-critical dependency")
        add(76, "X10", "near/far evidence-budget risk")
    if features.get("position_risk"):
        add(80, "X09", "position sensitivity flagged")
    if int(features.get("sequence_length", 0)) > int(features.get("length_threshold", 1500)):
        add(79, "X11", "sequence length exceeds declared threshold")
    if features.get("distractor_risk"):
        add(78, "X12", "irrelevant-context or distractor risk")
    if features.get("cross_file"):
        add(84, "X17", "cross-file consistency required")
    if features.get("dependency_evidence_complete") is False:
        add(92, "X18", "dependency set is incomplete")
    if features.get("migration_divergence"):
        add(84, "X19", "COBOL-Java graph comparison required")
    if features.get("runtime_evidence"):
        add(83, "X20", "runtime evidence is relevant")

    # Attention variants are admitted only inside an explicitly identified DOE.
    if features.get("attention_experiment"):
        add(70, SOFTMAX_CONTROL_ID, "Softmax control requested")
        candidate = str(features.get("attention_candidate", "X08"))
        if candidate not in SOFTMAXFREE_IDS:
            raise ValueError("attention_candidate must be a SoftmaxFree logical type X06..X12")
        add(71, candidate, "pre-registered attention candidate requested")

    workers = sorted(ranked, key=lambda item: (-item[0], item[1]))[:max_workers]
    selected = []
    for _, specialist_id, reason in workers:
        spec = registry[specialist_id]
        selected.append({
            "id": specialist_id,
            "name": spec["name"],
            "group": spec["group"],
            "tier": spec["tier"],
            "status": spec["status"],
            "reason": reason,
        })
    selected.append({
        "id": "X22", "name": registry["X22"]["name"],
        "group": registry["X22"]["group"], "tier": 3,
        "status": registry["X22"]["status"], "reason": "portfolio arbitration",
    })
    return {
        "selected": selected,
        "worker_count": len(workers),
        "all_22_executed": False,
        "contains_proposed_roles": any(item["status"].startswith("PROPOSED") for item in selected),
    }


def arbitrate(
    outputs: list[dict[str, Any]],
    *,
    deterministic_verdict: str = "UNKNOWN",
    risk_level: str = "MEDIUM",
    cross_verified: bool = False,
) -> dict[str, Any]:
    """Apply the non-majority X22 reference policy."""
    registry = load_registry()
    if deterministic_verdict not in {"PASS", "FAIL", "UNKNOWN"}:
        raise ValueError("deterministic_verdict must be PASS, FAIL, or UNKNOWN")
    if risk_level not in {"LOW", "MEDIUM", "HIGH", "MIGRATION_BOUNDARY"}:
        raise ValueError("invalid risk_level")
    if not outputs:
        return {"disposition": "OPEN", "reason": "no specialist output", "candidate_id": None}

    normalized = []
    for output in outputs:
        specialist_id = str(output.get("specialist_id", ""))
        disposition = str(output.get("disposition", ""))
        if specialist_id not in registry or specialist_id == "X22":
            raise ValueError(f"invalid worker specialist_id: {specialist_id}")
        if disposition not in DISPOSITIONS:
            raise ValueError(f"invalid disposition: {disposition}")
        confidence = float(output.get("confidence", 0.0))
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be in [0,1]")
        evidence = output.get("evidence", [])
        if disposition in {"ACCEPT", "REJECT"} and not evidence:
            raise ValueError("decisive specialist output requires evidence")
        if disposition == "ACCEPT" and not str(output.get("candidate_id", "")).strip():
            raise ValueError("ACCEPT requires a non-empty candidate_id")
        normalized.append({**output, "specialist_id": specialist_id, "disposition": disposition})

    dispositions = {item["disposition"] for item in normalized}
    if "NEEDS_CLOSURE" in dispositions:
        return {"disposition": "NEEDS_CLOSURE", "reason": "at least one routed specialist identified missing required context", "candidate_id": None}
    if "CONTRADICTION_BETWEEN_EXPERTS" in dispositions:
        return {"disposition": "CONTRADICTION_BETWEEN_EXPERTS", "reason": "a specialist explicitly reported contradiction", "candidate_id": None}
    if "NEEDS_CROSS_CHECK" in dispositions:
        return {"disposition": "NEEDS_CROSS_CHECK", "reason": "at least one specialist requested independent checking", "candidate_id": None}

    accepts = [item for item in normalized if item["disposition"] == "ACCEPT"]
    rejects = [item for item in normalized if item["disposition"] == "REJECT"]
    open_guard = any(item["specialist_id"] == "X21" and item["disposition"] == "OPEN" for item in normalized)
    accepted_candidates = {item.get("candidate_id") for item in accepts}
    if len(accepted_candidates) > 1 or (accepts and rejects) or (accepts and open_guard):
        return {"disposition": "CONTRADICTION_BETWEEN_EXPERTS", "reason": "specialists disagree on candidate validity or identity", "candidate_id": None}

    if deterministic_verdict == "FAIL":
        return {"disposition": "REJECT", "reason": "deterministic verification failed", "candidate_id": None}
    if rejects:
        return {"disposition": "REJECT", "reason": "evidence-backed specialist rejection with no competing acceptance", "candidate_id": None}
    if not accepts:
        return {"disposition": "OPEN", "reason": "no evidence-backed candidate acceptance", "candidate_id": None}

    candidate_id = next(iter(accepted_candidates))
    if risk_level in {"HIGH", "MIGRATION_BOUNDARY"} and not cross_verified:
        return {"disposition": "NEEDS_CROSS_CHECK", "reason": "risk policy requires independent cross verification", "candidate_id": candidate_id}
    if deterministic_verdict != "PASS":
        return {"disposition": "NEEDS_CROSS_CHECK", "reason": "candidate has not passed deterministic verification", "candidate_id": candidate_id}
    return {"disposition": "ACCEPT", "reason": "specialist evidence agrees and required verification passed", "candidate_id": candidate_id}


def _phi(xs: list[int], ys: list[int]) -> float | None:
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    var_x = sum((x - mean_x) ** 2 for x in xs)
    var_y = sum((y - mean_y) ** 2 for y in ys)
    if var_x == 0 or var_y == 0:
        return None
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / math.sqrt(var_x * var_y)


def complementarity_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute retrospective oracle metrics from boolean per-case correctness."""
    if not cases:
        raise ValueError("at least one case is required")
    specialists = sorted({sid for case in cases for sid in case["outcomes"]})
    if any(set(case["outcomes"]) != set(specialists) for case in cases):
        raise ValueError("every case must contain the same specialist IDs")
    if any(not isinstance(value, bool) for case in cases for value in case["outcomes"].values()):
        raise ValueError("outcomes must contain boolean correctness values")
    vectors = {sid: [bool(case["outcomes"][sid]) for case in cases] for sid in specialists}
    n = len(cases)
    individual = {}
    for sid in specialists:
        unique = sum(
            vectors[sid][index] and not any(vectors[other][index] for other in specialists if other != sid)
            for index in range(n)
        )
        full_coverage = sum(any(vectors[other][index] for other in specialists) for index in range(n))
        without = sum(any(vectors[other][index] for other in specialists if other != sid) for index in range(n))
        individual[sid] = {
            "quality": sum(vectors[sid]) / n,
            "unique_coverage_count": unique,
            "leave_one_out_incremental_coverage": (full_coverage - without) / n,
        }

    pairwise = {}
    for i in specialists:
        pairwise[i] = {}
        for j in specialists:
            j_wrong = [index for index in range(n) if not vectors[j][index]]
            rescue = None if not j_wrong else sum(vectors[i][index] for index in j_wrong) / len(j_wrong)
            pairwise[i][j] = {
                "p_i_correct_given_j_wrong": rescue,
                "error_phi": _phi([int(not x) for x in vectors[i]], [int(not y) for y in vectors[j]]),
            }
    return {
        "n_cases": n,
        "specialists": specialists,
        "individual": individual,
        "pairwise": pairwise,
        "oracle_portfolio_coverage": sum(any(vectors[sid][i] for sid in specialists) for i in range(n)) / n,
        "scope_note": "retrospective oracle diagnostic; not a deployable arbiter estimate",
    }


def apply_kill_rule(
    metrics: dict[str, Any],
    specialist_id: str,
    *,
    min_quality: float,
    min_rescue: float,
    max_unique_coverage_count: int = 0,
) -> dict[str, Any]:
    individual = metrics["individual"][specialist_id]
    rescues = [
        value["p_i_correct_given_j_wrong"]
        for other, value in metrics["pairwise"][specialist_id].items()
        if other != specialist_id and value["p_i_correct_given_j_wrong"] is not None
    ]
    max_rescue = max(rescues, default=0.0)
    criteria = {
        "quality_below_minimum": individual["quality"] < min_quality,
        "rescue_below_minimum": max_rescue < min_rescue,
        "unique_coverage_at_or_below_limit": individual["unique_coverage_count"] <= max_unique_coverage_count,
    }
    return {
        "specialist_id": specialist_id,
        "exclude": all(criteria.values()),
        "criteria": criteria,
        "max_pairwise_rescue": max_rescue,
    }
