"""Check the contents of the GitHub starter downloads against the installed skills."""

import contextlib
import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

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
            existing = dest / "game-loop.zip"
            existing.write_bytes(b"keep me")
            with self.assertRaisesRegex(ValueError, "empty"):
                package.starter_downloads(dest)
            self.assertEqual(existing.read_bytes(), b"keep me")
            self.assertEqual(list(dest.iterdir()), [existing])

    def test_starter_plugin_matches_zip_selection(self) -> None:
        manifest = package.REPO_ROOT / ".claude-plugin/marketplace.json"
        plugins = json.loads(manifest.read_text(encoding="utf-8"))["plugins"]
        starter, = (p for p in plugins if p["name"] == "game-starter")
        self.assertCountEqual([Path(path).name for path in starter["skills"]], package.STARTER_FILES)

    def test_starter_downloads_are_reproducible_self_contained_and_match_catalog(self) -> None:
        site = generate_site._site(generate_site.collect_skills(), "https://example.test")
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            guide = Path(tmp) / "release"
            package.starter_downloads(guide)
            first = {p.name: p.read_bytes() for p in guide.glob("*.zip")}
            self.assertEqual(set(first), {"game-loop.zip", "game-visuals.zip",
                                          "web-game-playtest.zip", "game-starter-plugin.zip",
                                          "my-game-codex.zip", "my-game-claude-code.zip"})
            expected_sums = "".join(f"{hashlib.sha256(first[name]).hexdigest()}  {name}\n"
                                    for name in sorted(first))
            self.assertEqual((guide / "SHA256SUMS.txt").read_bytes(), expected_sums.encode())
            self.assertCountEqual([p.name for p in guide.iterdir()], [*first, "SHA256SUMS.txt"])
            guide = Path(tmp) / "second"
            package.starter_downloads(guide)
            self.assertEqual((guide / "SHA256SUMS.txt").read_bytes(), expected_sums.encode())
            bundle = guide / "game-starter-plugin.zip"
            self.assertEqual(first.pop(bundle.name), bundle.read_bytes())
            plugin = stack.enter_context(zipfile.ZipFile(bundle))
            self.assertIsNone(plugin.testzip())
            manifest = json.loads(plugin.read("plugin.json"))
            self.assertEqual(manifest["name"], "game-starter")
            ui = manifest["extensions"]["com.openai"]["interface"]
            self.assertEqual(manifest["homepage"], manifest["repository"] + "#game-loop")
            self.assertEqual(ui["websiteURL"], manifest["homepage"])
            self.assertLessEqual(len(ui["shortDescription"]), 30)
            self.assertTrue(all(len(p) <= 128 for p in ui["defaultPrompt"]))
            self.assertTrue(plugin.read(ui["logo"].removeprefix("./")).startswith(b"\x89PNG"))
            for slug, folder, command in (("codex", ".agents", "$game-loop"),
                                          ("claude-code", ".claude", "/game-loop")):
                path = guide / f"my-game-{slug}.zip"
                self.assertEqual(first.pop(path.name), path.read_bytes())
                with zipfile.ZipFile(path) as project:
                    note = "My Game/Start here.txt"
                    self.assertIn(command, project.read(note).decode())
                    files = {f"My Game/{folder}/{rel}": rel for rel in plugin.namelist()
                             if rel.startswith("skills/") or rel in ("LICENSE", "NOTICE")}
                    self.assertCountEqual(project.namelist(), [note, *files])
                    for name, rel in files.items():
                        self.assertEqual(project.read(name), plugin.read(rel))
            expected = {"plugin.json", "assets/icon.png", "NOTICE", "LICENSE"}
            for filename, contents in first.items():
                path = guide / filename
                self.assertEqual(contents, path.read_bytes())
                name = path.stem
                root = site.by_name[name].path.parent
                files = {"SKILL.md", "agents/openai.yaml", "LICENSE", "NOTICE"}
                files.update(rel for _, rel in site.by_name[name].bundled_files()
                             if Path(rel).suffix in (".md", ".mjs", ".py"))
                with zipfile.ZipFile(path) as archive:
                    self.assertIsNone(archive.testzip())
                    self.assertCountEqual(archive.namelist(), [f"{name}/{f}" for f in files])
                    for rel in files:
                        base = package.REPO_ROOT if rel in ("LICENSE", "NOTICE") else root
                        self.assertEqual(archive.read(f"{name}/{rel}").decode(),
                                         (base / rel).read_text(encoding="utf-8"))
                        bundled = rel if rel in ("LICENSE", "NOTICE") else f"skills/{name}/{rel}"
                        expected.add(bundled)
                        self.assertEqual(archive.read(f"{name}/{rel}"), plugin.read(bundled))
            self.assertCountEqual(plugin.namelist(), expected)
