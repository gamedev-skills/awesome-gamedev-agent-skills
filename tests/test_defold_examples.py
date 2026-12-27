"""Recreate the published Defold project. Set BOB_JAR (and optionally JAVA) to run it."""

from __future__ import annotations

import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "other-engines" / "defold-core"
BOB = os.environ.get("BOB_JAR")
TARGETS = {"win32": "x86_64-win32", "linux": "x86_64-linux"}


def block(source: str, prefix: str) -> str:
    markdown = (SKILL / source).read_text(encoding="utf-8")
    matches = [code for code in re.findall(r"^```\w+\n(.*?)^```", markdown, re.M | re.S)
               if code.startswith(prefix)]
    if len(matches) != 1:
        raise AssertionError(f"Expected one {prefix!r} example in {source}, found {len(matches)}")
    return matches[0]


def assemble(root: Path) -> None:
    def put(path: str, data: str) -> None:
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data, encoding="utf-8")

    for path, prefix in {
        "game.project": "[project]",
        "input/game.input_binding": "key_trigger {",
        "main/main.collection": 'name: "main"',
        "main/wave.collection": 'name: "wave"',
        "levels/level1.collection": 'name: "level1"',
        "main/player.go": 'components {\n  id: "player"',
        "main/loader.go": 'components {\n  id: "loader"',
        "main/main.atlas": "images {",
        "main/bullet.script": 'go.property("velocity"',
        "levels/level.script": "local LEVEL_DONE",
    }.items():
        put(path, block("references/file-formats.md", prefix))
    for ext, prefix in [("settings", "[bootstrap]"), ("collection", 'name: "smoke"'),
                        ("script", "-- Smoke-test bootstrap")]:
        put("test/smoke." + ext, block("references/build-and-run.md", prefix))

    # Minimal stubs for the resources omitted from the guide.
    put("main/enemy.go", "")
    put("main/bullet.go", 'components { id: "life" component: "/main/bullet.script" }\n')
    put("main/check.script", 'function init(self) msg.post("/player#player", "test_fire") end\n')

    # The engine captures callbacks at script load. Keep a local reference for synthetic input.
    player = block("SKILL.md", 'go.property("speed"')
    put("main/player.script", player + """
local simulate = on_input
function on_message(self, message_id)
    if message_id == hash("test_fire") then
        assert(self.speed == 250)
        assert(simulate(self, FIRE, { pressed = true }))
        print("PLAYER_OK")
    end
end
""")
    loader = block("SKILL.md", "-- excerpt from the loader")
    factories = block("SKILL.md", "-- factory component")
    wave = factories[factories.index("local ids ="):]
    loader = loader.replace("function init(self)", f"""function init(self)
{wave}
assert(leader ~= nil)
print("WAVE_OK")""")
    put("main/loader.script", loader.replace("-- safe to load the next level here", 'print("PROXY_OK")'))


class DefoldExamples(unittest.TestCase):
    def setUp(self) -> None:
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "project"
        assemble(self.root)

    def invoke(self, *args, timeout=30) -> str:
        result = subprocess.run(args, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", errors="replace", timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def test_published_files_resolve(self) -> None:
        self.invoke(sys.executable, SKILL / "scripts/check_defold_project.py")

    @unittest.skipUnless(BOB and sys.platform in TARGETS and platform.machine().lower() in ("amd64", "x86_64"),
                         "set BOB_JAR on x86_64 Linux or Windows with Java 25")
    def test_headless_bundle(self) -> None:
        output = self.root.parent / "out"
        self.invoke(os.environ.get("JAVA", "java"), "-jar", Path(BOB).resolve(), "--root", ".",
                    "--settings", "test/smoke.settings", "--platform", TARGETS[sys.platform],
                    "--archive", "--variant", "headless", "--bundle-output", output,
                    "build", "bundle", timeout=180)
        binaries = list(output.rglob("*.exe" if sys.platform == "win32" else "*.x86_64"))
        self.assertEqual(len(binaries), 1, binaries)
        log = self.invoke(binaries[0])
        self.assertNotIn("ERROR:", log)
        for marker in ("WAVE_OK", "PLAYER_OK", "level init", "PROXY_OK", "SMOKE done"):
            self.assertIn(marker, log)


if __name__ == "__main__":
    unittest.main()
