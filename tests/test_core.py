import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from samplerquotalens import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "samplerquotalens",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "samplerquotalens", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_balanced(self):
        self.assertAlmostEqual(analyze(GOOD, ROOT)["summary"]["total_variation"], 0.01)

    def test_reference_sim(self):
        r = analyze(GOOD, ROOT)["details"]
        self.assertEqual(sum(r["simulation"].values()), 1000)
        self.assertTrue(400 < r["simulation"]["rare"] < 600)

    def test_impossible(self):
        x = dict(
            GOOD, classes={"rare": {"count": 10, "weight": 0}, "common": {"count": 90, "weight": 1}}
        )
        self.assertEqual(analyze(x, ROOT)["details"]["impossible"], ["rare"])
