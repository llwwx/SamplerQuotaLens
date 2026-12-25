"""Public CLI and fixture contracts, including a single-field policy regression."""

import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import samplerquotalens as tool

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def fixture(name):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf-8"))


class ReleaseContract(unittest.TestCase):
    def test_observed_changes_the_decision(self):
        payload = fixture("clean")
        original = tool.analyze(payload, EXAMPLES)
        self.assertTrue(original["ok"])
        payload["observed"]["rare"] = 1
        report = tool.analyze(payload, EXAMPLES)
        self.assertFalse(report["ok"])
        self.assertEqual(report["summary"]["draws"], 52)

    def test_exact_reports_survive_key_reordering(self):
        for name in ("clean", "flagged"):
            with self.subTest(case=name):
                source = fixture(name)
                report = fixture(name + ".report")
                self.assertEqual(tool.analyze(source, EXAMPLES), report)
                reordered = json.loads(json.dumps(source, sort_keys=True))
                self.assertEqual(tool.analyze(reordered, EXAMPLES), report)
                self.assertEqual(source, fixture(name))

    def test_script_and_module_entry_points(self):
        for command in (["-m", "samplerquotalens"], [str(ROOT / "samplerquotalens.py")]):
            with self.subTest(command=command):
                version = subprocess.run(
                    [sys.executable, *command, "--version"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertIn(tool.__version__, version.stdout)
                for name, code in (("clean", 0), ("flagged", 1)):
                    run = subprocess.run(
                        [sys.executable, *command, str(EXAMPLES / (name + ".json"))],
                        cwd=ROOT,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(run.returncode, code, run.stderr)
                    self.assertFalse(run.stderr)
                    self.assertIn("REVIEW" if code else "PASS", run.stdout)
                    for key in fixture(name + ".report")["summary"]:
                        self.assertIn(key, run.stdout)

    def assert_input_error(self, path):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = tool.main([str(path), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("input error:", stderr.getvalue())

    def test_strict_json_and_missing_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            self.assert_input_error(path)
            for raw in (
                "{",
                "[]",
                "null",
                '{"v":{"k":0,"k":1}}',
                '{"v":NaN}',
                '{"v":Infinity}',
                '{"v":-Infinity}',
            ):
                with self.subTest(raw=raw):
                    path.write_text(raw, encoding="utf-8")
                    self.assert_input_error(path)
            path.write_bytes(b"\xff")
            self.assert_input_error(path)

    def test_required_fields_and_wrong_types(self):
        payload = fixture("clean")
        for field in ["classes", "observed", "max_tv"]:
            with self.subTest(missing=field), self.assertRaises((ValueError, KeyError, TypeError)):
                tool.analyze({k: v for k, v in payload.items() if k != field}, EXAMPLES)
        for key, invalid in [
            ("classes", True),
            ("classes", -1),
            ("classes", 18446744073709551616),
            ("classes", None),
            ("classes", ""),
            ("classes", {}),
            ("classes", [False]),
            ("observed", True),
            ("observed", -1),
            ("observed", 18446744073709551616),
            ("observed", None),
            ("observed", ""),
            ("observed", {}),
            ("observed", [False]),
            ("max_tv", True),
            ("max_tv", -1),
            ("max_tv", 18446744073709551616),
            ("max_tv", None),
            ("max_tv", ""),
            ("max_tv", {}),
            ("max_tv", [False]),
            ("simulate_draws", True),
            ("simulate_draws", -1),
            ("simulate_draws", 18446744073709551616),
            ("simulate_draws", None),
            ("simulate_draws", ""),
            ("simulate_draws", {}),
            ("simulate_draws", [False]),
            ("seed", True),
            ("seed", -1),
            ("seed", 18446744073709551616),
            ("seed", None),
            ("seed", ""),
            ("seed", {}),
            ("seed", [False]),
        ]:
            with (
                self.subTest(key=key, value=invalid),
                self.assertRaises((ValueError, TypeError, KeyError, OverflowError)),
            ):
                tool.analyze({**payload, key: invalid}, EXAMPLES)
