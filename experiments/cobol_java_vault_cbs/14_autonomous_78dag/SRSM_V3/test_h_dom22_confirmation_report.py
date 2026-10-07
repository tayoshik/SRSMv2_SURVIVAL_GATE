#!/usr/bin/env python3
"""D098 confirmation-report tests (WSL venv). Uses only the committed Phase-1 primary-seed
observations as stand-ins for every seed; no confirmation observation is read."""
import copy
import unittest

import h_dom22_common as c
import h_dom22_confirmation_report as cr
import run_h_dom22 as r

TH = c.load_json(c.THRESHOLDS_PATH)
PREREG = c.load_json(c.PREREG_PATH)
P1 = c.load_json(c.SRSM_V3 / "H_DOM22_PHASE1_RESULTS.json")
OBS = {role: r.load_obs(role, 20260927) for role in ("S_star", "T_star")}


def loader(role, seed):
    return OBS[role]


class Report(unittest.TestCase):
    def test_identical_rescore_reports_all_three_seeds(self):
        out = cr.build(P1, copy.deepcopy(P1), TH, PREREG, loader)
        for tid in cr.AXES:
            seeds = out["axes"][tid]["seeds"]
            self.assertEqual([s["seed"] for s in seeds], [20260927, 20260928, 20260929])
            self.assertAlmostEqual(seeds[0]["delta_log_ratio"], P1["rows"][20 + cr.AXES.index(tid)]["delta"])
            self.assertEqual(out["axes"][tid]["frozen_driver_status"], "INCONCLUSIVE")
        self.assertEqual(set(out["rule"]), {"win_rule", "seed_policy"})

    def test_changed_other_axis_stops(self):
        now = copy.deepcopy(P1)
        now["rows"][0]["status"] = "TRANSFORMER_WIN"
        with self.assertRaises(cr.ConfirmationStop):
            cr.build(P1, now, TH, PREREG, loader)

    def test_t21_t22_change_allowed(self):
        now = copy.deepcopy(P1)
        for row in now["rows"]:
            if row["test_id"] in cr.AXES:
                row["status"] = "TRANSFORMER_WIN"
        out = cr.build(P1, now, TH, PREREG, loader)
        self.assertEqual(out["axes"]["T22"]["frozen_driver_status"], "TRANSFORMER_WIN")

    def test_missing_seed_stops(self):
        with self.assertRaises(cr.ConfirmationStop):
            cr.build(P1, copy.deepcopy(P1), TH, PREREG, lambda role, seed: None if seed == 20260929 else OBS[role])


if __name__ == "__main__":
    unittest.main(verbosity=2)
