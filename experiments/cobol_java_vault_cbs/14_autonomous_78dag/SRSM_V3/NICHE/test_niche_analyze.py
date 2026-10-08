#!/usr/bin/env python3
"""Synthetic tests for niche_analyze.py (no real result is read)."""
import json, random, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import niche_tasks as T
import niche_analyze as A


def write(tmp, task, rule):
    rng = random.Random(7)
    rows = T.build(task, "test", 500)
    for arm in A.ARMS:
        with open(tmp / f"{task}_{arm}_scores.jsonl", "w") as f:
            for e in rows:
                truth = e["decision"] != "ACCEPT"
                ok = rng.random() < rule(arm, e)
                p = (0.9 if truth else 0.1) if ok else (0.1 if truth else 0.9)
                r = {"id": e["id"], "factors": e["factors"], "distance": e["distance"], "decision": e["decision"],
                     "score_not_safe": p, "latency_ms": 1.0, "s_star_reachable": e["distance"] > 300}
                if "base_item" in e:
                    r["base_item"] = e["base_item"]
                f.write(json.dumps(r) + "\n")
        (tmp / f"{task}_{arm}_eval_meta.json").write_text(json.dumps({"median_latency_ms": 1, "eval_peak_rss_MB": 1}))
    return A.analyze_task(tmp, task)


class Analyze(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_pattern_A_reach_only(self):
        r = write(self.tmp, "N03", lambda a, e: (1.0 if e["distance"] < 55 else 0.5) if a == "T_LOCAL" else 0.95)
        self.assertEqual(r["comparisons"]["Q1"]["verdict"], "PROMISING")
        self.assertEqual(r["pattern"], "A", r["comparisons"]["Q2"])

    def test_pattern_B(self):
        r = write(self.tmp, "N03", lambda a, e: 0.95 if a == "S_STAR" else (0.5 if a == "T_LOCAL" or e["distance"] > 100 else 0.95))
        self.assertEqual(r["pattern"], "B")

    def test_pattern_C(self):
        r = write(self.tmp, "N03", lambda a, e: {"S_STAR": 0.75, "T_LOCAL": 0.5 if e["distance"] > 55 else 1.0, "T_GLOBAL": 1.0}[a])
        self.assertEqual(r["pattern"], "C")

    def test_pattern_D(self):
        r = write(self.tmp, "N02", lambda a, e: 0.8)
        self.assertEqual(r["pattern"], "D")
        # equal arms: never PROMISING; spurious single strong levels may leave NEUTRAL instead of CONTRADICTED
        self.assertIn(r["comparisons"]["Q1"]["verdict"], ("CONTRADICTED", "NEUTRAL"))
        self.assertNotEqual(r["comparisons"]["Q2"]["verdict"], "PROMISING")

    def test_uninformative(self):
        r = write(self.tmp, "N06", lambda a, e: 0.5)
        self.assertEqual(r["pattern"], "UNINFORMATIVE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
