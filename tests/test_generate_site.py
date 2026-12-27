"""Regression tests for documentation output ownership and safe rebuilding."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate-site.py"
SPEC = importlib.util.spec_from_file_location("generate_site", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
generate_site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generate_site)


class GenerateSiteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.out = self.root / "site"
        self.root_patch = patch.object(generate_site, "REPO_ROOT", self.repo)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.write_skill()

    def write_skill(self, category: str = "disciplines") -> None:
        skill = self.repo / "skills" / category / "test-skill" / "SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text(
            "---\nname: test-skill\ndescription: A test skill.\n---\n\n# Test skill\n",
            encoding="utf-8",
        )

    def run_generator(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with patch("sys.argv", [str(SCRIPT), "--out", str(self.out), *args]), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = generate_site.main()
        return code, output.getvalue()

    def marker(self) -> Path:
        return self.out / generate_site.OUTPUT_MARKER

    def test_new_and_empty_output_generate_site(self) -> None:
        for name, create in (("new", False), ("empty", True)):
            with self.subTest(name=name):
                self.out = self.root / name
                if create:
                    self.out.mkdir()
                code, output = self.run_generator()
                self.assertEqual(code, 0, output)
                self.assertEqual(self.marker().read_text(), generate_site.OUTPUT_MARKER_CONTENT)
                self.assertTrue((self.out / "disciplines/test-skill/index.html").is_file())
                self.assertTrue((self.out / "sitemap.xml").is_file())

    def test_site_check_uses_decoded_text_and_reports_missing_canonical(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        page = self.out / "index.html"
        html = page.read_text(encoding="utf-8")
        prefix = '<meta name="description" content="'
        before, value = html.split(prefix, 1)
        after = value.split('"', 1)[1]
        command = [sys.executable, SCRIPT.with_name("check-site.py"), self.out]
        for n in (165, 166):
            text = before + prefix + "&quot;" * n + '"' + after
            if n == 166:
                text = text.replace('rel="canonical"', 'rel="other"')
            page.write_text(text, encoding="utf-8")
            check = subprocess.run(command, capture_output=True, text=True)
            if n == 165:
                self.assertNotIn("chars (>165)", check.stdout)
            else:
                self.assertEqual(check.returncode, 1)
                self.assertIn("description 166 chars", check.stdout)
                self.assertIn("missing canonical", check.stdout)
            self.assertEqual(check.stderr, "")

    def test_install_pages_name_each_agents_skills_directory(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        for slug, directory in (("cursor", ".cursor/skills/"), ("windsurf", ".devin/skills/")):
            with self.subTest(slug=slug):
                page = (self.out / "install" / slug / "index.html").read_text(encoding="utf-8")
                self.assertIn(f"Skills directory: <code>{directory}</code>", page)
                self.assertNotIn("The CLI writes to", page)
        cline = (self.out / "install/cline/index.html").read_text(encoding="utf-8")
        self.assertIn("enabled by default", cline)
        self.assertNotIn("experimental", cline)

    def test_install_pages_show_the_router_line_and_the_file_each_agent_reads(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        line = generate_site.ROUTER_LINE
        index = (self.out / "install/index.html").read_text(encoding="utf-8")
        self.assertIn(line, index)
        for file in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            self.assertIn(f"<code>{file}</code>", index)
        for slug, file in (("claude-code", "CLAUDE.md"), ("gemini-cli", "GEMINI.md"),
                           ("codex", "AGENTS.md"), ("cursor", "AGENTS.md")):
            with self.subTest(slug=slug):
                page = (self.out / "install" / slug / "index.html").read_text(encoding="utf-8")
                self.assertIn(line, page)
                self.assertIn(f"<code>{file}</code>", page)
        gemini = (self.out / "install/gemini-cli/index.html").read_text(encoding="utf-8")
        self.assertNotIn("<code>AGENTS.md</code>", gemini)
        cursor = (self.out / "install/cursor/index.html").read_text(encoding="utf-8")
        self.assertIn("Cursor (Grok Build)", cursor)
        self.assertIn("<code>-a grok</code>", cursor)
        claude = (self.out / "install/claude-code/index.html").read_text(encoding="utf-8")
        for page in (index, claude):
            self.assertIn("INSTALLATION.md#the-line-the-plugin-adds", page)
        # The Claude Code page leads with the plugin. The page for every agent leads with the common command.
        self.assertLess(claude.index("claude plugin install gamedev"), claude.index("npx skills add"))
        self.assertLess(index.index("npx skills add"), index.index("claude plugin install gamedev"))
        self.assertNotIn("claude plugin install", cursor)
        text = (self.out / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(generate_site.PLUGIN_CMD, text)
        self.assertIn(f"```text\n{line}\n```", text)
        self.assertIn(generate_site.INSTALL_CMD, text)
        self.assertIn("`GEMINI.md`", text)

    def test_non_empty_unmarked_output_is_never_cleaned(self) -> None:
        self.out.mkdir()
        sentinel = self.out / "keep.txt"
        sentinel.write_text("user data", encoding="utf-8")
        for args in ((), ("--clean",)):
            with self.subTest(args=args):
                code, _ = self.run_generator(*args)
                self.assertEqual(code, 1)
                self.assertEqual(sentinel.read_text(), "user data")
                self.assertFalse(self.marker().exists())

    def test_marker_requires_explicit_clean_and_correct_content(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        sentinel = self.out / "stale.html"
        sentinel.write_text("old generated page", encoding="utf-8")
        self.assertEqual(self.run_generator()[0], 1)
        self.assertTrue(sentinel.exists())
        self.marker().write_text("wrong generator", encoding="utf-8")
        self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertTrue(sentinel.exists())
        self.marker().write_text(generate_site.OUTPUT_MARKER_CONTENT, encoding="utf-8")
        code, output = self.run_generator("--clean")
        self.assertEqual(code, 0, output)
        self.assertFalse(sentinel.exists())
        self.assertTrue((self.out / "index.html").is_file())

    def test_invalid_sources_leave_existing_output_untouched(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        sentinel = self.out / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
        with patch.object(generate_site, "collect_skills", return_value=[]):
            self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertEqual(sentinel.read_text(), "keep")
        self.write_skill("unsupported-category")
        self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertEqual(sentinel.read_text(), "keep")

    def test_protected_output_paths_are_rejected_before_writing(self) -> None:
        for out in (self.repo, self.root, Path(self.repo.anchor)):
            with self.subTest(out=out):
                with self.assertRaises(ValueError):
                    generate_site.prepare_output(out, clean=True)
        self.assertTrue((self.repo / "skills").is_dir())

    def test_file_output_is_preserved(self) -> None:
        self.out.write_text("keep", encoding="utf-8")
        self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertEqual(self.out.read_text(), "keep")

    def test_symlink_output_and_marker_are_rejected(self) -> None:
        target = self.root / "target"
        target.mkdir()
        sentinel = target / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
        try:
            self.out.symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertEqual(sentinel.read_text(), "keep")
        self.out.unlink()
        self.out.mkdir()
        outside_marker = self.root / "outside-marker"
        outside_marker.write_text(generate_site.OUTPUT_MARKER_CONTENT, encoding="utf-8")
        self.marker().symlink_to(outside_marker)
        self.assertEqual(self.run_generator("--clean")[0], 1)
        self.assertTrue(self.marker().is_symlink())

    def test_skill_page_renders_the_playbook_and_escapes_raw_html(self) -> None:
        skill = self.repo / "skills" / "disciplines" / "test-skill" / "SKILL.md"
        skill.write_text(
            "---\nname: test-skill\ndescription: >\n  Does a thing. Use when it breaks.\n"
            "  Not for other things (`test-skill`).\n---\n\n# Test skill\n\n## Workflow\n\n"
            "1. Run `<project>` first.\n2. Then the code:\n\n   ```gdscript\n   var speed := 2.0\n   ```\n\n"
            "| Key | Value |\n|---|--:|\n| a | 1 |\n\n<script>alert(1)</script>\n"
            "See [the notes](references/notes.md).\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_generator()[0], 0)
        page = (self.out / "disciplines/test-skill/index.html").read_text(encoding="utf-8")
        self.assertIn('<h2 id="workflow">', page)
        self.assertIn('<figure class="code">', page)
        self.assertIn('<span class="tk-k">var</span>', page)
        self.assertIn("<code>&lt;project&gt;</code>", page)
        self.assertIn('<td style="text-align:right" class="nw">1</td>', page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("/blob/main/skills/disciplines/test-skill/references/notes.md", page)
        self.assertIn("Use it when", page)
        self.assertIn("Not for", page)

    def test_home_ships_the_pixel_world(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-world="home"', home)
        self.assertIn("world.js", home)
        self.assertIn("data-camp", home)
        self.assertTrue((self.out / "world.js").is_file())
        inner = (self.out / "disciplines/test-skill/index.html").read_text(encoding="utf-8")
        self.assertIn('data-world="lite"', inner)
        self.assertIn("data-world-front", home)
        self.assertNotIn("data-world-front", inner)
        world = (self.out / "world.js").read_text(encoding="utf-8")
        for name in generate_site.ART_LAYERS:
            self.assertTrue((self.out / "assets" / "art" / name).is_file(), name)
            self.assertIn(f'"{name}"', world)
        self.assertIn("assets/art/avatar.png", home)

    def test_search_index_lists_every_skill(self) -> None:
        self.assertEqual(self.run_generator()[0], 0)
        data = json.loads((self.out / "search.json").read_text(encoding="utf-8"))
        self.assertEqual([s["n"] for s in data["skills"]], ["test-skill"])
        self.assertEqual(data["skills"][0]["u"], "disciplines/test-skill/")
        index = (self.out / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("/disciplines/)", index)
        self.assertNotIn("/game-loop/", index)
        self.assertNotIn("/router/", index)

    def test_failed_generation_can_be_retried_with_clean(self) -> None:
        with patch.object(generate_site, "build_index", side_effect=RuntimeError("render failed")):
            with self.assertRaisesRegex(RuntimeError, "render failed"):
                self.run_generator()
        self.assertEqual(self.marker().read_text(), generate_site.OUTPUT_MARKER_CONTENT)
        self.assertEqual(self.run_generator("--clean")[0], 0)


class RealCatalogTests(unittest.TestCase):
    """Checks against the committed skills, so hand-written site data cannot drift."""

    def test_text_index_links_directly_to_published_skill_pages(self) -> None:
        base = "https://example.test/skills"
        site = generate_site._site(generate_site.collect_skills(), base)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            generate_site.build_text_index(out, site)
            index = (out / "llms.txt").read_text(encoding="utf-8")
            for name in ("game-loop", "game-visuals", "web-game-playtest"):
                self.assertIn(f"]({base}/{site.by_name[name].url_path})", index)
            self.assertNotIn(f"]({base}/game-loop/)", index)
            self.assertIn(f"]({base}/router/)", index)

    def test_router_line_matches_the_readme_and_install_docs(self) -> None:
        root = SCRIPT.parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertIn(generate_site.ROUTER_STEP, " ".join(readme.split()))
        for doc in ("README.md", "docs/INSTALLATION.md", "docs/COMPATIBILITY.md"):
            with self.subTest(doc=doc):
                self.assertIn(f"```text\n{generate_site.ROUTER_LINE}\n```",
                              (root / doc).read_text(encoding="utf-8"))
        for doc in ("README.md", "docs/INSTALLATION.md"):
            with self.subTest(doc=doc):
                text = (root / doc).read_text(encoding="utf-8")
                self.assertIn(f"```bash\n{generate_site.PLUGIN_CMD}\n```", text)
                self.assertIn(generate_site.INSTALL_CMD, text)
        guide = (root / "docs/INSTALLATION.md").read_text(encoding="utf-8")
        self.assertIn(f"{generate_site.INSTALL_CMD} &&\n  printf '\\n%s\\n' "
                      f"'{generate_site.ROUTER_LINE}' >> AGENTS.md\n", guide)
        self.assertIn("### The line the plugin adds", guide)

    def test_route_examples_name_real_skills(self) -> None:
        names = {s.name for s in generate_site.collect_skills()}
        for example in generate_site.ROUTE_EXAMPLES:
            with self.subTest(prompt=example["prompt"]):
                self.assertTrue(set(example["skills"]) <= names, example["skills"])
                if example["focus"]:
                    self.assertIn(example["focus"], generate_site.CATEGORIES)

    def test_every_engine_has_skills(self) -> None:
        skills = generate_site.collect_skills()
        for name, _version, _signal, category, prefix in generate_site.ENGINES:
            with self.subTest(engine=name):
                self.assertTrue(any(s.name.startswith(prefix) and s.category == category for s in skills))

    def test_every_category_has_display_metadata(self) -> None:
        self.assertEqual(set(generate_site.CATEGORIES), set(generate_site.CATEGORY_META))


if __name__ == "__main__":
    unittest.main()
