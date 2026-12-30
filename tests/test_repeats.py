"""Regression cases for repeats."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import samplerquotalens as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="repeats"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class RepeatsTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("repeats.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "repeats.json"), "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_occupancy(self):
        result = check()
        self.assertTrue(result["ok"])
        rare = result["details"]["distribution"][1]
        self.assertEqual(rare["repeat_draws"], 3)
        self.assertEqual(rare["coverage_fraction"], 0.5)
        self.assertAlmostEqual(rare["expected_unique_items"], 2 * (1 - 0.75**8))

    def test_unit_and_zero_probabilities(self):
        result = check(
            classes={"a": {"count": 1, "weight": 1}, "b": {"count": 5, "weight": 0}},
            observed={"a": 2},
            unique_items={"a": 1},
        )
        self.assertEqual(
            [r["expected_unique_items"] for r in result["details"]["distribution"]], [1, 0]
        )

    def test_large_population(self):
        result = check(
            classes={"large": {"count": 10**12, "weight": 1}},
            observed={"large": 1},
            unique_items={"large": 1},
        )
        self.assertAlmostEqual(
            result["details"]["distribution"][0]["expected_unique_items"], 1, places=12
        )

    def test_inventory_bounds(self):
        for value in (
            None,
            {},
            {"common": 4, "rare": 0},
            {"common": 5, "rare": 1},
            {"common": 1, "rare": True},
            {"common": 1, "rare": 3},
            {"other": 1},
        ):
            with self.assertRaises(ValueError):
                check(unique_items=value)
