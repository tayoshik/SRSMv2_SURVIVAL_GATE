#!/usr/bin/env python3
"""Fixture tests for doe_l_gate.py (synthetic scores; no model). Run: python test_doe_l_gate.py"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doe_l_gate as G  # noqa: E402


def rows_for(shift, n_far=1920, n_near=320, const=False, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for pop, n in (("far", n_far), ("near", n_near)):
        for j in range(n):
            for role in ("present", "missing"):
                z = rng.normal() + (shift if role == "present" else 0)
                s = 1 / (1 + np.exp(-z))
                pred = "INSUFFICIENT_EVIDENCE" if const or s < 0.5 else ("YES" if j % 2 else "NO")
                out.append({"latent_id": f"{pop}{j}", "twin_role": role, "population": pop, "p_yes": 0.0,
                            "p_open_given_not_yes": float(1 - s), "pred": pred})
    return out


META_OK = {"best_chunk": 5, "first_final_stage_chunk": 0, "best_val_acc": 0.62, "val_majority": 0.5, "train_seconds": 100.0}
META_TRIVIAL = {"best_chunk": 0, "first_final_stage_chunk": 0, "best_val_acc": 0.502, "val_majority": 0.5, "train_seconds": 100.0}


class T(unittest.TestCase):
    def test_learnable(self):
        self.assertEqual(G.classify(rows_for(1.2), META_OK)["class"], "LEARNABLE")

    def test_marginal(self):
        r = G.classify(rows_for(0.48), META_OK)
        self.assertEqual(r["class"], "MARGINALLY_LEARNABLE", r)

    def test_chance(self):
        self.assertEqual(G.classify(rows_for(0.0), META_OK)["class"], "NOT_LEARNABLE")

    def test_constant_output_blocks(self):
        self.assertEqual(G.classify(rows_for(1.2, const=True), META_OK)["class"], "NOT_LEARNABLE")

    def test_trivial_checkpoint_blocks(self):
        self.assertEqual(G.classify(rows_for(1.2), META_TRIVIAL)["class"], "NOT_LEARNABLE")

    def test_first_point_learned_is_nontrivial(self):
        m = dict(META_TRIVIAL, best_val_acc=0.58)
        self.assertEqual(G.classify(rows_for(1.2), m)["class"], "LEARNABLE")

    def test_stage1_select_and_rescue(self):
        P = json.load(open(Path(__file__).resolve().parent / "TRAINING_PROTOCOLS.json"))["protocols"]
        res = {f"P{i}": {"class": "NOT_LEARNABLE", "pair_auc_far": 0.5 + 0.01 * i, "train_seconds": 10.0 * i} for i in range(1, 9)}
        res["P3"] = {"class": "LEARNABLE", "pair_auc_far": 0.66, "train_seconds": 50.0}
        res["P5"] = {"class": "LEARNABLE", "pair_auc_far": 0.66, "train_seconds": 20.0}
        self.assertEqual(G.stage1_select(res), ["P5", "P3"])        # both pass, equal AUC -> cheaper first
        top, info = G.rescue_rank(res, P)
        self.assertEqual(len(top), 4)
        self.assertTrue(all(t.startswith("R") for t in top))

    def test_branch(self):
        L, M, NL = "LEARNABLE", "MARGINALLY_LEARNABLE", "NOT_LEARNABLE_WITHIN_SEARCH_BUDGET"
        self.assertEqual(G.branch({"SF2": L, "T_GLOBAL": L, "T_GLOBAL_PM": L}), "DOE_C_ELIGIBLE")
        self.assertEqual(G.branch({"SF2": L, "T_GLOBAL": NL, "T_GLOBAL_PM": L}), "CAPABILITY_COMPARISON_BLOCKED_BY_LEARNABILITY")
        self.assertEqual(G.branch({"SF2": M, "T_GLOBAL": L, "T_GLOBAL_PM": L}), "DOE_C_NOT_ELIGIBLE_MARGINAL_LEARNABILITY")
        self.assertEqual(G.arch_class(["NOT_LEARNABLE", "MARGINALLY_LEARNABLE"]), M)
        self.assertEqual(G.common_protocol({"P5": {"SF2": L, "T_GLOBAL": L, "T_GLOBAL_PM": M}, "P3": {"SF2": L, "T_GLOBAL": L, "T_GLOBAL_PM": L}}), "P3")


if __name__ == "__main__":
    unittest.main(verbosity=2)
