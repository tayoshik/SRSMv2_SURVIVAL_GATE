#!/usr/bin/env python3
"""Fixture tests for doe_n2_analyze.py on synthetic score files (no model, no real data).
Planted effects -> expected states; FAM5 seal refusal; run-once guards. Run: python -m unittest test_doe_n2_analyze -v"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doe_n2_analyze as AN  # noqa: E402
import doe_n2_generator as G  # noqa: E402

I = "INSUFFICIENT_EVIDENCE"


def write_fixture(d, effects, n_lat=24, seed=0):
    """effects[(arm, seed)] = shift d of the present-twin logit; missing twin logit ~ N(0,1)."""
    rng = np.random.default_rng(seed)
    cells = G.design_cells()
    for (arm, s), dlt in effects.items():
        for corpus in ("test", "fam5"):
            rows = []
            for c in cells:
                for j in range(n_lat):
                    for role in ("present", "missing"):
                        z = rng.normal() + (dlt if role == "present" else 0.0)
                        sc = 1 / (1 + np.exp(-z))
                        label = ("YES" if j % 2 else "NO") if role == "present" else I
                        pred = I if sc < 0.5 else label if role == "present" else "YES"
                        rows.append({"scenario_id": f"{c['cell']}-L{j}-{role[0]}", "cell": c["cell"], "family": ("FAM3", "FAM4")[j % 2],
                                     "label": label, "underlying": "YES", "factors": {k: c[k] for k in "ABCDEGH"} | {"F": int(role == "missing")},
                                     "latent_id": f"{c['cell']}-L{j:03d}", "twin_role": role, "p_yes": 0.0,
                                     "p_open_given_not_yes": float(1 - sc), "pred": pred})
            with open(d / f"N2_{arm}_s{s}_{corpus}_scores.jsonl", "w") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
        ck = hashlib.sha256(f"{arm}{s}".encode()).hexdigest()
        (d / f"N2_{arm}_s{s}_train_meta.json").write_text(json.dumps({"epochs_run": 6, "best_epoch": 3, "stopped": "early", "checkpoint_sha256": ck}))
        (d / f"N2_{arm}_s{s}_test_eval_meta.json").write_text(json.dumps({"checkpoint_sha256": ck}))


def effects(sf2, tg, pm, tl=0.0):
    e = {}
    for i, s in enumerate(AN.SEEDS):
        e[("SF2", s)] = sf2[i] if isinstance(sf2, (list, tuple)) else sf2
        e[("T_GLOBAL", s)] = tg
        e[("T_GLOBAL_PM", s)] = pm
    e[("T_LOCAL", AN.DIAG[1][0])] = tl
    return e


def state(d, B=200, n_lat=24):
    p = AN.analyse(d, "test", B=B)
    integ = AN.integrity_extra(d)
    p["integrity"].update(integ)
    c = AN.primary_state(p, integ)
    q = AN.analyse(d, "fam5", B=B)
    return AN.final_state(c, q["primary"]["T_GLOBAL"]["pooled"] > 0), c, p


class TestN2Analyze(unittest.TestCase):
    def run_case(self, eff, n_lat=24):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            write_fixture(d, eff, n_lat=n_lat)
            return state(d)

    def test_strong(self):
        st, c, p = self.run_case(effects(2.0, 1.0, 1.0))
        self.assertEqual(st, "CONFIRMED_STRONG_NICHE")
        self.assertTrue(c["C_P1"])

    def test_directional(self):
        st, c, _ = self.run_case(effects([2.0, 2.0, 0.6], 1.0, 1.0))
        self.assertEqual(st, "CONFIRMED_DIRECTIONAL_NICHE")

    def test_not_confirmed_null(self):
        st, c, _ = self.run_case(effects(1.0, 1.0, 1.0))
        self.assertEqual(st, "NOT_CONFIRMED")

    def test_small(self):
        st, c, p = self.run_case(effects([1.12, 1.12, 0.95], 1.0, 1.0), n_lat=240)
        d = p["primary"]["T_GLOBAL"]["pooled"]
        self.assertLess(d, AN.MES)
        self.assertIn(st, ("CONFIRMED_DIRECTIONAL_BUT_SMALL", "NOT_CONFIRMED"))
        if p["primary"]["T_GLOBAL"]["ci95"][0] > 0 and p["primary"]["T_GLOBAL"]["n_seeds_positive"] == 2:
            self.assertEqual(st, "CONFIRMED_DIRECTIONAL_BUT_SMALL")

    def test_t_local_leak_blocks(self):
        st, c, _ = self.run_case(effects(2.0, 1.0, 1.0, tl=1.5))
        self.assertEqual(st, "BLOCKED_INVALID")

    def test_fam5_seal_and_run_once(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            write_fixture(d, effects(2.0, 1.0, 1.0))
            AN.B_BOOT = 100
            sys.argv = ["x", "fam5", str(d)]
            with self.assertRaises(SystemExit) as e:
                AN.main()
            self.assertIn("SEALED", str(e.exception))
            sys.argv = ["x", "primary", str(d)]
            AN.main()
            with self.assertRaises(SystemExit) as e:
                AN.main()
            self.assertIn("runs once", str(e.exception))
            (d / "PRIMARY_FREEZE.json").write_text(json.dumps({"commit": "abc", "primary_results_sha256": "wrong"}))
            sys.argv = ["x", "fam5", str(d)]
            with self.assertRaises(SystemExit) as e:
                AN.main()
            self.assertIn("SEALED", str(e.exception))
            (d / "PRIMARY_FREEZE.json").write_text(json.dumps({"commit": "abc", "primary_results_sha256": AN.sha(d / "PRIMARY_RESULTS.json")}))
            AN.main()
            fin = json.load(open(d / "FINAL_STATE.json"))
            self.assertEqual(fin["state"], "CONFIRMED_STRONG_NICHE")
            self.assertTrue(fin["n2b_allowed"])
            AN.B_BOOT = 10000


if __name__ == "__main__":
    unittest.main(verbosity=2)
