#!/usr/bin/env python3
"""Synthetic-fixture tests for sg07_analyze.py (no real score is read)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEEDS = (20260927, 20260928, 20260929)


def fixture(tmp, n_per_prog, s_correct, t_correct, seed_flip=None, split="test"):
    """s_correct/t_correct: fn(program_index, unit_index, seed) -> bool (negative scored higher)."""
    units = []
    for p, n in enumerate(n_per_prog):
        for k in range(n):
            units.append({"unit_id": f"U{p}-{k}", "split": split, "program": f"P{p}.cob"})
    (tmp / "d.jsonl").write_text("".join(json.dumps(u) + "\n" for u in units))
    for role, fn in (("S_star", s_correct), ("T_star", t_correct)):
        for seed in SEEDS:
            rows = [{"kind": "header"}]
            for u in units:
                p, k = int(u["unit_id"][1:].split("-")[0]), int(u["unit_id"].split("-")[1])
                ok = fn(p, k, seed)
                rows.append({"unit_id": u["unit_id"], "score_pos": 0.2 if ok else 0.8, "score_neg": 0.8 if ok else 0.2})
            (tmp / f"scores_{role}_seed{seed}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def run(tmp, axis="T07X", extra=()):
    out = tmp / "out.json"
    subprocess.run([sys.executable, str(HERE / "sg07_analyze.py"), axis, str(tmp / "d.jsonl"), str(tmp), str(out), *extra],
                   check=True, capture_output=True)
    return json.loads(out.read_text())


class Analyze(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_clear_srsm_win(self):
        fixture(self.tmp, [20, 15, 10], lambda p, k, s: True, lambda p, k, s: k % 2 == 0)
        r = run(self.tmp)
        self.assertEqual(r["status"], "SRSM_WIN", r["detail"])
        self.assertTrue(r["replicated"])

    def test_seed_reversal_blocks_win(self):
        fixture(self.tmp, [20, 15, 10], lambda p, k, s: s != 20260929 or k % 4 == 0, lambda p, k, s: k % 2 == 0)
        r = run(self.tmp)
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertIs(r["replicated"], False)

    def test_dominant_program_dependence(self):
        # SRSM better only on the dominant program P0; worse elsewhere
        fixture(self.tmp, [40, 6, 6], lambda p, k, s: p == 0 or k % 3 == 0, lambda p, k, s: p != 0 or k % 4 == 0)
        r = run(self.tmp)
        self.assertEqual(r["status"], "PROGRAM_CONCENTRATION_DEPENDENT", r["detail"])

    def test_no_difference_is_not_a_win(self):
        fixture(self.tmp, [20, 15, 10], lambda p, k, s: k % 2 == 0, lambda p, k, s: k % 2 == 0)
        r = run(self.tmp)
        self.assertIn(r["status"], ("NO_MEANINGFUL_DIFFERENCE", "INCONCLUSIVE"))

    def test_transformer_win_symmetric(self):
        fixture(self.tmp, [20, 15, 10], lambda p, k, s: k % 2 == 0, lambda p, k, s: True)
        self.assertEqual(run(self.tmp)["status"], "TRANSFORMER_WIN")

    def test_too_few_units_inconclusive(self):
        fixture(self.tmp, [3, 3], lambda p, k, s: True, lambda p, k, s: False)
        self.assertEqual(run(self.tmp)["status"], "INCONCLUSIVE")

    def test_family_bonferroni_until_all_run(self):
        fixture(self.tmp, [20, 15, 10], lambda p, k, s: True, lambda p, k, s: k % 2 == 0)
        r = run(self.tmp)
        self.assertAlmostEqual(r["holm"]["T07X"]["level"], 0.05 / 3)
        self.assertEqual(r["holm"]["T07X"]["m"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
