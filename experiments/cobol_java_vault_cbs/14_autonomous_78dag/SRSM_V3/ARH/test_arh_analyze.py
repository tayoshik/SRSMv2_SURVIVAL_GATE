#!/usr/bin/env python3
"""Synthetic tests for arh_analyze.py (no real result is read)."""
import json, random, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import arh_generator as G
import arh_analyze as A

LABELS = ("YES", "NO", "INSUFFICIENT_EVIDENCE")


def write(tmp, task, rule, reach=lambda e: e["distance"] > 300):
    rng = random.Random(3)
    rows = G.build(task, "test")
    for arm in A.ARMS:
        with open(tmp / f"{task}_{arm}_scores.jsonl", "w") as f:
            for e in rows:
                ok = rng.random() < rule(arm, e)
                pred = e["label"] if ok else next(l for l in LABELS if l != e["label"])
                r = {k: e[k] for k in ("id", "scenario_id", "query_dim", "label", "factors", "distance", "template")}
                r.update(pred=pred, p_yes=0.5, p_insufficient_given_not_yes=0.5, latency_ms=1, s_star_reachable=reach(e), sf2_reachable=reach(e))
                if "base_item" in e:
                    r["base_item"] = e["base_item"]
                f.write(json.dumps(r) + "\n")
        (tmp / f"{task}_{arm}_eval_meta.json").write_text(json.dumps({"median_latency_ms": 1, "eval_peak_rss_MB": 1}))
    return A.analyze_task(tmp, task)


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_reach_only_pattern_A_and_sparse_access_tag(self):
        r = write(self.tmp, "E01", lambda a, e: (1.0 if e["distance"] < 55 else 0.5) if a == "T_LOCAL" else
                  (0.95 if a in ("T_GLOBAL", "SF2") else (0.95 if e["distance"] > 300 or e["distance"] < 55 else 0.5)))
        self.assertEqual(r["comparisons"]["Q1"]["verdict"], "PROMISING")
        self.assertEqual(r["comparisons"]["Q1"].get("tag"), "PROMISING_SPARSE_ACCESS")

    def test_pattern_B(self):
        r = write(self.tmp, "E09", lambda a, e: 0.97 if a == "S_STAR" else 0.6)
        self.assertEqual(r["pattern"]["SF2"], "D")
        self.assertEqual(r["pattern"]["S_STAR"], "B")

    def test_family_dependence_blocks_promising(self):
        r = write(self.tmp, "E05", lambda a, e: (0.95 if e["query_dim"] == "FEAR" else 0.1) if a == "S_STAR" else 0.6)
        self.assertNotEqual(r["comparisons"]["Q2"]["verdict"], "PROMISING")

    def test_e04_set_unit(self):
        r = write(self.tmp, "E04", lambda a, e: 0.9)
        self.assertEqual(r["n_units"], 200)

    def test_e06_abstention_metrics(self):
        r = write(self.tmp, "E06", lambda a, e: 1.0 if a != "T_LOCAL" else 0.0)
        self.assertEqual(r["abstention"]["S_STAR"]["false_certainty"], 0.0)
        self.assertEqual(r["abstention"]["T_LOCAL"]["abstention_recall"], 0.0)

    def test_uninformative(self):
        r = write(self.tmp, "E02", lambda a, e: 0.4)
        self.assertEqual(r["pattern"]["S_STAR"], "UNINFORMATIVE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
