#!/usr/bin/env python3
import json
import unittest

import numpy as np

import x22_06_static_doe as doe


class StaticComplementarityDoeTest(unittest.TestCase):
    def test_preregistration_fixes_176_cells(self) -> None:
        prereg = json.loads(doe.PREREG.read_text(encoding="utf-8"))
        self.assertEqual(8, len(prereg["variants"]))
        self.assertEqual(22, prereg["n_stress_conditions"])
        self.assertEqual(176, prereg["n_static_cells"])

    def test_all_variants_emit_all_conditions(self) -> None:
        for variant, formula in doe.VARIANTS.items():
            result = doe.evaluate(formula, variant)
            self.assertEqual({f"S{i:02d}" for i in range(1, 23)}, set(result))
            self.assertTrue(all(isinstance(cell["passed"], bool) for cell in result.values()))

    def test_formulas_have_fixed_shape_and_finite_output(self) -> None:
        scores = np.array([0.2, -0.4, 0.7, 1.0, -0.1, 0.3])
        for formula in doe.VARIANTS.values():
            weights = doe.apply(formula, scores)
            self.assertEqual(scores.shape, weights.shape)
            self.assertTrue(np.isfinite(weights).all())


if __name__ == "__main__":
    unittest.main()
