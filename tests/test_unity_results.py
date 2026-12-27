"""Run the distributed checker against NUnit-style reports, with no Editor required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skills/unity/unity-csharp-scripting/scripts/check_test_results.py"
SUCCESS = '<test-case fullname="Smoke.CanReplay" result="Passed"/>'
SKIP = '<test-case fullname="Smoke.OnPhone" result="Skipped"/>'
FAIL = ('<test-case fullname="Smoke.Load" result="Failed">'
        '<failure><message><![CDATA[cannot load map]]></message></failure></test-case>')


class UnityResultsTests(unittest.TestCase):
    def check(self, xml, code, *args):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "play mode.xml"
            if xml is not None:
                file.write_text(xml, encoding="utf-8")
            result = subprocess.run([sys.executable, TOOL, file, "--json", *args],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            if code != 2:
                return json.loads(result.stdout)
            self.assertTrue(result.stderr)

    def test_individual_requirement_and_skipped_count(self):
        xml = (f'<test-run result="Passed" total="2" passed="1" skipped="1"><test-suite>'
               f'{SUCCESS}{SKIP}</test-suite></test-run>')
        summary = self.check(xml, 0, "--require", "Smoke.CanReplay")
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["skipped"], 1)
        self.check(xml, 1, "--require", "Smoke.OnPhone")
        self.check(xml, 1, "--require", "Smoke.NotDiscovered")

    def test_failure_diagnostic_succeeds_only_on_a_real_passing_run(self):
        xml = f'<test-run result="Failed"><test-suite>{SUCCESS}{FAIL}</test-suite></test-run>'
        failure = self.check(xml, 1)
        self.assertIn("Smoke.Load (Failed): cannot load map", failure["problems"])
        self.check(f'<test-run result="Passed">{FAIL}{SUCCESS}</test-run>', 1)
        self.check(f'<test-run result="Failed">{SUCCESS}</test-run>', 1)  # suite setup/teardown
        self.check(f'<test-run result="Passed" passed="2">{SUCCESS}</test-run>', 1)
        self.check(f'<test-run result="Passed">{SKIP}</test-run>', 1)
        self.check('<test-run result="Passed"/>', 1)

    def test_malformed_missing_and_junit_reports_are_not_verdicts(self):
        for xml in ["<test-run", None, "<testsuites/>"]:
            with self.subTest(xml=xml):
                self.check(xml, 2)


if __name__ == "__main__":
    unittest.main()
