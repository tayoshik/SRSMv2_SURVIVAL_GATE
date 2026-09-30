#!/usr/bin/env python3
import json
import unittest
from pathlib import Path

from context_controller import route


HERE = Path(__file__).resolve().parent


class ContextControllerTest(unittest.TestCase):
    def test_frozen_scenarios(self) -> None:
        records = [json.loads(line) for line in (HERE / "validation_scenarios.jsonl").read_text(encoding="utf-8").splitlines() if line]
        for record in records:
            with self.subTest(record["query_id"]):
                result = route(record)
                self.assertEqual(record["expected_context_mode"], result["context_mode"])
                self.assertEqual(record["expected_p3_bc"], result.get("bundling_completeness"))

    def test_incomplete_dependency_evidence_routes_open(self) -> None:
        result = route({
            "query_id": "unknown-dependency-set",
            "dependency_evidence_complete": False,
            "decision_critical_dependencies": [],
            "local_context_nodes": ["A.cob"],
            "p3_context_nodes": ["A.cob"],
            "risk_level": "HIGH",
        })
        self.assertEqual("OPEN", result["context_mode"])
        self.assertTrue(result["safety_policy"]["independent_cross_verification"])

    def test_unavailable_required_node_routes_open(self) -> None:
        result = route({
            "query_id": "unavailable-dependency",
            "dependency_evidence_complete": True,
            "decision_critical_dependencies": [{
                "node": "MISSING.cob", "relation": "CALL",
                "available_for_closure": False, "evidence": ["static-analysis"],
            }],
            "local_context_nodes": ["A.cob"],
            "p3_context_nodes": ["A.cob"],
            "risk_level": "MEDIUM",
        })
        self.assertEqual("OPEN", result["context_mode"])
        self.assertEqual(["MISSING.cob"], result["missing_dependencies"])

    def test_closure_uses_feasible_local_base(self) -> None:
        result = route({
            "query_id": "local-base-feasible",
            "dependency_evidence_complete": True,
            "decision_critical_dependencies": [
                {"node": "ALREADY_LOCAL.cpy", "relation": "COPYBOOK", "available_for_closure": False},
                {"node": "REMOTE.cob", "relation": "CALL", "available_for_closure": True},
            ],
            "local_context_nodes": ["TARGET.cob", "ALREADY_LOCAL.cpy"],
            "p3_context_nodes": ["TARGET.cob"],
            "risk_level": "MEDIUM",
        })
        self.assertEqual("CLOSURE", result["context_mode"])
        self.assertEqual("LOCAL", result["base_mode"])

    def test_deterministic_bypass(self) -> None:
        result = route({
            "query_id": "deterministic",
            "deterministic_semantics_closed": True,
            "dependency_evidence_complete": True,
            "risk_level": "LOW",
        })
        self.assertEqual("DETERMINISTIC", result["execution_path"])
        self.assertIsNone(result["context_mode"])

    def test_duplicate_dependency_rejected(self) -> None:
        query = {
            "query_id": "duplicate",
            "dependency_evidence_complete": True,
            "local_context_nodes": [],
            "p3_context_nodes": [],
            "decision_critical_dependencies": [
                {"node": "A", "relation": "CALL"},
                {"node": "A", "relation": "COPYBOOK"},
            ],
        }
        with self.assertRaisesRegex(ValueError, "duplicate nodes"):
            route(query)


if __name__ == "__main__":
    unittest.main()
