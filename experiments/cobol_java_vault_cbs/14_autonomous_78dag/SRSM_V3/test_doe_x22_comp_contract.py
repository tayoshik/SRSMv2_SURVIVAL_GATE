import json
import unittest
from pathlib import Path

from derive_x22_comp_stage1 import SOURCE, derive
from check_x22_comp_stage2_readiness import readiness


HERE = Path(__file__).resolve().parent


class DoeX22CompContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.charter = json.loads(
            (HERE / "DOE_X22_COMP_RESEARCH_CHARTER.json").read_text(encoding="utf-8")
        )
        cls.stage2 = json.loads(
            (HERE / "DOE_X22_COMP_STAGE2_PREREG.json").read_text(encoding="utf-8")
        )
        cls.derived = derive(json.loads(SOURCE.read_text(encoding="utf-8")))

    def test_charter_fixes_control_candidates_metrics_and_stages(self):
        self.assertEqual(self.charter["comparison_group"]["control"], "X05")
        self.assertEqual(
            self.charter["comparison_group"]["candidates"],
            ["X06", "X07", "X08", "X09", "X10", "X11", "X12"],
        )
        self.assertEqual(set(self.charter["primary_metrics"]), {"M1", "M2", "M3", "M4", "M5"})
        self.assertEqual([stage["stage"] for stage in self.charter["stages"]], [1, 2, 3, 4])

    def test_stage1_failure_and_rescue_sets_are_reproducible(self):
        self.assertEqual(
            self.derived["F05"],
            ["S04", "S06", "S07", "S08", "S10", "S11", "S15", "S19"],
        )
        self.assertEqual(self.derived["failure_rescue_rate_FRR"]["X07"]["value"], 0.75)
        self.assertEqual(self.derived["failure_rescue_rate_FRR"]["X09"]["value"], 0.75)
        self.assertEqual(self.derived["unique_rescue_UR"]["X07"]["conditions"], ["S15"])
        self.assertEqual(self.derived["unique_rescue_UR"]["X09"]["conditions"], ["S11"])

    def test_stage2_keeps_all_survivors_and_records_redundancy(self):
        self.assertEqual(
            self.derived["static_survivors"],
            ["X06", "X07", "X08", "X09", "X10", "X11", "X12"],
        )
        classes = self.derived["identical_rescue_region_classes"]
        self.assertIn(["X06", "X10", "X11", "X12"], [item["candidates"] for item in classes])

    def test_stage2_preregisters_dynamic_complementarity_without_results(self):
        self.assertFalse(self.stage2["results_observed"])
        self.assertEqual(self.stage2["comparison_group"]["control"], "X05")
        self.assertEqual(
            self.stage2["comparison_group"]["candidates"],
            ["X06", "X07", "X08", "X09", "X10", "X11", "X12"],
        )
        self.assertEqual(
            set(self.stage2["primary_metrics"]),
            {
                "M1_dynamic_FRR",
                "M2_dynamic_UR",
                "M3_rescue_set_Jaccard",
                "M4_error_correlation",
                "M5_incremental_portfolio_gain",
            },
        )
        self.assertEqual(
            {gate["gate"] for gate in self.stage2["required_pre_run_gates"]},
            {"V3-03", "V3-04", "V3-05", "V3-06", "X22-05"},
        )
        self.assertTrue(all(gate["status"] == "PENDING" for gate in self.stage2["required_pre_run_gates"]))

    def test_stage2_readiness_fails_closed(self):
        result = readiness()
        self.assertFalse(result["ready"])
        self.assertEqual(result["execution_decision"], "BLOCK_RUN")
        self.assertEqual(
            {item["gate"] for item in result["gate_blockers"]},
            {"V3-03", "V3-04", "V3-05", "V3-06", "X22-05"},
        )
        self.assertIn("meaningful_FRR_threshold", result["unfrozen_parameters"])
        self.assertIn("benchmark_manifest_sha256", result["unfrozen_parameters"])


if __name__ == "__main__":
    unittest.main()
