"""The save-systems online-state check passes, cleans up, and fails when a rule is broken."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "disciplines" / "save-systems" / "scripts" / "check_online_state.py"

# rule -> (text in the script, text that breaks the rule)
BREAKS = {
    "one grant per player and day": (
        "grant_log (player TEXT, day TEXT, PRIMARY KEY (player, day))", "grant_log (player TEXT, day TEXT)"),
    "a repeated request returns its receipt": ("if prior is not None:", "if False:"),
    "grant and balance in one transaction": ('db.execute("BEGIN IMMEDIATE")', "pass"),
    "the reset is at midnight UTC": ("accepted_at.astimezone(timezone.utc).date()", "accepted_at.date()"),
    "a stale save is refused": ("WHERE player=? AND revision=?", "WHERE player=? AND revision>=?"),
    "a save touches one player": ("WHERE player=? AND revision=?", "WHERE ?<>'' AND revision=?"),
    "a save repeated after a lost reply is accepted": ("AND last_save=?", "AND last_save=? AND 0"),
    "scores stay in range": ("or not 0 <= claimed <= 100", ""),
    "a score matches its run": ("if run != (claimed,):", "if run is None:"),
    "the best score is kept": ("best=max(best, excluded.best)", "best=excluded.best"),
}


class OnlineStateCheckTests(unittest.TestCase):
    def run_script(self, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
        """Run in an empty folder that is also the temp folder, and check that nothing is left in it."""
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "TMPDIR": folder, "TEMP": folder, "TMP": folder}
            result = subprocess.run([sys.executable, str(script), *args], cwd=folder, env=env,
                                    capture_output=True, text=True, timeout=120)
            self.assertEqual(os.listdir(folder), [])
        return result

    def test_passes_and_leaves_no_files(self) -> None:
        result = self.run_script(SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_help_and_unknown_option(self) -> None:
        self.assertIn("usage:", self.run_script(SCRIPT, "--help").stdout)
        self.assertEqual(self.run_script(SCRIPT, "--nope").returncode, 2)

    def test_fails_when_a_rule_is_broken(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            for rule, (old, new) in BREAKS.items():
                with self.subTest(rule=rule):
                    self.assertEqual(source.count(old), 1)
                    broken = Path(folder) / "broken.py"
                    broken.write_text(source.replace(old, new), encoding="utf-8")
                    result = self.run_script(broken)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn("FAILED (", result.stderr)


if __name__ == "__main__":
    unittest.main()
