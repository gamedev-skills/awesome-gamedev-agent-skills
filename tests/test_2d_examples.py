"""Exercise the exact pygame-ce and LÖVE examples published in the skills."""
import importlib.metadata
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills" / "other-engines"
LOVE = os.environ.get("LOVE_BIN")  # Run only in an isolated, offscreen Linux environment.


def blocks(skill, lang):
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    return re.findall(r"```" + lang + r"\n(.*?)```", text, re.S)


def png_size(path):
    header = path.read_bytes()[:24]
    if not header.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError(f"Not a PNG: {path}")
    return struct.unpack(">II", header[16:24])


class PygameExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            importlib.metadata.version("pygame-ce")
        except importlib.metadata.PackageNotFoundError:
            raise unittest.SkipTest("Install pygame-ce to run the published example") from None

    def run_example(self, *args, code=0):
        with tempfile.TemporaryDirectory() as temp:
            source, = blocks("pygame-core", "python")
            (Path(temp) / "main.py").write_text(source, encoding="utf-8")
            env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
            result = subprocess.run([sys.executable, *args], cwd=temp, env=env,
                                    text=True, capture_output=True, timeout=15)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, code, output)
            if code == 0 and "--shot" in args:
                self.assertEqual(png_size(Path(temp) / "frame.png"), (320, 180))
            return output

    def test_no_external_sprite_or_display_needed(self):
        log = self.run_example("main.py", "--frames", "4", "--shot", "frame.png")
        self.assertIn("RUN OK frames=4", log)
        self.run_example("main.py", "--frames", "-1", code=2)
        self.run_example("main.py", "--shot", "frame.png", code=2)

    def test_fractional_diagonal_idle_and_edge_movement(self):
        self.run_example("-c", """
import pygame as pg
from main import Player
pg.init()
bounds = pg.display.set_mode((320, 180)).get_rect()
player = Player((24, 24))
keys = dict.fromkeys((pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_DOWN), 0)
player.update(1/60, keys)
assert player.rect.center == (24, 24)
keys[pg.K_RIGHT] = 1
player.update(1/240, keys)
assert player.rect.center == (24.5, 24)
before = pg.Vector2(player.rect.center)
keys[pg.K_DOWN] = 1
player.update(1/60, keys)
assert abs(before.distance_to(player.rect.center) - 2) < 1e-4
for _ in range(250):
    player.update(1/60, keys)
assert player.rect.bottomright == bounds.bottomright
pg.quit()
""")


@unittest.skipUnless(LOVE and sys.platform == "linux", "Set LOVE_BIN to an offscreen Linux LÖVE 11.5 binary")
class LoveExampleTests(unittest.TestCase):
    def run_example(self, *args, code=0, suffix=""):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            conf, main = blocks("love2d-core", "lua")
            (root / "conf.lua").write_text(conf, encoding="utf-8")
            (root / "main.lua").write_text(main + suffix, encoding="utf-8")
            env = dict(os.environ, HOME=temp, XDG_DATA_HOME=temp, SDL_VIDEODRIVER="offscreen",
                       EGL_PLATFORM="surfaceless", LIBGL_ALWAYS_SOFTWARE="1", ALSOFT_DRIVERS="null")
            result = subprocess.run([LOVE, ".", *args], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=25)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, code, output)
            if code == 0:
                self.assertEqual(png_size(root / "love/love-skill-demo/frame.png"), (960, 540))
            return output

    def test_scripted_run_and_capture(self):
        log = self.run_example("--frames", "4", "--shot", "frame.png")
        self.assertIn("RUN OK frames=4", log)

    def test_scripted_errors_never_wait_for_user_input(self):
        log = self.run_example("--frames", "0", code=1)
        self.assertIn("expected positive --frames count", log)
        log = self.run_example("--frames", "2", suffix="\nthis is not valid lua", code=1)
        self.assertIn("ERROR:", log)
        self.assertNotIn("RUN OK", log)
