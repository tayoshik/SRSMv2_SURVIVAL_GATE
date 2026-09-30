#!/usr/bin/env python3
import unittest

from x22_portfolio import (
    apply_kill_rule,
    arbitrate,
    complementarity_metrics,
    load_registry,
    route_specialists,
)


class X22PortfolioTest(unittest.TestCase):
    def test_registry_has_22_unique_types(self) -> None:
        registry = load_registry()
        self.assertEqual(22, len(registry))
        self.assertEqual({f"X{i:02d}" for i in range(1, 23)}, set(registry))

    def test_registry_has_one_softmax_control_and_seven_softmaxfree_types(self) -> None:
        registry = load_registry()
        self.assertEqual("SOFTMAX_CONTROL", registry["X05"]["mechanism_family"])
        softmaxfree = {
            specialist_id for specialist_id, item in registry.items()
            if item.get("mechanism_family") == "SOFTMAXFREE"
        }
        self.assertEqual({f"X{i:02d}" for i in range(6, 13)}, softmaxfree)
        self.assertTrue(all(registry[item]["primary_formula_id"] for item in softmaxfree))

    def test_route_is_sparse_and_condition_aware(self) -> None:
        result = route_specialists({
            "context_mode": "CLOSURE",
            "error_family": "WRONG_CONDITION",
            "long_range_dependency": True,
            "cross_file": True,
            "dependency_evidence_complete": True,
        })
        ids = [item["id"] for item in result["selected"]]
        self.assertEqual(["X02", "X21", "X13", "X04", "X22"], ids)
        self.assertFalse(result["all_22_executed"])

    def test_attention_candidate_requires_explicit_experiment(self) -> None:
        ordinary = route_specialists({"context_mode": "LOCAL"})
        self.assertNotIn("X11", [item["id"] for item in ordinary["selected"]])
        experiment = route_specialists({
            "context_mode": "LOCAL", "attention_experiment": True,
            "attention_candidate": "X11",
        }, max_workers=4)
        ids = [item["id"] for item in experiment["selected"]]
        self.assertIn("X05", ids)
        self.assertIn("X11", ids)
        with self.assertRaisesRegex(ValueError, "X06..X12"):
            route_specialists({
                "context_mode": "LOCAL", "attention_experiment": True,
                "attention_candidate": "X13",
            })

    def test_arbiter_accepts_only_verified_agreement(self) -> None:
        outputs = [
            {"specialist_id":"X01","disposition":"ACCEPT","candidate_id":"C1","confidence":0.8,"evidence":["E1"]},
            {"specialist_id":"X13","disposition":"ACCEPT","candidate_id":"C1","confidence":0.7,"evidence":["E2"]},
        ]
        result = arbitrate(outputs, deterministic_verdict="PASS", risk_level="LOW")
        self.assertEqual("ACCEPT", result["disposition"])

    def test_arbiter_uses_disagreement_as_signal(self) -> None:
        outputs = [
            {"specialist_id":"X01","disposition":"ACCEPT","candidate_id":"C1","confidence":0.8,"evidence":["E1"]},
            {"specialist_id":"X13","disposition":"REJECT","candidate_id":"C1","confidence":0.7,"evidence":["E2"]},
        ]
        self.assertEqual("CONTRADICTION_BETWEEN_EXPERTS", arbitrate(outputs)["disposition"])

    def test_high_risk_requires_cross_check(self) -> None:
        outputs = [{"specialist_id":"X02","disposition":"ACCEPT","candidate_id":"C1","confidence":0.9,"evidence":["E1"]}]
        result = arbitrate(outputs, deterministic_verdict="PASS", risk_level="HIGH")
        self.assertEqual("NEEDS_CROSS_CHECK", result["disposition"])

    def test_accept_requires_candidate_identity(self) -> None:
        outputs = [{"specialist_id":"X02","disposition":"ACCEPT","confidence":0.9,"evidence":["E1"]}]
        with self.assertRaisesRegex(ValueError, "candidate_id"):
            arbitrate(outputs, deterministic_verdict="PASS", risk_level="LOW")

    def test_complementarity_and_kill_rule(self) -> None:
        cases = [
            {"case_id":"c1","outcomes":{"X01":True,"X02":False,"X03":False}},
            {"case_id":"c2","outcomes":{"X01":False,"X02":True,"X03":False}},
            {"case_id":"c3","outcomes":{"X01":True,"X02":True,"X03":False}},
            {"case_id":"c4","outcomes":{"X01":False,"X02":False,"X03":False}},
        ]
        metrics = complementarity_metrics(cases)
        self.assertEqual(0.75, metrics["oracle_portfolio_coverage"])
        self.assertEqual(1, metrics["individual"]["X01"]["unique_coverage_count"])
        self.assertEqual(0.5, metrics["pairwise"]["X01"]["X02"]["p_i_correct_given_j_wrong"])
        self.assertFalse(apply_kill_rule(metrics, "X01", min_quality=0.6, min_rescue=0.4)["exclude"])
        self.assertTrue(apply_kill_rule(metrics, "X03", min_quality=0.2, min_rescue=0.1)["exclude"])


if __name__ == "__main__":
    unittest.main()
