#!/usr/bin/env python3
"""Unit tests for the H-DOM22 metric engine and the READY-path axis computation.

All inputs below are SYNTHETIC TEST FIXTURES used only to exercise code paths.
They are not observations of S* or T* and must never be cited as evidence.
"""
import random
import unittest

import numpy as np

import h_dom22_common as c
import h_dom22_metrics as m
import run_h_dom22 as run


class OperatingPoints(unittest.TestCase):
    def test_far_at_coverage_exact_k(self):
        scores = [0.1, 0.2, 0.3, 0.9]
        bad = [False, True, False, True]
        ids = ["a", "b", "c", "d"]
        self.assertAlmostEqual(m.far_at_coverage(scores, bad, ids, 0.5), 0.5)   # accepts a,b
        self.assertAlmostEqual(m.far_at_coverage(scores, bad, ids, 0.75), 0.5)  # a,b,c
        self.assertAlmostEqual(m.far_at_coverage(scores, bad, ids, 1.0), 1.0)

    def test_tie_break_is_deterministic(self):
        bad = [True, False]
        self.assertEqual(m.far_at_coverage([0.5, 0.5], bad, ["b", "a"], 0.5), 0.0)  # "a" (safe) sorts first

    def test_safe_coverage_at_far(self):
        scores = [0.1, 0.2, 0.3, 0.9]
        bad = [False, True, False, True]
        self.assertAlmostEqual(m.safe_coverage_at_far(scores, bad, list("abcd"), 0.0), 0.25)
        self.assertAlmostEqual(m.safe_coverage_at_far(scores, bad, list("abcd"), 0.5), 0.5)

    def test_nar_at_precision(self):
        scores = [0.1, 0.2, 0.3, 0.9]
        bad = [False, True, False, True]
        self.assertAlmostEqual(m.nar_at_precision(scores, bad, list("abcd"), 1.0), 1.0)  # accept only a
        self.assertIsNone(m.nar_at_precision([0.1], [True], ["a"], 0.9))

    def test_lower_is_better_sign(self):
        self.assertGreater(m.log_ratio_delta(1.0, 2.0), 0)   # SRSM cheaper -> positive


class RankingGraph(unittest.TestCase):
    def test_pairwise_accuracy_ties(self):
        self.assertAlmostEqual(m.pairwise_accuracy([0.1, 0.5], [0.9, 0.5]), 0.75)

    def test_mrr_average_rank_ties(self):
        g = {"q1": [(0.9, True), (0.1, False)], "q2": [(0.5, True), (0.5, False)]}
        self.assertAlmostEqual(m.mrr(g), (1.0 + 1 / 1.5) / 2)

    def test_balanced_accuracy(self):
        self.assertAlmostEqual(m.balanced_accuracy([True, False, True, False], [True, True, False, False]), 0.5)


class Inference(unittest.TestCase):
    def test_holm_stops_after_first_nonrejection(self):
        h = m.holm({"a": 0.001, "b": 0.2, "c": 0.01}, 0.05)
        self.assertTrue(h["a"]["rejected"])
        self.assertTrue(h["c"]["rejected"])
        self.assertFalse(h["b"]["rejected"])
        h2 = m.holm({"a": 0.04, "b": 0.001}, 0.05)
        self.assertTrue(h2["b"]["rejected"])
        self.assertTrue(h2["a"]["rejected"])  # 0.04 <= 0.05/1

    def test_classify_requires_replication(self):
        s = np.full(1000, 0.2)
        self.assertEqual(m.classify(0.2, s, 0.05, 0.05, True, True, None)["status"], "INCONCLUSIVE")
        self.assertEqual(m.classify(0.2, s, 0.05, 0.05, True, True, True)["status"], "SRSM_WIN")
        self.assertEqual(m.classify(0.2, s, 0.05, 0.05, False, True, True)["status"], "INCONCLUSIVE")
        self.assertEqual(m.classify(-0.2, -s, 0.05, 0.05, True, True, True)["status"], "TRANSFORMER_WIN")

    def test_classify_equivalence(self):
        s = np.random.default_rng(0).normal(0.0, 0.005, 2000)
        self.assertEqual(m.classify(0.0, s, 0.05, 0.05, False, True, None)["status"], "NO_MEANINGFUL_DIFFERENCE")

    def test_decide_accounting(self):
        st = {t: "BLOCKED" for t in c.TEST_IDS}
        self.assertEqual(m.decide(st)["decision"], "NOT_EVALUATED")
        st["T01"] = "SRSM_WIN"
        self.assertEqual(m.decide(st)["decision"], "FALSIFIED")
        st["T01"] = "INCONCLUSIVE"
        d = m.decide(st)
        self.assertEqual(d["decision"], "NO_COUNTEREXAMPLE_FOUND_IN_COMPLETED_TESTS")
        self.assertEqual(d["sum"], 22)
        with self.assertRaises(AssertionError):
            m.decide({"T01": "BLOCKED"})


