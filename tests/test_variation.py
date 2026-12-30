"""Decide at the reported distance without accumulating per-class rounding errors."""

import io
import json
import math
import unittest
from contextlib import redirect_stdout
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from samplerquotalens import analyze, main


def sample(limit):
    return {
        "classes": {"a": {"count": 3, "weight": 1}, "b": {"count": 2, "weight": 1}},
        "observed": {"a": 4, "b": 1},
        "unique_items": {"a": 2, "b": 1},
        "max_tv": limit,
    }


class VariationTest(unittest.TestCase):
    def test_threshold_and_adjacent_floats_through_cli(self):
        below = math.nextafter(0.2, 0)
        above = math.nextafter(0.2, 1)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.json"
            for limit, code in ((below, 1), (0.2, 0), (above, 0)):
                path.write_text(json.dumps(sample(limit)), encoding="utf8")
                output = io.StringIO()
                with self.subTest(limit=limit), redirect_stdout(output):
                    self.assertEqual(main([str(path), "--json"]), code)
                result = json.loads(output.getvalue())
                self.assertEqual(result["summary"]["total_variation"], 0.2)
                self.assertEqual(result["summary"]["repeat_draws"], 2)

    def test_decimal_masses_at_zero_threshold(self):
        data = sample(0)
        data["classes"]["a"]["weight"] = 0.1
        data["classes"]["b"]["weight"] = 0.15
        data["observed"] = {"a": 2, "b": 2}
        result = analyze(data, None)
        self.assertTrue(result["ok"])
        self.assertEqual(result["summary"]["total_variation"], 0)

    def test_exact_large_integer_weights(self):
        data = sample(0)
        for info, weight in zip(data["classes"].values(), [2**53, 2**53 + 1], strict=True):
            info.update(count=2, weight=weight)
        data["observed"] = {"a": 2, "b": 2}
        result = analyze(data, None)
        self.assertFalse(result["ok"])
        self.assertEqual(result["summary"]["total_variation"], 1 / (2 * (2**54 + 1)))

    def test_three_classes_against_sum_of_positive_differences(self):
        # For distributions with total mass one, TV equals the total excess
        # of observed probability over the expected probability.
        for counts in [(1, 2, 3), (9, 0, 1), (3, 5, 2), (10**12, 4, 8)]:
            probs = [Fraction(n, 6) for n in (1, 2, 3)]
            excess = sum(
                max(0, Fraction(n, sum(counts)) - p) for n, p in zip(counts, probs, strict=True)
            )
            data = {
                "classes": {k: {"count": i, "weight": 0.1} for i, k in enumerate("abc", 1)},
                "observed": dict(zip("abc", counts, strict=True)),
                "max_tv": float(excess),
            }
            with self.subTest(counts=counts):
                result = analyze(data, None)
                self.assertTrue(result["ok"])
                self.assertEqual(result["summary"]["total_variation"], float(excess))

    def test_zero_mass_still_fails_even_at_maximum_threshold(self):
        data = sample(1)
        data["classes"]["b"]["weight"] = 0
        result = analyze(data, None)
        self.assertFalse(result["ok"])
        self.assertEqual(result["details"]["impossible"], ["b"])
        self.assertEqual(result["summary"]["total_variation"], 0.2)
