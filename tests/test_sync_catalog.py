"""Tests for scripts/sync-catalog.py, on a copy of the real catalog files with stub skills."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "sync-catalog.py"
SPEC = importlib.util.spec_from_file_location("sync_catalog", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
sync_catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync_catalog)


class SyncCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.new_checkout()

    def new_checkout(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = Path(temp_dir.name)
        for name in sync_catalog.FILES:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            # A Windows checkout has CRLF. Copy as LF, which is what the repository stores.
            self.write(name, (REPO_ROOT / name).read_text(encoding="utf-8"))
        for path in (REPO_ROOT / "skills").glob("*/*/SKILL.md"):
            self.add_skill(path.parent.parent.name, path.parent.name)
        self.total = len(self.skill_paths())
        root_patch = patch.object(sync_catalog, "REPO_ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)

    def add_skill(self, category: str, name: str) -> None:
        path = self.root / "skills" / category / name / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(f"{name}\n", encoding="utf-8")

    def skill_paths(self) -> set[str]:
        return {"./" + p.parent.relative_to(self.root).as_posix() for p in self.root.glob("skills/*/*/SKILL.md")}

    def read(self, name: str) -> str:
        return (self.root / name).read_text(encoding="utf-8")

    def write(self, name: str, text: str) -> None:
        (self.root / name).write_text(text, encoding="utf-8", newline="\n")

    def run_script(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = sync_catalog.main(list(args))
        return code, output.getvalue()

    def git(self, *args: str, may_fail: bool = False) -> str:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
        done = subprocess.run(
            ["git", *identity, *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8"
        )
        self.assertTrue(may_fail or done.returncode == 0, done.stdout + done.stderr)
        return done.stdout

    def assert_catalog_is_right(self) -> None:
        """Compare every list and count with the folders, without using the script."""
        paths = self.skill_paths()
        bundles = {p["name"]: p["skills"] for p in json.loads(self.read(".claude-plugin/marketplace.json"))["plugins"]}
        self.assertCountEqual(bundles["gamedev"], ["./router", *paths])
        for category in sync_catalog.LABELS:
            self.assertCountEqual(bundles[category], [p for p in paths if p.startswith(f"./skills/{category}/")])
        self.assertEqual(bundles["router"], ["./router"])
        router = self.read("router/SKILL.md").split("\n## All skills\n")[1].split("\n## ")[0]
        self.assertCountEqual(
            [name for line in router.splitlines()[3:] for name in line.split("`")[1::2]],
            [p.rsplit("/", 1)[1] for p in paths],
        )
        readme = self.read("README.md")
        for text in (f"[{len(paths)} skills across", f"skills-{len(paths)}%20", f"        {len(paths)} specialized"):
            self.assertIn(text, readme)
        self.assertIn(f"**{len(paths)} skills and the router**", self.read("docs/INSTALLATION.md"))
        for name in sync_catalog.FILES:
            self.assertNotIn("<<<<<<<", self.read(name))

    def test_the_repository_is_up_to_date(self) -> None:
        self.assertEqual(sync_catalog.sync(REPO_ROOT, write=False), ([], []))

    def test_a_new_skill_updates_every_list_and_count(self) -> None:
        self.add_skill("other-engines", "pico8-core")
        self.add_skill("other-engines", "roblox-teleport")
        before = {name: self.read(name) for name in sync_catalog.FILES}

        code, output = self.run_script("--check")

        self.assertEqual(code, 1)
        self.assertIn("Run: python scripts/sync-catalog.py", output)
        self.assertEqual(before, {name: self.read(name) for name in sync_catalog.FILES})

        self.assertEqual(self.run_script()[0], 0)
        self.assert_catalog_is_right()
        count = sum(path.startswith("./skills/other-engines/") for path in self.skill_paths())
        self.assertIn(f"### Other engines — {count} ([`skills/other-engines/`]", self.read("README.md"))
        router = self.read("router/SKILL.md")
        self.assertRegex(router, r"- \*\*Roblox:\*\* [^*]*`roblox-teleport`\n")
        self.assertRegex(router, r"- \*\*Other engines:\*\* [^*]*`pico8-core`\n")
        self.assertEqual(self.run_script("--check")[0], 0)

        for name in ("pico8-core", "roblox-teleport"):
            shutil.rmtree(self.root / "skills" / "other-engines" / name)
        self.run_script()
        self.assertEqual(before, {name: self.read(name) for name in sync_catalog.FILES})

    def merge_two_branches(self, first: tuple[str, ...], second: tuple[str, ...], autocrlf: str) -> bool:
        """Branch twice from main, add skills on each, merge both. Returns True if git found conflicts."""
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", autocrlf)
        self.git("add", "-A")
        self.git("commit", "-qm", "main")
        for branch, skills in (("first", first), ("second", second)):
            self.git("checkout", "-q", "-b", branch, "main")
            for skill in skills:
                self.add_skill(*skill.split("/"))
            self.assertEqual(self.run_script()[0], 0)
            self.git("add", "-A")
            self.git("commit", "-qm", branch)
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--squash", "first")
        self.git("commit", "-qm", "merge first")
        self.git("checkout", "-q", "second")
        self.git("merge", "main", may_fail=True)
        return bool(self.git("ls-files", "--unmerged"))

    def test_one_run_fixes_the_second_of_two_new_skill_branches(self) -> None:
        cases = (
            # Different categories: git merges them, but both say 83.
            (("workflows/new-a",), ("disciplines/new-b",), False),
            # Same category and same router line: git reports conflicts.
            (("disciplines/new-a",), ("disciplines/new-b",), True),
            # A different number of skills: the counts conflict too.
            (("web-engines/new-a",), ("web-engines/new-b", "web-engines/new-c", "genres/new-d"), True),
        )
        for first, second, conflicts in cases:
            for autocrlf in ("false", "true"):  # "true" is the Windows default
                with self.subTest(first=first, second=second, autocrlf=autocrlf):
                    self.new_checkout()
                    self.assertEqual(self.merge_two_branches(first, second, autocrlf), conflicts)
                    self.assertEqual(self.run_script("--check")[0], 1)

                    code, output = self.run_script()

                    self.assertEqual(code, 0, output)
                    self.assertEqual(len(self.skill_paths()), self.total + len(first) + len(second))
                    self.assert_catalog_is_right()

    def test_a_conflict_in_written_text_is_left_for_a_person(self) -> None:
        readme = self.read("README.md")
        row = next(line for line in readme.splitlines() if line.startswith("| [`pygame-core`]"))
        conflict = f"<<<<<<< HEAD\n{row}\n=======\n{row} edited\n>>>>>>> main"
        self.write("README.md", readme.replace(row, conflict))

        code, output = self.run_script()

        self.assertEqual(code, 1)
        self.assertIn("README.md has a merge conflict", output)
        self.assertIn(conflict, self.read("README.md"))

    def test_a_missing_list_or_an_unknown_category_is_reported(self) -> None:
        self.write("router/SKILL.md", "# Router\n")
        self.add_skill("new-category", "new-skill")

        code, output = self.run_script()

        self.assertEqual(code, 1)
        self.assertIn("router/SKILL.md: cannot find the 'All skills' list", output)
        self.assertIn("skills/new-category is a new category", output)


if __name__ == "__main__":
    unittest.main()