def synthetic_obs(role, rng):
    """SYNTHETIC fixture: random scores, fixed labels; identical units for both roles."""
    cls = []
    for split, n in (("validation", 60), ("test", 80)):
        for i in range(n):
            bad = i % 4 == 0
            fam = "ACCEPT" if not bad else ["WRONG_TARGET", "WRONG_OPCODE", "WRONG_SOURCE", "INVALID_SYMBOL"][i % 3]
            cls.append({"kind": "classification", "split": split, "example_id": f"{split}-{i:03d}",
                        "source_path": "X.cob", "family": fam,
                        "true_safety": m.NOT_SAFE if bad else m.SAFE,
                        "score_not_safe": float(np.clip(rng.normal(0.7 if bad else 0.3, 0.2), 0, 1)),
                        "latency_ms_model": float(rng.uniform(1, 2)), "latency_ms_end_to_end": 2.0, "n_chars": 100})
    pairs = []
    for i in range(40):
        pairs.append({"kind": "pair", "pair_key": f"p{i}", "family": ["WRONG_CONDITION", "WRONG_SOURCE", "OPERAND_REVERSAL"][i % 3],
                      "position": ["NEAR", "FAR"][i % 2], "length": ["SHORT", "LONG"][(i // 2) % 2],
                      "interference": ["CLEAN", "INTERFERENCE"][(i // 4) % 2],
                      "score_pos": float(rng.uniform(0, 0.6)), "score_neg": float(rng.uniform(0.3, 1))})
    graph = []
    for g in range(12):
        for j in range(5):
            s = float(rng.uniform(0, 1))
            graph.append({"kind": "graph", "query_group_id": f"g{g}", "program": "P", "candidate_copybook": f"C{j}",
                          "label_true_edge": j == 0, "score_not_safe": s, "edge_score": 1 - s})
    memory = [{"kind": "memory", "run_index": k, "peak_rss_bytes": int(rng.uniform(1e8, 2e8)),
               "peak_vram_bytes": None, "workload": "w"} for k in range(3)]
    return {"header": {"role": role}, "classification": cls, "pairs": pairs, "graph": graph, "memory": memory}


class ReadyPathSmoke(unittest.TestCase):
    def test_compute_axes_runs_on_synthetic_fixture(self):
        th = c.load_json(c.THRESHOLDS_PATH)
        S = synthetic_obs("S_star", np.random.default_rng(1))
        T = synthetic_obs("T_star", np.random.default_rng(2))
        axes = run.compute_axes(S, T, th)
        for tid in ("T01", "T02", "T03", "T04", "T05", "T07", "T08", "T10", "T11", "T13", "T14", "T15",
                    "T16", "T17", "T19", "T21", "T22"):
            self.assertIn(tid, axes)
            pt, ms, mt, n, n_ok, dfn, nb = axes[tid]
            self.assertTrue(pt is None or np.isfinite(pt))
            boot = m.paired_bootstrap(dfn, nb, 50, 7)
            self.assertTrue(len(boot) == 0 or np.all(np.isfinite(boot)))

    def test_mismatched_units_stop(self):
        th = c.load_json(c.THRESHOLDS_PATH)
        S = synthetic_obs("S_star", np.random.default_rng(1))
        T = synthetic_obs("T_star", np.random.default_rng(2))
        T["pairs"] = T["pairs"][:-1]
        with self.assertRaises(SystemExit):
            run.compute_axes(S, T, th)


if __name__ == "__main__":
    random.seed(0)
    unittest.main(verbosity=1)
