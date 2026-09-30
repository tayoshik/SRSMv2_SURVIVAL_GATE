#!/usr/bin/env python3
"""Deterministic context router for the SRSM-v3 architecture prototype.

The controller does not infer semantic dependencies. It consumes dependencies
that have already been established by a parser, static analysis, an executable
oracle, or another cited source. This keeps routing policy separate from the
evidence used to define the Bundling Completeness denominator.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CONTEXT_MODES = {"LOCAL", "P3_BUNDLED", "CLOSURE", "OPEN"}
RISK_LEVELS = {"LOW", "MEDIUM", "HIGH", "MIGRATION_BOUNDARY"}


@dataclass(frozen=True)
class Dependency:
    node: str
    relation: str
    available_for_closure: bool
    evidence: tuple[str, ...]

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Dependency":
        node = str(value.get("node", "")).strip()
        relation = str(value.get("relation", "")).strip()
        if not node or not relation:
            raise ValueError("each dependency requires non-empty node and relation")
        evidence = tuple(str(item) for item in value.get("evidence", []))
        return cls(
            node=node,
            relation=relation,
            available_for_closure=bool(value.get("available_for_closure", False)),
            evidence=evidence,
        )


def _unique_nodes(values: list[Any], field: str) -> set[str]:
    nodes = [str(value).strip() for value in values]
    if any(not node for node in nodes):
        raise ValueError(f"{field} contains an empty node")
    if len(nodes) != len(set(nodes)):
        raise ValueError(f"{field} contains duplicate nodes")
    return set(nodes)


def _safety_policy(risk_level: str) -> dict[str, Any]:
    if risk_level == "LOW":
        return {
            "canonical_contract": True,
            "lightweight_verifier": False,
            "independent_cross_verification": False,
        }
    if risk_level == "MEDIUM":
        return {
            "canonical_contract": True,
            "lightweight_verifier": True,
            "independent_cross_verification": False,
        }
    return {
        "canonical_contract": True,
        "lightweight_verifier": True,
        "independent_cross_verification": True,
    }


def route(query: dict[str, Any]) -> dict[str, Any]:
    """Return one auditable routing decision for a semantic query."""
    query_id = str(query.get("query_id", "")).strip()
    if not query_id:
        raise ValueError("query_id is required")

    risk_level = str(query.get("risk_level", "MEDIUM")).upper()
    if risk_level not in RISK_LEVELS:
        raise ValueError(f"risk_level must be one of {sorted(RISK_LEVELS)}")

    local_nodes = _unique_nodes(query.get("local_context_nodes", []), "local_context_nodes")
    p3_nodes = _unique_nodes(query.get("p3_context_nodes", []), "p3_context_nodes")
    dependencies = [Dependency.from_dict(item) for item in query.get("decision_critical_dependencies", [])]
    dependency_nodes = {dep.node for dep in dependencies}
    if len(dependency_nodes) != len(dependencies):
        raise ValueError("decision_critical_dependencies contains duplicate nodes")

    safety = _safety_policy(risk_level)
    provenance = sorted({ref for dep in dependencies for ref in dep.evidence})

    if bool(query.get("deterministic_semantics_closed", False)):
        return {
            "query_id": query_id,
            "execution_path": "DETERMINISTIC",
            "context_mode": None,
            "reason": "exact semantics are already closed by deterministic evidence",
            "evidence_confidence": "VERIFIED_INPUT",
            "safety_policy": safety,
            "provenance": provenance,
        }

    evidence_complete = bool(query.get("dependency_evidence_complete", False))
    if not evidence_complete:
        return {
            "query_id": query_id,
            "execution_path": "RESIDUAL",
            "context_mode": "OPEN",
            "reason": "the decision-critical dependency set is not complete",
            "evidence_confidence": "INSUFFICIENT_EVIDENCE",
            "bundling_completeness": None,
            "missing_dependencies": sorted(dependency_nodes - p3_nodes),
            "safety_policy": safety,
            "provenance": provenance,
        }

    required_count = len(dependency_nodes)
    local_captured = dependency_nodes & local_nodes
    p3_captured = dependency_nodes & p3_nodes
    missing_from_local = dependency_nodes - local_nodes
    local_bc = 1.0 if required_count == 0 else len(local_captured) / required_count
    p3_bc = 1.0 if required_count == 0 else len(p3_captured) / required_count
    missing_from_p3 = dependency_nodes - p3_nodes
    closure_available = {dep.node for dep in dependencies if dep.available_for_closure}
    relation_counts = dict(sorted(Counter(dep.relation for dep in dependencies).items()))

    metrics = {
        "required_dependency_count": required_count,
        "local_bundling_completeness": local_bc,
        "p3_bundling_completeness": p3_bc,
        "cross_partition_dependency_count": len(missing_from_p3),
        "relation_counts": relation_counts,
    }

    if required_count == 0 or local_bc == 1.0:
        mode = "LOCAL"
        reason = "source-local evidence contains every decision-critical dependency"
        selected_nodes = local_nodes
        base_mode = "LOCAL"
    elif p3_bc == 1.0:
        mode = "P3_BUNDLED"
        reason = "P3 internalizes every decision-critical dependency"
        selected_nodes = p3_nodes
        base_mode = "P3"
    elif missing_from_local <= closure_available or missing_from_p3 <= closure_available:
        mode = "CLOSURE"
        local_cost = query.get("local_closure_context_bytes")
        p3_cost = query.get("p3_closure_context_bytes")
        local_feasible = missing_from_local <= closure_available
        p3_feasible = missing_from_p3 <= closure_available
        use_p3 = p3_feasible and not local_feasible
        if local_feasible and p3_feasible and (
            isinstance(local_cost, (int, float))
            and isinstance(p3_cost, (int, float))
            and p3_cost < local_cost
        ):
            use_p3 = True
        base_mode = "P3" if use_p3 else "LOCAL"
        base_nodes = p3_nodes if use_p3 else local_nodes
        selected_nodes = base_nodes | dependency_nodes
        reason = "explicit closure supplies decision-critical dependencies outside the selected base context"
    else:
        mode = "OPEN"
        reason = "one or more decision-critical dependencies are unavailable for closure"
        selected_nodes = local_nodes
        base_mode = "LOCAL"

    assert mode in CONTEXT_MODES
    return {
        "query_id": query_id,
        "execution_path": "RESIDUAL",
        "context_mode": mode,
        "base_mode": base_mode,
        "reason": reason,
        "evidence_confidence": "VERIFIED_INPUT",
        "bundling_completeness": p3_bc,
        "coupling": metrics,
        "selected_context_nodes": sorted(selected_nodes),
        "missing_dependencies": sorted(dependency_nodes - selected_nodes),
        "safety_policy": safety,
        "output_contract": {
            "candidate_required": mode != "OPEN",
            "evidence_required": True,
            "confidence_required": True,
            "allowed_dispositions": ["VERIFIED", "CONTRADICTED", "OPEN"],
        },
        "provenance": provenance,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", type=Path, help="JSON query contract")
    parser.add_argument("--output", type=Path, help="optional result path")
    args = parser.parse_args()
    result = route(json.loads(args.query.read_text(encoding="utf-8")))
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
