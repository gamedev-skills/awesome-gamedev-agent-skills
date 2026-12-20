"""Check project downloads against the installed catalog."""

import hashlib
import importlib.util
import io
import json
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tests.test_generate_site import generate_site


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "package-game-loop.py"
SPEC = importlib.util.spec_from_file_location("package_game_loop", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)


class PackageGameLoopTests(unittest.TestCase):
    def test_packaging_refuses_to_overwrite_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            existing = dest / "gamedev-skills.zip"
            existing.write_bytes(b"keep me")
            with self.assertRaisesRegex(ValueError, "empty"):
                package.starter_downloads(dest)
            self.assertEqual(existing.read_bytes(), b"keep me")
            self.assertEqual(list(dest.iterdir()), [existing])

    def build(self, *, plugin=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        name = "game-starter-plugin.zip" if plugin else "gamedev-skills.zip"
        builds = [Path(tmp.name) / n for n in ("first", "second")]
        for dest in builds:
            package.starter_downloads(dest, plugin=plugin)
            self.assertCountEqual([p.name for p in dest.iterdir()], [name, "SHA256SUMS.txt"])
            digest = hashlib.sha256((dest / name).read_bytes()).hexdigest()
            self.assertEqual((dest / "SHA256SUMS.txt").read_bytes(), f"{digest}  {name}\n".encode())
        self.assertEqual(*(p.joinpath(name).read_bytes() for p in builds))
        archive = zipfile.ZipFile(builds[0] / name)
        self.addCleanup(archive.close)
        self.assertIsNone(archive.testzip())
        return archive

    def assert_skills(self, archive, prefix, skills):
        expected = {"NOTICE", "LICENSE"}
        for skill in skills:
            root = skill.path.parent
            paths = {"SKILL.md", *(rel for _, rel in skill.bundled_files())}
            if (root / "agents/openai.yaml").exists():
                paths.add("agents/openai.yaml")
            for rel in paths:
                file = f"skills/{skill.name}/{rel}"
                expected.add(file)
                # The Git snapshot uses LF even in a Windows checkout.
                self.assertEqual(archive.read(prefix + file), (root / rel).read_bytes().replace(b"\r\n", b"\n"))
        for file in ("LICENSE", "NOTICE"):
            self.assertEqual(archive.read(prefix + file), (package.REPO_ROOT / file).read_bytes().replace(b"\r\n", b"\n"))
        return {prefix + rel for rel in expected}

    def test_one_project_contains_the_same_full_library_and_router_for_both_paths(self) -> None:
        archive = self.build()
        catalog = [*generate_site.collect_skills(), generate_site.load_router()]
        note = "My Game/Start here.txt"
        self.assertIn("Open this folder", archive.read(note).decode())
        agents = "My Game/AGENTS.md"
        self.assertIn("load the `router` skill first", archive.read(agents).decode())
        expected = {note, agents}
        for folder in (".agents", ".claude"):
            prefix = f"My Game/{folder}/"
            expected.update(self.assert_skills(archive, prefix, catalog))
        self.assertCountEqual(archive.namelist(), expected)
        # Game Loop's journal pointer holds a local path and must never ship.
        self.assertFalse([n for n in archive.namelist() if ".game-loop" in n.split("/")])
        self.assertTrue(all(stat.S_ISREG(entry.external_attr >> 16) for entry in archive.infolist()))

    def test_portable_plugin_is_available_separately_for_development(self) -> None:
        archive = self.build(plugin=True)
        manifest = json.loads(archive.read("plugin.json"))
        self.assertEqual(manifest["name"], "game-starter")
        ui = manifest["extensions"]["com.openai"]["interface"]
        self.assertEqual(manifest["homepage"], manifest["repository"] + "#game-loop")
        self.assertEqual(ui["websiteURL"], manifest["homepage"])
        self.assertLessEqual(len(ui["shortDescription"]), 30)
        self.assertTrue(all(len(p) <= 128 for p in ui["defaultPrompt"]))
        self.assertTrue(archive.read(ui["logo"].removeprefix("./")).startswith(b"\x89PNG"))
        catalog = {s.name: s for s in generate_site.collect_skills()}
        skills = [catalog[name] for name in ("game-loop", "game-visuals", "web-game-playtest")]
        expected = self.assert_skills(archive, "", skills)
        self.assertCountEqual(archive.namelist(), expected | {"plugin.json", "assets/icon.png"})

    def test_packaging_rejects_missing_skills_links_and_unsafe_paths(self) -> None:
        for bad in ("missing", "link", "traversal"):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as tmp:
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as z:
                    z.writestr(".claude-plugin/marketplace.json", json.dumps({
                        "plugins": [{"name": "gamedev", "skills": ["./router"]}]
                    }))
                    z.writestr("LICENSE", "test")
                    z.writestr("NOTICE", "test")
                    if bad != "missing":
                        z.writestr("router/SKILL.md", "test")
                        if bad == "link":
                            link = zipfile.ZipInfo("router/scripts/link")
                            link.external_attr = (stat.S_IFLNK | 0o777) << 16
                            z.writestr(link, "external")
                        else:
                            z.writestr("router/assets/../../escape", "external")
                with patch.object(package, "_snapshot", return_value=data.getvalue()):
                    with self.assertRaises(ValueError):
                        package.starter_downloads(Path(tmp))
                self.assertFalse(list(Path(tmp).iterdir()))
