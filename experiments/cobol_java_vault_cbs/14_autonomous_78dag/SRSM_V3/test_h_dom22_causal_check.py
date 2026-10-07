#!/usr/bin/env python3
"""D095 causal-check tests (run in the WSL torch venv). No champion is evaluated."""
import unittest

import torch

import h_dom22_causal_check as cc

E32, E64 = cc.EPS["float32"], cc.EPS["float64"]


class Compare(unittest.TestCase):
    def test_eps_constants_match_torch(self):
        self.assertEqual(E32, torch.finfo(torch.float32).eps)
        self.assertEqual(E64, torch.finfo(torch.float64).eps)

    def test_exact_equality_passes(self):
        for eps in (E32, E64):
            self.assertTrue(cc.compare([0.3, -2.5], [0.3, -2.5], eps)["pass"])

    def test_rounding_level_passes(self):
        z = torch.tensor([0.7, -1.3, 12.0], dtype=torch.float32)
        z2 = torch.nextafter(torch.nextafter(z, torch.tensor(1e9)), torch.tensor(1e9))  # 2 ulp
        self.assertTrue(cc.compare(z.tolist(), z2.tolist(), E32)["pass"])

    def test_deliberate_perturbation_fails(self):
        for eps in (E32, E64):
            self.assertFalse(cc.compare([0.3, -2.5], [0.3, -2.5 + 1e-3], eps)["pass"])

    def test_boundary_63_pass_65_fail(self):
        for eps in (E32, E64):
            for z in (0.0, 0.25, 3.0, -40.0):  # s = 1 for |z|<1, s = |z| otherwise
                s = max(1.0, abs(z))
                self.assertTrue(cc.compare([z], [z + 63 * eps * s], eps)["pass"], (eps, z))
                self.assertFalse(cc.compare([z], [z + 65 * eps * s], eps)["pass"], (eps, z))

    def test_near_zero_logits_use_absolute_floor(self):
        # relative-only would reject 1e-9 vs 2e-9; the max(1, ...) floor treats it as absolute noise
        self.assertTrue(cc.compare([1e-9], [2e-9], E32)["pass"])
        self.assertFalse(cc.compare([1e-9], [1e-4], E32)["pass"])

    def test_non_finite_and_length_mismatch_fail(self):
        self.assertFalse(cc.compare([float("nan")], [float("nan")], E32)["pass"])
        self.assertFalse(cc.compare([float("inf")], [float("inf")], E32)["pass"])
        self.assertFalse(cc.compare([1.0, 2.0], [1.0], E32)["pass"])
        self.assertFalse(cc.compare([], [], E32)["pass"])


class Tok:
    def encode(self, s):
        return [ord(ch) % 50 for ch in s]


class Toy(torch.nn.Module):
    """Decision at position `pos` from a prefix mean (causal) or the full-sequence mean (leaky)."""

    def __init__(self, leak):
        super().__init__()
        torch.manual_seed(0)
        self.emb = torch.nn.Embedding(50, 8)
        self.head = torch.nn.Linear(8, 3)
        self.leak = leak

    def forward(self, x, pos):
        h = self.emb(x)
        h = h.mean(1) if self.leak else h[:, : pos + 1].mean(1)
        return {"safety_logits": self.head(h)}, None


PROBES = ["IDENTIFICATION DIVISION.", "MOVE A TO B.", "PERFORM X UNTIL Y.", "ADD 1 TO C.", "STOP RUN."]


class EndToEnd(unittest.TestCase):
    def test_causal_model_passes_both_checks(self):
        summary, records = cc.run_check(Toy(leak=False), Tok(), PROBES)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual((summary["pairs"], len(records)), (20, 40))
        cc.require_pass(summary, records)

    def test_leaky_model_hard_stops(self):
        summary, records = cc.run_check(Toy(leak=True), Tok(), PROBES)
        self.assertEqual(summary["status"], "FAIL")
        self.assertGreater(summary["float32"]["failed_pairs"], 0)
        self.assertGreater(summary["float64"]["failed_pairs"], 0)
        with self.assertRaises(SystemExit):
            cc.require_pass(summary, records)

    def test_forked_path_matches_and_leaves_parent_model_float32(self):
        m = Toy(leak=True)
        summary, records = cc.run_isolated(m, Tok(), PROBES)
        self.assertEqual(summary["status"], "FAIL")
        self.assertEqual(m.head.weight.dtype, torch.float32)
        s2, _ = cc.run_isolated(Toy(leak=False), Tok(), PROBES)
        self.assertEqual(s2["status"], "PASS")
        self.assertTrue(s2["pass"])

    def test_child_error_hard_stops(self):
        class Broken(Toy):
            def forward(self, x, pos):
                raise RuntimeError("boom")
        with self.assertRaises(SystemExit):
            cc.run_isolated(Broken(leak=False), Tok(), PROBES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
