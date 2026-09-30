import json
import unittest
from pathlib import Path

from derive_x22_comp_stage1 import SOURCE, derive


HERE = Path(__file__).resolve().parent


class DoeX22CompContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.charter = json.loads(
            (HERE / "DOE_X22_COMP_RESEARCH_CHARTER.json").read_text(encoding="utf-8")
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


if __name__ == "__main__":
    unittest.main()
