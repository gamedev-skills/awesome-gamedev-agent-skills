"""Runs the plugin's session-start command in the shells Claude Code may use for it.

Claude Code runs a hook command with `sh -c` on macOS and Linux. On Windows it uses Git Bash, or
PowerShell when Git Bash isn't installed. CI runs this file on all three systems.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POWERSHELL_ARGS = ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command"]


def shells() -> dict[str, list[str]]:
    git_bash = r"C:\Program Files\Git\bin\bash.exe"
    posix = shutil.which(git_bash) if sys.platform == "win32" else shutil.which("sh")
    found = {"sh": [posix, "-c"]} if posix else {}
    for name in ("pwsh", "powershell"):
        if path := shutil.which(name):
            found[name] = [path, *POWERSHELL_ARGS]
    return found


def commands() -> dict[str, str]:
    manifest = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    return {
        plugin["name"]: plugin["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        for plugin in manifest["plugins"] if "hooks" in plugin
    }


class SessionStartHookTests(unittest.TestCase):
    def test_command_prints_the_line_and_nothing_else_in_every_shell(self) -> None:
        self.assertTrue(shells())
        self.assertEqual(set(commands()), {"gamedev", "router"})
        for plugin, command in commands().items():
            line = (f"For any game-development task, load the `{plugin}:router` skill first "
                    "and follow the skill it points to.")
            for name, argv in shells().items():
                with self.subTest(plugin=plugin, shell=name):
                    # Claude Code writes the event to the hook's stdin, which echo never reads.
                    done = subprocess.run([*argv, command], input='{"source":"startup"}',
                                          capture_output=True, text=True, timeout=120)
                    self.assertEqual((done.returncode, done.stdout.strip(), done.stderr), (0, line, ""))


if __name__ == "__main__":
    unittest.main()
