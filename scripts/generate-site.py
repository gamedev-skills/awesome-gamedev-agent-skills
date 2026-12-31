#!/usr/bin/env python3
"""Generate a static documentation site from the committed ``SKILL.md`` files.

Every page is built from the skills themselves, so the site cannot drift from them:
catalog entries come from skill frontmatter and every skill page renders the full
``SKILL.md`` playbook. Each generated page carries its own ``<title>``, meta
description, canonical URL and structured data.

Output is written to ``_site/`` (git-ignored) and is deployed by
``.github/workflows/pages.yml``. Static assets (stylesheet, script, fonts, icons) live in
``scripts/site/``. Nothing here mutates the skills.

Usage:
    python scripts/generate-site.py [--out _site] [--base-url URL] [--clean]

Existing non-empty output needs --clean and this generator's ownership marker.

No third-party dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import random
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_SRC = Path(__file__).resolve().parent / "site"
SPEAKOFLOW_BANNER = SITE_SRC.parents[1] / "docs" / "assets" / "speakoflow.png"  # shared with the README
DEFAULT_OUT = REPO_ROOT / "_site"
DEFAULT_BASE_URL = "https://gamedevskills.org"
REPO_SLUG = "gamedev-skills/awesome-gamedev-agent-skills"
REPO_URL = f"https://github.com/{REPO_SLUG}"
SPEAKOFLOW_URL = "https://github.com/AbhishekBarali/SpeakoFlow"
# Independent install counts for the repo (the hero's installs figure links here as proof).
SKILLS_SH_URL = f"https://www.skills.sh/{REPO_SLUG}"
GITHUB_BLOB = f"{REPO_URL}/blob/main"
GITHUB_TREE = f"{REPO_URL}/tree/main"
SKILLS_ADD = f"npx skills add {REPO_SLUG}"
INSTALL_CMD = f"{SKILLS_ADD} -y"
PLUGIN_MARKETPLACE = "awesome-gamedev-agent-skills"
# For Claude Code: the plugin adds the router line itself (see docs/INSTALLATION.md).
PLUGIN_CMD = f"claude plugin install gamedev --marketplace {REPO_SLUG}"
SITE_NAME = "awesome-gamedev-agent-skills"
# The line users add to their instruction file so the agent opens the router first, and the
# README "Quick start" sentence that introduces it. Both match README.md word for word.
ROUTER_LINE = "For any game-development task, load the `router` skill first and follow the skill it points to."
ROUTER_STEP = (
    "Then add this line to your project's `AGENTS.md` so your agent picks the right skill "
    "without being told. Gemini CLI reads `GEMINI.md` instead, and Claude Code reads `CLAUDE.md` "
    "instead when the project or a folder above it has one."
)

MAX_META_DESCRIPTION = 155
OUTPUT_MARKER = ".gamedev-skills-site"
OUTPUT_MARKER_CONTENT = "awesome-gamedev-agent-skills documentation output v1\n"

_md_spec = importlib.util.spec_from_file_location("gamedev_site_markdown", SITE_SRC / "markdown.py")
assert _md_spec is not None and _md_spec.loader is not None
markdown = importlib.util.module_from_spec(_md_spec)
_md_spec.loader.exec_module(markdown)

# Category slug -> (SEO heading, lead paragraph). Engine groups first.
CATEGORIES: dict[str, tuple[str, str]] = {
    "godot": (
        "Godot Agent Skills",
        "Skills that teach an AI coding agent Godot 4.8 — GDScript and C#, the scene "
        "tree, TileMapLayer, physics, shaders, headless tests and exporting.",
    ),
    "unity": (
        "Unity Agent Skills",
        "Skills covering Unity 6.7 LTS and 6.3 LTS — MonoBehaviour scripting, the Input "
        "System, 3D and 2D physics, Animator controllers, ScriptableObjects and builds.",
    ),
    "unreal": (
        "Unreal Engine Agent Skills",
        "Skills for Unreal Engine 5.9 — Blueprints, C++ gameplay framework, Enhanced "
        "Input, Behavior Trees with EQS and StateTree, Niagara and packaging.",
    ),
    "ebitengine": (
        "Ebitengine Agent Skills",
        "A skill for playable 2D games in Go with Ebitengine v2.10.7: input, "
        "rendering, text, audio, gameplay tests and platform builds.",
    ),
    "web-engines": (
        "Web Game Engine Agent Skills",
        "Playtest browser games and build with Phaser 4.3, PixiJS 8.23 and three.js r188.",
    ),
    "other-engines": (
        "Roblox, Bevy, pygame, LÖVE, Defold and PICO-8 Agent Skills",
        "Skills for Roblox (Luau, DataStores, UI, networking, characters, physics, Studio "
        "and economies), Bevy 0.20, pygame-ce 2.5.8, LÖVE 11.5, Defold 1.14.2 and PICO-8 0.2.7.",
    ),
    "disciplines": (
        "Game Development Discipline Skills",
        "Cross-engine concepts that load alongside whichever engine skill applies — "
        "AI, procedural generation, save systems, shaders, game feel and more.",
    ),
    "genres": (
        "Game Genre Skills",
        "Compositional templates that orchestrate engine and discipline skills for a "
        "specific genre, from platformers to card games.",
    ),
    "workflows": (
        "Game Development Workflow Skills",
        "Make a game with Game Loop, prototype a mechanic, enter a jam, document a project "
        "or publish on Steam or itch.io.",
    ),
}

# Category slug -> (display label, kind, short phrase for visitors).
CATEGORY_META: dict[str, tuple[str, str, str]] = {
    "godot": ("Godot", "engine", "GDScript, C#, scenes, physics, shaders and export"),
    "unity": ("Unity", "engine", "C#, input, physics, animation and builds"),
    "unreal": ("Unreal", "engine", "Blueprints, C++, AI, Niagara and packaging"),
    "ebitengine": ("Ebitengine", "engine", "playable 2D games in Go"),
    "web-engines": ("Web engines", "engine", "Phaser, PixiJS and three.js in the browser"),
    "other-engines": ("Other engines", "engine", "Roblox, Bevy, pygame, LÖVE, Defold and PICO-8"),
    "disciplines": ("Any engine", "discipline", "AI, saves, shaders, camera, audio and game feel"),
    "genres": ("Genres", "genre", "platformers, roguelikes, RPGs, tower defense and more"),
    "workflows": ("Workflows", "workflow", "Game Loop, jams, prototypes, Steam and itch.io"),
}

# Engines: (name, version or "", detection signal, category slug, skill-name prefix).
# Versions mirror docs/VERSION-SUPPORT.md; signals mirror router/SKILL.md section 1.
ENGINES: list[tuple[str, str, str, str, str]] = [
    ("Godot", "4.8", "project.godot", "godot", "godot-"),
    ("Unity", "6.7 LTS", "ProjectSettings/ProjectVersion.txt", "unity", "unity-"),
    ("Unreal Engine", "5.9", "*.uproject", "unreal", "unreal-"),
    ("Ebitengine", "2.10.7", "go.mod → ebiten/v2", "ebitengine", "ebitengine-"),
    ("Phaser", "4.3", "package.json → phaser", "web-engines", "phaser-"),
    ("PixiJS", "8.23", "package.json → pixi.js", "web-engines", "pixijs-"),
    ("three.js", "r188", "package.json → three", "web-engines", "threejs-"),
    ("Roblox", "", "*.rbxl(x) / Rojo project", "other-engines", "roblox-"),
    ("Bevy", "0.20", "Cargo.toml → bevy", "other-engines", "bevy-"),
    ("pygame-ce", "2.5.8", "*.py with import pygame", "other-engines", "pygame-"),
    ("LÖVE", "11.5", "conf.lua / main.lua", "other-engines", "love2d-"),
    ("Defold", "1.14.2", "game.project", "other-engines", "defold-"),
    ("PICO-8", "0.2.7", "*.p8 cart", "other-engines", "pico8-"),
]

# Real requests and the skills the router loads for them (README "What you can ask").
# Examples naming a skill that no longer exists are dropped, and a test checks them.
ROUTE_EXAMPLES: list[dict] = [
    {"label": "Double jump in Godot", "prompt": "Add a double jump to my Godot player", "engine": "Godot", "focus": "godot",
     "skills": ["godot-2d-movement", "platformer"]},
    {"label": "Unity RPG inventory", "prompt": "Make an inventory for my Unity RPG", "engine": "Unity", "focus": "unity",
     "skills": ["unity-scriptableobjects", "rpg", "save-systems"]},
    {"label": "Roguelike dungeon", "prompt": "Procedural dungeon roguelike in Godot", "engine": "Godot", "focus": "godot",
     "skills": ["godot-tilemap", "procedural-gen", "roguelike"]},
    {"label": "Puzzle in Ebitengine", "prompt": "Build a 2D puzzle in Go with Ebitengine", "engine": "Ebitengine", "focus": "ebitengine",
     "skills": ["game-loop", "ebitengine-game", "puzzle"]},
    {"label": "Ship to itch.io", "prompt": "Publish my game on itch with butler", "engine": "", "focus": "",
     "skills": ["itch-publish"]},
]

# Agent slug -> (display name, skills directory, note)
AGENTS: dict[str, tuple[str, str, str]] = {
    "claude-code": ("Claude Code", ".claude/skills/", ""),
    "cursor": ("Cursor (Grok Build)", ".cursor/skills/", "Cursor also reads the shared .agents/skills/ path."),
    "kiro": ("Kiro", ".kiro/skills/", "Kiro ignores the optional allowed-tools field; the skills here do not use it."),
    "codex": ("OpenAI Codex", ".agents/skills/", "Shared path used by several agents."),
    "gemini-cli": ("Gemini CLI", ".agents/skills/", "Shared path used by several agents."),
    "github-copilot": ("GitHub Copilot", ".agents/skills/", "Shared path used by several agents."),
    "windsurf": ("Windsurf / Devin Desktop", ".devin/skills/", "Also reads .agents/skills/ and the legacy .windsurf/skills/."),
    "cline": ("Cline", ".cline/skills/", "Skills are enabled by default when discovered. The skills CLI writes Cline installs to .agents/skills/; if they do not show, copy them into .cline/skills/."),
    "omp": ("Oh My Pi", ".omp/skills/", "Also reads the shared .agents/skills/ path; user-global skills live in ~/.omp/agent/skills/."),
}

# Agent slug -> (sentence, file label) for the router line where the file isn't simply AGENTS.md.
ROUTER_FILES: dict[str, tuple[str, str]] = {
    "claude-code": (
        "Then add this line to your project's `AGENTS.md` so Claude Code picks the right skill "
        "without being told. Claude Code reads `CLAUDE.md` instead when the project or a folder "
        "above it has one.",
        "AGENTS.md or CLAUDE.md",
    ),
    "gemini-cli": (
        "Then add this line to your project's `GEMINI.md` so Gemini CLI picks the right skill "
        "without being told.",
        "GEMINI.md",
    ),
}

# Agent marks shown in the hero (Simple Icons, CC0): (agent slug, logo file, label).
# Social proof shown in the hero. Update from GitHub (stars) and skills.sh (installs);
# the page refreshes both live when it can (GitHub API, skills.sh badge). skills.sh counts
# each skill separately, so one full install adds 83: label it "skill installs".
SOCIAL_STARS = 19656
SOCIAL_INSTALLS = "2.9M"  # skills.sh, 2026-12-31
SKILLS_SH_BADGE = f"https://www.skills.sh/b/{REPO_SLUG}"

# Pixel-art layers for the home page landscape (scripts/site/art/), drawn by world.js:
# a far mountain range and the near lakeshore where the org avatar's character sits.
ART_LAYERS = ["far.png", "near.png"]

AGENT_LOGOS: list[tuple[str, str, str]] = [
    ("claude-code", "claude", "Claude Code"),
    ("cursor", "cursor", "Cursor"),
    ("codex", "openai", "OpenAI Codex"),
    ("gemini-cli", "googlegemini", "Gemini CLI"),
    ("github-copilot", "githubcopilot", "GitHub Copilot"),
]

# Words kept capitalised when titles are set in sentence case.
PROPER_WORDS = {
    "Godot", "Unity", "Unreal", "Ebitengine", "Phaser", "PixiJS", "Bevy", "Defold", "Roblox",
    "Luau", "Studio", "Blueprints", "Niagara", "Steam", "Control", "Input", "System", "Enhanced",
    "Lua", "Go", "GDScript", "Loop", "Visuals",
}


# --------------------------------------------------------------------------- #
# Frontmatter parsing (stdlib only; handles nested `metadata:` unlike the
# validator's minimal parser, which only needs top-level keys).
# --------------------------------------------------------------------------- #

def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter, body). Frontmatter values are str or dict[str, str]."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text

    fm: dict = {}
    key_re = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
    i = 1
    while i < end:
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#") or raw[:1] in (" ", "\t"):
            i += 1
            continue
        m = key_re.match(raw)
        if not m:
            i += 1
            continue
        key, inline = m.group(1), m.group(2).strip()

        if inline in (">", "|", ">-", "|-", ">+", "|+"):
            block: list[str] = []
            j = i + 1
            while j < end and (not lines[j].strip() or lines[j][:1] in (" ", "\t")):
                block.append(lines[j].strip())
                j += 1
            fm[key] = " ".join(part for part in block if part)
            i = j
            continue

        if inline == "":
            # Possibly a nested map (e.g. `metadata:`).
            nested: dict[str, str] = {}
            j = i + 1
            while j < end and (lines[j][:1] in (" ", "\t")) and lines[j].strip():
                sub = key_re.match(lines[j].strip())
                if sub:
                    nested[sub.group(1)] = sub.group(2).strip()
                j += 1
            fm[key] = nested if nested else ""
            i = j
            continue

        fm[key] = inline
        i += 1

    return fm, "\n".join(lines[end + 1:])


def first_heading(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def meta_description(text: str, limit: int = MAX_META_DESCRIPTION) -> str:
    """Trim to `limit` chars on a word boundary without cutting mid-word."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,.;:—-")
    return f"{cut}…"


def split_description(text: str) -> tuple[str, str, str]:
    """Split a skill description into (what it is, when to use it, what it is not for)."""
    text = " ".join(text.split())
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z(`])", text)
    summary: list[str] = []
    use: list[str] = []
    not_for: list[str] = []
    bucket = summary
    for s in sentences:
        if s.startswith("Not "):
            bucket = not_for
        elif s.startswith(("Use ", "Pair ", "Load ")):
            bucket = use
        bucket.append(s)
    return " ".join(summary), " ".join(use), " ".join(not_for)


def strip_md(text: str) -> str:
    """Plain text for meta tags and search: drop backticks and paired emphasis markers.

    A lone star stays, so "A* pathfinding" keeps its name.
    """
    text = text.replace("`", "")
    text = re.sub(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    return re.sub(r"(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])", r"\1", text)


# Lowercase command and tool names that stay lowercase at the start of a phrase.
LOWERCASE_NAMES = {"butler", "steamcmd"}


def capfirst(text: str) -> str:
    """Capitalise the first letter, unless the phrase starts with a code or tool name.

    'class_name and …', 'main.lua callbacks', 'travel() does nothing', 'baseCost or …',
    'glTF loading' and 'butler push' keep their spelling.
    """
    word = re.split(r"[\s,;:]", text, maxsplit=1)[0].rstrip(".")
    if (re.search(r"[_@()]|\.\w", word) or re.match(r"[a-z]+[A-Z]", word)
            or word.lower() in LOWERCASE_NAMES):
        return text
    return text[:1].upper() + text[1:]


def skill_count(n: int) -> str:
    return f"{n} skill{'s' if n != 1 else ''}"


def trigger_parts(use: str) -> tuple[str, str]:
    """('Use it when', 'the controller will not move…') from a 'Use when …' sentence."""
    for prefix, label in (("Use when ", "Use it when"), ("Use for ", "Use it for"), ("Use on ", "Use it on"),
                          ("Use to ", "Use it to")):
        if use.startswith(prefix):
            return label, capfirst(use[len(prefix):])
    return "Use it", use


def not_for_text(not_for: str) -> str:
    rest = not_for[len("Not for "):] if not_for.startswith("Not for ") else not_for
    return capfirst(rest)


def display_title(heading: str) -> str:
    """'Godot Physics (4.x, 2D + 3D)' -> 'Godot physics': no parentheticals, sentence case."""
    text = re.sub(r"\s*\([^()]*\)", "", heading).strip() or heading
    words = text.split(" ")
    for k in range(1, len(words)):
        w = words[k]
        if w.isalpha() and w[:1].isupper() and w[1:].islower() and w not in PROPER_WORDS:
            words[k] = w.lower()
    return " ".join(words)


# --------------------------------------------------------------------------- #
# Skill model
# --------------------------------------------------------------------------- #

class Skill:
    def __init__(self, path: Path) -> None:
        fm, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        meta = fm.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}

        self.path = path
        self.name: str = str(fm.get("name", path.parent.name))
        self.description: str = str(fm.get("description", ""))
        self.compatibility: str = str(fm.get("compatibility", ""))
        self.engine: str = meta.get("engine", "")
        self.difficulty: str = meta.get("difficulty", "")
        self.heading: str = first_heading(body) or self.name
        self.category: str = meta.get("category", "") or path.parent.parent.name
        self.rel_source: str = path.relative_to(REPO_ROOT).as_posix()
        self.body: str = body
        self.summary, self.use_when, self.not_for = split_description(self.description)
        self.words = len(re.findall(r"\w+", body))
        self.lines = body.count("\n") + 1

    @property
    def url_path(self) -> str:
        return f"{self.category}/{self.name}/"

    @property
    def kind(self) -> str:
        return CATEGORY_META.get(self.category, ("", "engine", ""))[1]

    @property
    def engine_info(self) -> tuple[str, str] | None:
        for name, version, _signal, _cat, prefix in ENGINES:
            if self.name.startswith(prefix):
                return name, version
        return None

    @property
    def tag(self) -> str:
        """Short visitor label: the engine name, or the cross-engine group."""
        info = self.engine_info
        if info:
            return info[0]
        return CATEGORY_META.get(self.category, (self.category, "", ""))[0]

    @property
    def pin(self) -> str:
        info = self.engine_info
        if info:
            return f"{info[0]} {info[1]}".strip()
        return "Any engine" if self.kind != "engine" else ""

    @property
    def title(self) -> str:
        return display_title(self.heading)

    def title_without_engine(self) -> str:
        """'Godot 2D movement' -> '2D movement', for lists already grouped by that engine."""
        info = self.engine_info
        title = self.title
        if info:
            for prefix in (f"{info[0]} ", f"{info[0].split()[0]} "):
                rest = title[len(prefix):] if title.startswith(prefix) else ""
                # "Ebitengine game" stays whole: "Game" alone says nothing.
                if rest and rest.lower() not in ("game", "core"):
                    return capfirst(rest)
        return title

    @property
    def blurb(self) -> str:
        """One line for cards: what the skill covers, without repeating its title or engine."""
        text = strip_md(self.summary).rstrip(".")
        head, sep, tail = text.partition(": ")
        if sep and len(tail) > 20:
            text = tail
        info = self.engine_info
        if info:
            text = re.sub(rf"^{re.escape(info[0])}(\s+v?[\d.]+(\s+LTS)?)?\s+", "", text)
        text = re.sub(r"^Unreal Engine 5 \(UE 5\.\d+\)\s+", "", text)
        text = re.sub(r"\s*\bengine-neutral\b,?\s*", " ", text, flags=re.I)
        text = re.sub(r"\s+in any (engine|language)\b", "", text)
        text = " ".join(text.replace(", with ", " with ").split())
        return meta_description(capfirst(text), 120)

    @property
    def rel_dir(self) -> str:
        return self.path.parent.relative_to(REPO_ROOT).as_posix()

    def bundled_files(self) -> list[tuple[str, str]]:
        """(folder, relative path) for references/, scripts/ and assets/ shipped with the skill."""
        out: list[tuple[str, str]] = []
        for folder in ("references", "scripts", "assets"):
            d = self.path.parent / folder
            if d.is_dir():
                for f in sorted(p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
                    out.append((folder, f.relative_to(self.path.parent).as_posix()))
        return out


def collect_skills() -> list[Skill]:
    skills_dir = REPO_ROOT / "skills"
    files = sorted(skills_dir.rglob("SKILL.md")) if skills_dir.is_dir() else []
    return [Skill(p) for p in files]


def load_router() -> Skill | None:
    path = REPO_ROOT / "router" / "SKILL.md"
    if not path.is_file():
        return None
    router = Skill(path)
    router.category = "router"
    return router


def engines_verified_on() -> str:
    """The 'Last verified' date in docs/VERSION-SUPPORT.md, or '' when absent."""
    path = REPO_ROOT / "docs" / "VERSION-SUPPORT.md"
    if not path.is_file():
        return ""
    m = re.search(r"Last verified \*\*(\d{4}-\d{2}-\d{2})\*\*", path.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def engine_anchor(name: str) -> str:
    return "engine-" + re.sub(r"[^a-z0-9]+", "", name.lower().replace("ö", "o"))


def month_year(iso: str) -> str:
    months = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]
    try:
        y, m, _d = iso.split("-")
        return f"{months[int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return ""


def join_names(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


# --------------------------------------------------------------------------- #
# HTML helpers
# --------------------------------------------------------------------------- #

esc = html.escape
CUR = ' aria-current="page"'

ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
<symbol id="i-download" viewBox="0 0 16 16"><path d="M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-down" viewBox="0 0 16 16"><path d="M8 3v10M4 9l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-copy" viewBox="0 0 16 16"><rect x="5.5" y="5.5" width="8" height="8" rx="2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 3.5v-.5a1 1 0 0 0-1-1h-6a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h.5" fill="none" stroke="currentColor" stroke-width="1.4"/></symbol>
<symbol id="i-check" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-search" viewBox="0 0 16 16"><circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10.4 10.4L14 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
<symbol id="i-arrow" viewBox="0 0 16 16"><path d="M3 8h9.5M8.5 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-github" viewBox="0 0 16 16"><path fill="currentColor" d="M8 .5a7.5 7.5 0 0 0-2.37 14.62c.37.07.5-.16.5-.36v-1.3c-2.08.45-2.52-.9-2.52-.9-.34-.86-.83-1.1-.83-1.1-.68-.46.05-.45.05-.45.75.05 1.15.77 1.15.77.67 1.14 1.75.81 2.18.62.07-.48.26-.81.47-1-1.66-.19-3.41-.83-3.41-3.7 0-.82.29-1.49.77-2.01-.08-.19-.33-.95.07-1.98 0 0 .63-.2 2.06.77a7.1 7.1 0 0 1 3.75 0c1.43-.97 2.06-.77 2.06-.77.4 1.03.15 1.79.07 1.98.48.52.77 1.19.77 2.01 0 2.88-1.75 3.51-3.42 3.7.27.23.51.68.51 1.37v2.03c0 .2.13.44.51.36A7.5 7.5 0 0 0 8 .5z"/></symbol>
<symbol id="i-star" viewBox="0 0 16 16"><path d="M8 1.8l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6z" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></symbol>
<symbol id="i-file" viewBox="0 0 16 16"><path d="M4 1.75h5l3 3v9.5H4z M9 1.75v3h3" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></symbol>
<symbol id="i-menu" viewBox="0 0 16 16"><path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
<symbol id="i-chev" viewBox="0 0 16 16"><path d="M4.5 6.5L8 10l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</svg>"""

def logo(root: str) -> str:
    """The org's GitHub avatar: a pixel-art developer with a sprout, playing a handheld."""
    return f'<img class="logo" src="{root}assets/art/avatar.png" alt="" width="28" height="28">'


def icon(name: str, cls: str = "ico") -> str:
    return f'<svg class="{cls}" aria-hidden="true" viewBox="0 0 16 16"><use href="#i-{name}"/></svg>'


def asset_version(*paths: Path) -> str:
    h = hashlib.sha1()
    for p in paths:
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def logo_svg(name: str) -> str:
    """An agent mark from scripts/site/logos, recoloured to currentColor."""
    path = SITE_SRC / "logos" / f"{name}.svg"
    if not path.is_file():
        return ""
    svg = path.read_text(encoding="utf-8")
    m = re.search(r'<path d="([^"]+)"', svg)
    if not m:
        return ""
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="{m.group(1)}"/></svg>'


def unbreakable_slug(text: str) -> str:
    """Let a long command wrap only after the slash, never inside the repo or org name."""
    org, repo = REPO_SLUG.split("/")
    text = text.replace(REPO_SLUG, f'<span class="nw">{org}/</span><wbr><span class="nw">{repo}</span>')
    return text.replace(f"@{PLUGIN_MARKETPLACE}", f'@<wbr><span class="nw">{PLUGIN_MARKETPLACE}</span>')


def install_box(cmd: str = INSTALL_CMD, size: str = "", label: str = "Copy install command") -> str:
    parts = esc(cmd).split(" ")
    shown = f'<span class="nw">{" ".join(parts[:3])}</span> ' + " ".join(
        f'<span class="nw">{p}</span>' if p.startswith("--") or not p.count("/") else unbreakable_slug(p)
        for p in parts[3:]
    )
    return (
        f'<div class="install {size}"><div class="install-in">'
        f'<code class="install-cmd"><span class="prompt" aria-hidden="true">$</span> {shown}</code>'
        f'<button class="btn-copy" type="button" data-copy="{esc(cmd)}" aria-label="{esc(label)}">'
        f'{icon("copy")}<span>Copy</span></button>'
        "</div></div>"
    )


def cmd_block(lines: list[str], label: str = "Shell") -> str:
    code = "\n".join(lines)
    block = unbreakable_slug(markdown.code_block(code, "bash"))
    return block.replace('<figure class="code">', '<figure class="code cmd">', 1).replace(
        "<span>Shell</span>", f"<span>{esc(label)}</span>", 1)


def router_step(slug: str = "", display: str = "") -> str:
    """The router line under an install box, naming the instruction file the agent reads."""
    if slug in ROUTER_FILES:
        sentence, file_label = ROUTER_FILES[slug]
    elif display:
        sentence = ROUTER_STEP.split(" so ", 1)[0] + f" so {display} picks the right skill without being told."
        file_label = "AGENTS.md"
    else:
        sentence, file_label = ROUTER_STEP, "AGENTS.md"
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(sentence))
    block = markdown.code_block(ROUTER_LINE, "text").replace(
        '<figure class="code">', '<figure class="code cmd">', 1).replace(
        "<span>Text</span>", f"<span>{esc(file_label)}</span>", 1)
    return f'<div class="router-step"><p>{text}</p>{block}</div>'


def plugin_step(lead: str) -> str:
    """The Claude Code plugin command, introduced by ``lead``."""
    return (
        f'<div class="router-step"><p class="next">{lead} '
        f'(<a href="{GITHUB_BLOB}/docs/INSTALLATION.md#the-line-the-plugin-adds">what it adds and how to turn it off</a>).</p>'
        f'{cmd_block([PLUGIN_CMD], "Claude Code")}</div>'
    )


def breadcrumb(items: list[tuple[str, str]]) -> str:
    parts = []
    for k, (label, href) in enumerate(items):
        if href and k < len(items) - 1:
            parts.append(f'<li><a href="{esc(href)}">{esc(label)}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{esc(label)}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(parts)}</ol></nav>'


def jsonld(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def breadcrumb_ld(items: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": k + 1, "name": name, "item": url}
            for k, (name, url) in enumerate(items)
        ],
    }


def aurora(cls: str = "") -> str:
    """Retired: the pixel-world canvas now provides the atmosphere on every page."""
    return ""


def tidy_playbook(html_: str) -> str:
    """'**Symptom** → cause' list items: drop the arrow and set the symptom as a lead-in."""
    return re.sub(
        r"(<li>(?:<p>)?)<strong>((?:(?!</strong>).)*)</strong>\s*→\s*",
        r'\1<strong class="lead-in">\2</strong> ',
        html_,
    )


class Site:
    """Shared state for rendering: skills, lookup tables and the base URL."""

    def __init__(self, skills: list[Skill], base_url: str, router: Skill | None) -> None:
        self.skills = skills
        self.base_url = base_url
        self.router = router
        self.by_name = {s.name: s for s in skills}
        self.by_cat: dict[str, list[Skill]] = {}
        for s in skills:
            self.by_cat.setdefault(s.category, []).append(s)
        self.verified = engines_verified_on()
        self.css_v = asset_version(SITE_SRC / "styles.css")
        self.js_v = asset_version(SITE_SRC / "site.js")
        self.world_v = asset_version(SITE_SRC / "world.js")
        self.has_og = (SITE_SRC / "og.jpg").is_file()
        self.examples = [
            ex for ex in ROUTE_EXAMPLES if all(name in self.by_name for name in ex["skills"])
        ]

    # -- links ------------------------------------------------------------- #

    def skill_link(self, name: str, root: str) -> str | None:
        s = self.by_name.get(name)
        if s:
            return f"{root}{s.url_path}"
        if name == "router" and self.router:
            return f"{root}router/"
        return None

    def skill_label(self, name: str) -> str | None:
        s = self.by_name.get(name)
        if s:
            return s.title
        if name == "router" and self.router:
            return "the router"
        return None

    def inline(self, text: str, root: str, skip: str = "") -> str:
        """Inline markdown with skill names shown as linked titles."""
        renderer = markdown.Renderer(
            code_link=lambda code: self.skill_link(code, root) if code != skip else None,
            code_label=self.skill_label,
        )
        return renderer.inline(text)

    def link_resolver(self, skill: Skill, root: str):
        """Rewrite links in a playbook: sibling SKILL.md → site page, other files → GitHub."""

        def resolve(url: str) -> str:
            if re.match(r"^[a-z][a-z0-9+.-]*:", url) or url.startswith("#"):
                return url
            path, _, frag = url.partition("#")
            target = (skill.path.parent / path).resolve()
            try:
                rel = target.relative_to(REPO_ROOT.resolve()).as_posix()
            except ValueError:
                return url
            if target.name == "SKILL.md":
                link = self.skill_link(target.parent.name, root)
                if link:
                    return link + (f"#{frag}" if frag else "")
            kind = "tree" if target.is_dir() else "blob"
            return f"{REPO_URL}/{kind}/main/{rel}" + (f"#{frag}" if frag else "")

        return resolve

    def engine_count(self, prefix: str) -> int:
        return sum(1 for s in self.skills if s.name.startswith(prefix))

    # -- page shell --------------------------------------------------------- #

    def page(
        self,
        *,
        title: str,
        description: str,
        canonical: str,
        body: str,
        depth: int,
        nav: str = "",
        ld: list[dict] | None = None,
        body_class: str = "",
        root: str | None = None,
    ) -> str:
        if root is None:
            root = "../" * depth if depth else ""
        og_image = f"{self.base_url}/assets/og.jpg?v=3" if self.has_og else ""
        og = (
            f'<meta property="og:image" content="{esc(og_image)}">\n'
            '<meta property="og:image:width" content="1200">\n'
            '<meta property="og:image:height" content="630">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            if og_image else '<meta name="twitter:card" content="summary">\n'
        )
        ld_html = "\n".join(jsonld(d) for d in (ld or []))
        nav_items = [
            ("skills", "Skills", f"{root}#skills"),
            ("engines", "Engines", f"{root}#engines"),
            ("install", "Install", f"{root}install/"),
        ]
        nav_html = "".join(
            f'<a href="{href}"{CUR if key == nav else ""}>{label}</a>' for key, label, href in nav_items
        )
        menu_html = "".join(f'<a href="{href}">{label}</a>' for _key, label, href in nav_items) + (
            f'{f'<a href="{root}router/">How it picks skills</a>' if self.router else ''}<a href="{REPO_URL}">GitHub</a>'
        )
        front = (
            '<canvas class="world-front" data-world-front aria-hidden="true"></canvas>\n'
            if body_class == "home"
            else ""
        )
        return f"""<!DOCTYPE html>
<html lang="en" data-root="{root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#140d1d">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
{og}<link rel="icon" href="{root}assets/art/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{root}assets/art/apple-touch-icon.png">
<link rel="preload" href="{root}assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/instrument-serif.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/instrument-serif-italic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}styles.css?v={self.css_v}">
<script>document.documentElement.classList.add("js")</script>
<script src="{root}site.js?v={self.js_v}" defer></script>
<script src="{root}world.js?v={self.world_v}" defer></script>
{ld_html}
</head>
<body class="{body_class}">
<canvas class="world" data-world="{"home" if body_class == "home" else "lite"}" aria-hidden="true"></canvas>
{ICONS}
<a class="skip" href="#main">Skip to main content</a>
<header class="nav">
<div class="nav-in">
<a class="brand" href="{root}">{logo(root)}<span>gamedev-skills</span></a>
<nav class="nav-links" aria-label="Primary">{nav_html}</nav>
<div class="nav-actions">
<button class="search-trigger" type="button" data-search-open aria-label="Search skills">{icon("search")}<span>Search skills</span><kbd>/</kbd></button>
<a class="gh-btn" href="{REPO_URL}">{icon("github")}<span class="gh-label">GitHub</span></a>
<details class="menu"><summary aria-label="Menu">{icon("menu")}</summary><nav class="menu-panel" aria-label="Menu">{menu_html}</nav></details>
</div>
</div>
</header>
<main id="main">
{body}
</main>
{self.footer(root)}
{front}{self.palette()}
<p class="vh" role="status" aria-live="polite" data-announce></p>
</body>
</html>
"""

    def footer(self, root: str) -> str:
        updated = month_year(self.verified)
        updated_html = f" · Updated {updated}" if updated else ""
        return f"""<footer class="footer">
<div class="footer-in">
<a class="brand" href="{root}">{logo(root)}<span>gamedev-skills</span></a>
<nav class="footer-links" aria-label="Footer">
<a href="{root}#skills">Skills</a>
<a href="{root}install/">Install</a>
{f'<a href="{root}router/">How it picks skills</a>' if self.router else ''}
<a href="{GITHUB_BLOB}/CONTRIBUTING.md">Contribute</a>
<a href="{REPO_URL}">GitHub</a>
</nav>
</div>
<p class="footer-note">Open source · Apache-2.0{updated_html} · Made by <a href="https://github.com/AbhishekBarali">Abhishek Barali</a></p>
</footer>"""

    def palette(self) -> str:
        return f"""<dialog class="palette" data-palette aria-label="Search skills">
<form method="dialog" class="palette-in">
<label class="palette-field">{icon("search")}<span class="vh">Search skills</span>
<input type="search" data-palette-input placeholder="Search skills — try “double jump” or “Roblox”" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-haspopup="listbox" aria-controls="palette-results" aria-autocomplete="list">
<kbd>Esc</kbd></label>
<p class="pr-empty" role="status" data-palette-status hidden></p>
<ul class="palette-results" id="palette-results" role="listbox" data-palette-results aria-label="Results"></ul>
</form>
</dialog>"""

    # -- shared fragments --------------------------------------------------- #

    def skill_card(self, s: Skill, root: str, *, show_tag: bool = True, short: bool = False,
                   anchor: str = "") -> str:
        kind = s.kind
        id_attr = f' id="{anchor}"' if anchor else ""
        tag = f'<span class="tag"><i></i>{esc(s.tag)}</span>' if show_tag else ""
        title = s.title_without_engine() if short else s.title
        return (
            f'<a class="card skill-card{" no-tag" if not show_tag else ""}"{id_attr} href="{root}{s.url_path}" '
            f'style="--k:var(--k-{kind})">{tag}'
            f"<h3>{esc(title)}</h3>"
            f"<p>{esc(s.blurb)}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
        )

    def side_nav(self, root: str, current_cat: str, current_skill: str = "") -> str:
        groups = []
        for slug in CATEGORIES:
            group = self.by_cat.get(slug, [])
            if not group:
                continue
            label, kind, _ = CATEGORY_META[slug]
            is_open = slug == current_cat
            single_engine = len([e for e in ENGINES if e[3] == slug]) == 1
            items = ""
            if is_open:
                items = "<ul>" + "".join(
                    f'<li><a href="{root}{s.url_path}"{CUR if s.name == current_skill else ""}>'
                    f"{esc(s.title_without_engine() if single_engine else s.title)}</a></li>"
                    for s in group
                ) + "</ul>"
            cur = CUR if is_open and not current_skill else ""
            groups.append(
                f'<li class="{"open" if is_open else ""}" style="--k:var(--k-{kind})">'
                f'<a href="{root}{slug}/"{cur}><span><i></i>{esc(label)}</span><b>{len(group)}</b></a>{items}</li>'
            )
        extra = ""
        if self.router:
            extra = (
                f'<p class="side-extra"><a href="{root}router/"{CUR if current_cat == "router" else ""}>'
                "How it picks skills</a></p>"
            )
        return (
            '<aside class="side" aria-label="Browse skills"><details class="side-box" data-side open>'
            f'<summary>{icon("menu")}<span>Browse skills</span>{icon("chev", "ico chev")}</summary>'
            f'<div class="side-scroll"><ul class="side-list">{"".join(groups)}</ul>{extra}</div></details></aside>'
        )


# --------------------------------------------------------------------------- #
# Page builders
# --------------------------------------------------------------------------- #

def write(out: Path, rel: str, content: str) -> None:
    target = out / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def _site(skills: list[Skill], base_url: str) -> Site:
    return Site(skills, base_url, load_router())


# The drone from the pixel world, as a small inline icon for the demo's agent reply.
DRONE_ICON_ROWS = [
    ".......aa.......",
    ".......oo.......",
    "....oooooooo....",
    "...obbbbbbbbo...",
    "..obbbbbbbbbbo..",
    ".obbvvvvvvvvbbo.",
    ".obvveevveevvbo.",
    ".obvveevveevvbo.",
    ".obvveevveevvbo.",
    ".obbvvvvvvvvbbo.",
    "..osbbbbbbbbso..",
    "...oossssssoo...",
    "......o..o......",
]
DRONE_ICON_COLORS = {"o": "#1f1026", "b": "#fff1dc", "s": "#e7c6a7", "v": "#2b1636", "a": "#ffb547", "e": "#8ff7d4"}


def drone_icon() -> str:
    rects = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1" fill="{DRONE_ICON_COLORS[ch]}"/>'
        for y, row in enumerate(DRONE_ICON_ROWS)
        for x, ch in enumerate(row)
        if ch in DRONE_ICON_COLORS
    )
    return f'<svg viewBox="0 0 16 13" aria-hidden="true" shape-rendering="crispEdges">{rects}</svg>'


CARD_KIND_LABEL = {"Genres": "Genre", "Workflows": "Workflow"}


def demo_card(sk: "Skill") -> dict:
    return {
        "u": sk.url_path,
        "k": sk.kind,
        "tag": CARD_KIND_LABEL.get(sk.tag, sk.tag),
        "title": sk.title_without_engine(),
        "desc": sk.blurb,
    }


def demo_status(engine: str, n: int) -> str:
    count = f"{n} skill{'s' if n != 1 else ''}"
    return f"Loading <b>{count}</b> for <b>{esc(engine)}</b>" if engine else f"Loading <b>{count}</b>. No engine needed."


def demo_html(site: Site) -> str:
    """Example requests as tabs; each shows the request and the skill cards the agent loads."""
    if not site.examples:
        return ""
    total = len(site.skills)
    data = [
        {
            "label": ex.get("label") or ex["prompt"],
            "prompt": ex["prompt"],
            "status": demo_status(ex["engine"], len(ex["skills"])),
            "rest": total - len(ex["skills"]),
            "skills": [demo_card(site.by_name[n]) for n in ex["skills"]],
        }
        for ex in site.examples
    ]
    first = data[0]
    tabs = "".join(
        f'<button class="ask-tab" type="button" role="tab" aria-selected="{"true" if i == 0 else "false"}" '
        f'aria-controls="ask-panel" data-i="{i}">{esc(d["label"])}</button>'
        for i, d in enumerate(data)
    )
    cards = "".join(
        f'<a class="ask-card in" href="{c["u"]}" style="--k:var(--k-{c["k"]})"><span class="ask-kind"><i></i>{esc(c["tag"])}</span>'
        f'<span class="ask-title">{esc(c["title"])}</span><span class="ask-desc">{esc(c["desc"])}</span></a>'
        for c in first["skills"]
    )
    routes_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f"""<div class="ask" data-demo>
<div class="ask-tabs" role="tablist" aria-label="Example requests">{tabs}</div>
<div class="ask-panel glass" id="ask-panel" role="tabpanel">
<div class="ask-q"><img class="ask-face" src="assets/art/avatar.png" alt="You" width="40" height="40"><p class="ask-prompt"><span data-demo-prompt>{esc(first["prompt"])}</span><span class="caret" aria-hidden="true"></span></p></div>
<div class="ask-a"><span class="ask-bot" title="Your agent">{drone_icon()}</span><p class="ask-status" data-demo-status aria-live="polite">{first["status"]}</p></div>
<div class="ask-cards" data-demo-cards>{cards}</div>
<p class="ask-foot" data-demo-foot>The other {first["rest"]} skills stay unloaded until a task needs them.</p>
</div>
<script type="application/json" data-demo-data>{routes_json}</script>
</div>"""


def skills_index(site: Site) -> str:
    """Every skill as one line, grouped like the catalog, inside a single glass panel."""
    groups = []
    for slug in CATEGORIES:
        group = site.by_cat.get(slug, [])
        if not group:
            continue
        label, kind, _ = CATEGORY_META[slug]
        single_engine = len([e for e in ENGINES if e[3] == slug]) == 1
        items = "".join(
            f'<li><a href="{s.url_path}" title="{esc(s.blurb)}">'
            f"{esc(s.title_without_engine() if single_engine else s.title)}</a></li>"
            for s in group
        )
        groups.append(
            f'<details class="idx-group" style="--k:var(--k-{kind})" open data-idx>'
            f'<summary><span><i></i>{esc(label)}</span><b>{len(group)}</b>{icon("chev", "ico chev")}</summary>'
            f'<ul>{items}</ul><a class="idx-more" href="{slug}/">See all {icon("arrow")}</a></details>'
        )
    return f'<div class="index glass">{"".join(groups)}</div>'


def build_index(out: Path, skills: list[Skill], base_url: str) -> None:
    site = _site(skills, base_url)
    total = len(skills)
    engines_n = len(ENGINES)

    logos = "".join(
        f'<a class="agent-logo" href="install/{slug}/" aria-label="{esc(label)}" title="{esc(label)}">{logo_svg(file)}</a>'
        for slug, file, label in AGENT_LOGOS
        if logo_svg(file)
    )

    ordered = sorted(
        (e for e in ENGINES if site.engine_count(e[4])),
        key=lambda e: -site.engine_count(e[4]),
    )
    tiles = []
    for name, version, _sig, cat, prefix in ordered:
        count = site.engine_count(prefix)
        mixed = len([e for e in ENGINES if e[3] == cat]) > 1
        href = f"{cat}/#{engine_anchor(name)}" if mixed else f"{cat}/"
        ver = f'<span class="engine-ver">{esc(version)}</span>' if version else ""
        tiles.append(
            f'<a class="card engine" href="{href}" style="--i:{len(tiles)}">'
            f'<span class="engine-name">{esc(name)}</span>{ver}'
            f'<span class="engine-count">{count} skill{"s" if count != 1 else ""}</span></a>'
        )
    groups = []
    for slug in ("disciplines", "genres", "workflows"):
        group = site.by_cat.get(slug, [])
        if not group:
            continue
        label, kind, phrase = CATEGORY_META[slug]
        groups.append(
            f'<a class="card group" href="{slug}/" style="--k:var(--k-{kind})">'
            f'<span class="tag"><i></i>{skill_count(len(group))}</span>'
            f"<h3>{esc(label)}</h3><p>{esc(capfirst(phrase))}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
        )
    loop = site.by_name.get("game-loop")
    new_line = (
        f'<p class="hero-new">New in 3.0: <a href="{loop.url_path}">Game Loop</a> builds a playable '
        "game from a rough idea and playtests it.</p>"
        if loop else ""
    )

    stars_k = f"{SOCIAL_STARS / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    headline = '<span class="h1a">Game dev skills</span> <span class="h1b">for your AI coding agent</span>'
    body = f"""
<section class="hero" data-hero data-drone="1.02,0.08" data-drone-sm="0.86,0,0,-16" data-drone-home>
<div class="hero-in">
<h1>{headline}</h1>
<p class="hero-sub">{total} skills · {engines_n} engines · one install</p>
{new_line}
{install_box()}
<div class="hud">
<a class="hud-chip" href="{REPO_URL}">{icon("star")}<b data-stars>{stars_k}</b><span>stars<span class="hud-long"> on GitHub</span></span></a>
<a class="hud-chip" href="{SKILLS_SH_URL}" title="Installs on skills.sh, counted per skill">{icon("download")}<b data-installs="{SKILLS_SH_BADGE}">{SOCIAL_INSTALLS}</b><span>skill installs</span></a>
</div>
<div class="works"><span>Works with</span><div class="agent-logos">{logos}</div><a class="works-more" href="install/">and more</a></div>
</div>
<a class="scroll-cue" href="#how" aria-label="Scroll to see how it works">{icon("down")}</a>
</section>

<section class="section demo-sec" id="how" aria-labelledby="how-title">
<div class="wrap demo-wrap">
<div class="sec-head" data-drone="1.03,0.15" data-drone-sm="0.03,0,0,-16"><h2 id="how-title">Just ask. It picks the right skills.</h2></div>
<p class="sec-sub">Your agent reads the request, spots your engine and loads only the skills that fit, out of all {total}.</p>
{demo_html(site)}
</div>
</section>

<section class="section" id="engines" aria-labelledby="engines-title" data-night>
<div class="wrap">
<div class="sec-head" data-drone="1.05,0.1" data-drone-sm="0.03,0,0,-16"><h2 id="engines-title">Pick your engine</h2></div>
<div class="engine-grid">{"".join(tiles)}</div>
<div class="group-grid">{"".join(groups)}</div>
</div>
</section>

<section class="section" id="skills" aria-labelledby="skills-title">
<div class="wrap">
<div class="sec-head" data-drone="1.06,0.1" data-drone-sm="0.03,0,0,-16" data-read>
<h2 id="skills-title">All {total} skills</h2>
<button class="hint" type="button" data-search-open>{icon("search")}<span>Search</span><kbd>/</kbd></button>
</div>
{skills_index(site)}
</div>
</section>

<section class="cta" data-camp data-drone="0.5,0.8">
<div class="cta-in">
<h2>Teach your agent game dev.</h2>
{install_box(size="install-lg")}
<a class="btn-ghost" href="{REPO_URL}">{icon("star")}<span>Star on GitHub</span></a>
</div>
</section>

<section class="tip" aria-label="Tip">
<p><b>Tip:</b> hold a key, say what you want, and your words appear in the prompt.</p>
<a href="{SPEAKOFLOW_URL}"><img src="assets/speakoflow.png" width="1280" height="400" loading="lazy" alt="SpeakoFlow. Talk to your agent instead of typing. Free and open source."></a>
<p class="tip-note"><a href="{SPEAKOFLOW_URL}">SpeakoFlow</a> is a free, open-source voice app, made by this library's author.</p>
</section>
"""
    ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "Game Development Agent Skills",
            "url": f"{base_url}/",
            "description": f"{total} game dev agent skills for AI coding agents.",
        },
        {
            "@context": "https://schema.org",
            "@type": "SoftwareSourceCode",
            "name": SITE_NAME,
            "codeRepository": REPO_URL,
            "license": "https://www.apache.org/licenses/LICENSE-2.0",
            "author": {"@type": "Person", "name": "Abhishek Barali", "url": "https://github.com/AbhishekBarali"},
        },
    ]
    write(
        out,
        "index.html",
        site.page(
            title="Game Development Agent Skills for AI Coding Agents",
            description=meta_description(
                f"{total} game dev agent skills for AI coding agents across Godot, "
                "Unity, Unreal, Ebitengine, Phaser, three.js, Bevy, pygame, LÖVE, Defold, PICO-8 and Roblox."
            ),
            canonical=f"{base_url}/",
            body=body,
            depth=0,
            ld=ld,
            body_class="home",
        ),
    )


def build_category(out: Path, slug: str, skills: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site(skills, base_url)
    heading, lead = CATEGORIES[slug]
    label, kind, phrase = CATEGORY_META[slug]
    root = "../"
    engines = [e for e in ENGINES if e[3] == slug]
    n = len(skills)
    plural = "s" if n != 1 else ""

    if len(engines) == 1:
        name, version = engines[0][0], engines[0][1]
        summary = f"{n} skill{plural} for {name} {version}: {phrase}.".replace("  ", " ")
        grid = f'<div class="skill-grid">{"".join(site.skill_card(s, root, show_tag=False, short=True) for s in skills)}</div>'
    elif engines:
        names = [e[0] for e in engines if site.engine_count(e[4])]
        summary = f"{n} skills for {join_names(names)}."
        big = [e for e in engines if site.engine_count(e[4]) >= 4]
        if big:
            blocks = []
            rest_names = []
            rest_cards = []
            for name, _v, _sig, _cat, prefix in engines:
                group = [s for s in skills if s.name.startswith(prefix)]
                if not group:
                    continue
                if len(group) >= 4:
                    cards = "".join(
                        site.skill_card(s, root, show_tag=False, short=True, anchor=engine_anchor(name) if k == 0 else "")
                        for k, s in enumerate(group)
                    )
                    blocks.append(f'<section class="sub"><h2>{esc(name)} <span>{len(group)}</span></h2>'
                                  f'<div class="skill-grid">{cards}</div></section>')
                else:
                    rest_names.append(name)
                    rest_cards += [site.skill_card(s, root, show_tag=False, anchor=engine_anchor(name) if k == 0 else "")
                                   for k, s in enumerate(group)]
            if rest_cards:
                blocks.append(f'<section class="sub"><h2>{esc(join_names(rest_names))} <span>{len(rest_cards)}</span></h2>'
                              f'<div class="skill-grid">{"".join(rest_cards)}</div></section>')
            grid = "".join(blocks)
        else:
            seen: set[str] = set()
            cards = []
            for s in skills:
                info = s.engine_info
                anchor = ""
                if info and info[0] not in seen:
                    seen.add(info[0])
                    anchor = engine_anchor(info[0])
                cards.append(site.skill_card(s, root, anchor=anchor))
            grid = f'<div class="skill-grid">{"".join(cards)}</div>'
    else:
        summary = f"{n} skills that work in any engine: {phrase}."
        grid = f'<div class="skill-grid">{"".join(site.skill_card(s, root, show_tag=False) for s in skills)}</div>'

    bundle = f"{SKILLS_ADD} --skill {' '.join(s.name for s in skills)} -y"
    body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap page-hero-in">
{breadcrumb([("Skills", "../#skills"), (label, "")])}
<h1>{esc(label)}</h1>
<p class="lead">{esc(summary)}</p>
<div class="hero-actions">
{install_box(size="install-plain", label="Copy the command that installs every skill")}
<button class="bundle-btn" type="button" data-copy="{esc(bundle)}" aria-label="Copy the command for just this group">{icon("copy")}<span>Just this group</span></button>
</div>
</div>
</section>
<section class="section cat-body">
<div class="wrap">{grid}</div>
</section>
"""
    ld = [breadcrumb_ld([("Skills", f"{base_url}/"), (label, f"{base_url}/{slug}/")])]
    write(
        out,
        f"{slug}/index.html",
        site.page(
            title=f"{heading} — {skill_count(len(skills))} for Claude Code, Codex and Cursor",
            description=meta_description(lead),
            canonical=f"{base_url}/{slug}/",
            body=body,
            depth=1,
            nav="skills",
            ld=ld,
            body_class="cat",
        ),
    )


def skill_article(site: Site, skill: Skill, root: str) -> tuple[str, list[tuple[int, str, str]]]:
    """Render a skill's playbook body (without its H1) and return (html, toc)."""
    lines = skill.body.splitlines()
    for k, line in enumerate(lines):
        if line.startswith("# "):
            lines = lines[k + 1:]
            break
    renderer = markdown.Renderer(
        resolve_link=site.link_resolver(skill, root),
        code_link=lambda code: site.skill_link(code, root) if code != skill.name else None,
        code_label=site.skill_label,
    )
    rendered = renderer.render("\n".join(lines))
    return tidy_playbook(rendered.html), rendered.toc


def page_nav(skill: Skill, toc: list[tuple[int, str, str]], install_html: str) -> tuple[str, str]:
    """(right column for wide screens, inline panel for narrow screens)."""
    toc_items = "".join(
        f'<li><a href="#{hid}">{esc(text)}</a></li>' for lvl, hid, text in toc if lvl == 2
    )
    files = skill.bundled_files()
    file_items = ""
    for _f, rel in files[:8]:
        folder, _, fname = rel.rpartition("/")
        file_items += (
            f'<li><a href="{GITHUB_BLOB}/{skill.rel_dir}/{esc(rel)}">{icon("file")}'
            f'<span><b>{esc(fname)}</b><i>{esc(folder)}/</i></span></a></li>'
        )
    if len(files) > 8:
        file_items += f'<li><a href="{GITHUB_TREE}/{skill.rel_dir}">+ {len(files) - 8} more files</a></li>'
    files_html = f'<p class="toc-title">Included files</p><ul class="toc-files">{file_items}</ul>' if file_items else ""
    toc_html = f'<p class="toc-title">On this page</p><ul class="toc-list" data-toc>{toc_items}</ul>' if toc_items else ""
    src = f'<a class="toc-src" href="{GITHUB_BLOB}/{skill.rel_source}">{icon("github")}<span>View source on GitHub</span></a>'
    right = f'<aside class="toc" aria-label="On this page"><div class="toc-in">{install_html}{toc_html}{files_html}{src}</div></aside>'
    count = len([1 for lvl, _h, _t in toc if lvl == 2])
    inline = (
        f'<details class="toc-inline"><summary>On this page <span>{count} sections</span>{icon("chev", "ico chev")}</summary>'
        f'<div class="toc-inline-in">{toc_html.replace(" data-toc", "")}{files_html}{src}</div></details>'
        if (toc_items or files_html) else ""
    )
    return right, inline


def doc_page(site: Site, skill: Skill, root: str, *, crumbs: list[tuple[str, str]], kind: str,
             pill: str, install_cmd: str, install_note: str, current_cat: str, pager: str = "") -> str:
    article, toc = skill_article(site, skill, root)

    facts = ""
    if skill.use_when or skill.not_for:
        rows = ""
        if skill.use_when:
            use_label, use_text = trigger_parts(skill.use_when)
            rows += f"<div><dt>{use_label}</dt><dd>{site.inline(use_text, root, skill.name)}</dd></div>"
        if skill.not_for:
            rows += f"<div><dt>Not for</dt><dd>{site.inline(not_for_text(skill.not_for), root, skill.name)}</dd></div>"
        facts = f'<dl class="facts">{rows}</dl>'

    install_html = (
        f'<div class="side-install"><p class="toc-title">Install</p>'
        f'{install_box(install_cmd, size="install-plain install-stack", label="Copy the install command for this skill")}'
        f"<p>{install_note}</p></div>"
    )
    right, inline = page_nav(skill, toc, install_html)
    return f"""
<div class="doc" style="--k:var(--k-{kind})">
{aurora("aurora-doc")}
{site.side_nav(root, current_cat, skill.name)}
<article class="doc-main">
{breadcrumb(crumbs)}
<header class="doc-head">
<h1>{esc(skill.title)}</h1>
<p class="lead">{site.inline(skill.summary, root, skill.name)}</p>
<p class="meta"><span class="pill pill-k"><i></i>{esc(pill)}</span></p>
</header>
{facts}
<div class="doc-install-inline">{install_html}</div>
{inline}
<div class="playbook">
{article}
</div>
{pager}
</article>
{right}
</div>
"""


def build_skill(out: Path, skill: Skill, siblings: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site([*siblings], base_url)
    root = "../../"
    label, kind, _ = CATEGORY_META.get(skill.category, ("", "engine", ""))

    idx = next((k for k, s in enumerate(siblings) if s.name == skill.name), 0)
    prev_s = siblings[idx - 1] if idx > 0 else None
    next_s = siblings[idx + 1] if idx + 1 < len(siblings) else None
    pager = '<nav class="pager" aria-label="More skills">'
    if prev_s:
        pager += f'<a class="card pg-prev" href="../{esc(prev_s.name)}/"><span>Previous</span><b>{esc(prev_s.title)}</b></a>'
    if next_s:
        pager += f'<a class="card pg-next" href="../{esc(next_s.name)}/"><span>Next</span><b>{esc(next_s.title)}</b></a>'
    pager += "</nav>"

    body = doc_page(
        site, skill, root,
        crumbs=[("Skills", "../../#skills"), (label, "../"), (skill.title, "")],
        kind=kind,
        pill=skill.pin or label,
        install_cmd=f"{SKILLS_ADD} --skill {skill.name}",
        install_note=f'Just this skill. <a href="../../install/">Install the library and router</a>.',
        current_cat=skill.category,
        pager=pager,
    )
    title = f"{skill.heading} — Agent Skill"
    description = meta_description(strip_md(skill.description))
    if skill.name == "game-loop":
        # Distinguish this workflow from the update/render loop in game code.
        title = "Game Loop — Make a game with AI from a single prompt"
        description = (
            "Describe your game in plain language. Game Loop helps your coding agent choose "
            "an engine, build, playtest and improve a new or existing game."
        )
    ld = [
        breadcrumb_ld([
            ("Skills", f"{base_url}/"), (label, f"{base_url}/{skill.category}/"),
            (skill.heading, f"{base_url}/{skill.url_path}"),
        ]),
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": skill.heading,
            "description": description,
            "url": f"{base_url}/{skill.url_path}",
            "isPartOf": {"@type": "WebSite", "name": "Game Development Agent Skills", "url": f"{base_url}/"},
            "author": {"@type": "Person", "name": "Abhishek Barali"},
            "license": "https://www.apache.org/licenses/LICENSE-2.0",
        },
    ]
    write(
        out,
        f"{skill.url_path}index.html",
        site.page(
            title=title,
            description=description,
            canonical=f"{base_url}/{skill.url_path}",
            body=body,
            depth=2,
            nav="skills",
            ld=ld,
            body_class="doc-page",
        ),
    )


def build_router(out: Path, site: Site) -> bool:
    router = site.router
    if router is None:
        return False
    root = "../"
    router.heading = "How skills get picked"
    body = doc_page(
        site, router, root,
        crumbs=[("Skills", "../#skills"), ("How it picks skills", "")],
        kind="discipline",
        pill="Every engine",
        install_cmd=f"{SKILLS_ADD} --skill router",
        install_note='Included in the <a href="../install/">full library</a>.',
        current_cat="router",
    )
    write(
        out,
        "router/index.html",
        site.page(
            title="How the game dev skills router picks skills — Agent Skill",
            description=meta_description(
                "The router detects your engine from project files or starts with Game Loop "
                "for a new game. See how it picks skills for the task at hand."
            ),
            canonical=f"{site.base_url}/router/",
            body=body,
            depth=1,
            body_class="doc-page",
        ),
    )
    return True


def load_plugins() -> list[tuple[str, str]]:
    path = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [(p["name"], p.get("description", "")) for p in data.get("plugins", [])]
    except (ValueError, KeyError, TypeError):
        return []


def bundle_chips(site: Site) -> str:
    chips = []
    for name, _desc in load_plugins():
        if name == "gamedev":
            what = f"Everything · {len(site.skills)} skills"
        elif name == "game-starter":
            what = "Small project bundle · 3 skills"
        elif name == "router":
            what = "Picks the right skills"
        elif name in CATEGORY_META:
            count = len(site.by_cat.get(name, []))
            what = f"{CATEGORY_META[name][0]} · {count} skill{'s' if count != 1 else ''}"
        else:
            what = ""
        cmd = f"claude plugin install {name}@{PLUGIN_MARKETPLACE}"
        chips.append(
            f'<button class="bundle" type="button" data-copy="{esc(cmd)}" aria-label="Copy: {esc(cmd)}">'
            f"<code>{esc(name)}</code><span>{esc(what)}</span>{icon('copy')}</button>"
        )
    return "".join(chips)


def build_install_pages(out: Path, skills: list[Skill], base_url: str, site: Site | None = None) -> None:
    site = site or _site(skills, base_url)
    total = len(skills)
    agent_tiles = "".join(
        f'<a class="card agent" href="{slug}/"><b>{esc(info[0])}</b><span class="card-go">{icon("arrow")}</span></a>'
        for slug, info in AGENTS.items()
    )
    chips = bundle_chips(site)
    plugin_html = ""
    if chips:
        plugin_html = f"""<details id="plugin" class="options"><summary>Claude Code plugin bundles {icon("chev", "ico chev")}</summary>
<p>The <code>gamedev</code> plugin includes everything. For a smaller install, add the marketplace, then the <code>router</code> and your engine.</p>
{cmd_block([f"claude plugin marketplace add {REPO_SLUG}"], "Claude Code")}
<p class="bundles-hint">Click a bundle to copy its install command.</p>
<div class="bundles">{chips}</div></details>"""

    body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap narrow page-hero-in">
{breadcrumb([("Skills", "../#skills"), ("Install", "")])}
<h1>Install</h1>
<p class="lead">Install {total} game development skills and the router in your project.</p>
{install_box()}
{router_step()}
{plugin_step("Using Claude Code? You can install the plugin instead. It adds that line for you at the start of each session")}
<p class="next">Requires Node.js 22.20+. <a href="{base_url}/downloads/gamedev-skills.zip" download>Download the project ZIP</a> to start without a terminal. Unzip it and open <b>My Game</b> in your coding agent.</p>
<details class="options"><summary>Options {icon("chev", "ico chev")}</summary>
<dl>
<div><dt><code>-y</code></dt><dd>Accept the defaults. Omit it to choose skills and agents.</dd></div>
<div><dt><code>--list</code></dt><dd>See what will be installed first</dd></div>
<div><dt><code>-g</code></dt><dd>Install once for all your projects</dd></div>
<div><dt><code>-a cursor</code></dt><dd>Install for one specific agent</dd></div>
<div><dt><code>--skill name</code></dt><dd>Install just one skill</dd></div>
</dl></details>
</div>
</section>
<section class="section install-body">
<div class="wrap narrow prose">
<h2 id="agents">Setting up a specific agent?</h2>
<p>Step-by-step guides, including how to copy the files by hand.</p>
<div class="agent-grid">{agent_tiles}</div>
{plugin_html}
</div>
</section>
"""
    write(
        out,
        "install/index.html",
        site.page(
            title="Install game dev agent skills in any AI coding agent",
            description=meta_description(
                "Install game development agent skills into Claude Code, Cursor, Kiro, "
                "Codex, Gemini CLI, Copilot, Windsurf or Cline with one command."
            ),
            canonical=f"{base_url}/install/",
            body=body,
            depth=1,
            nav="install",
        ),
    )

    for slug, (display, directory, note) in AGENTS.items():
        note_html = f"<p>{esc(note)}</p>\n" if note else ""
        plugin_html = ""
        if slug == "claude-code":
            plugin_html = (
                plugin_step("Install the plugin. It also adds one line to the start of each session so Claude picks the right skill without being told")
                + '\n<p class="next">Or copy the skills into one project instead.</p>\n'
            )
            note_html += (
                "<p>Already have lots of skills? Claude Code only lists skill descriptions up to a budget. "
                "Raise it with the <code>skillListingBudgetFraction</code> setting (for example "
                "<code>0.02</code>), or install the router plus your engine's bundle instead of everything.</p>\n"
            )
        if slug == "cursor":
            note_html += (
                "<p>Grok Build's terminal app reads <code>.grok/skills/</code> or <code>.claude/skills/</code> "
                "but not the project's <code>.agents/skills/</code>, so terminal users install with "
                "<code>-a grok</code>:</p>\n"
                f"{cmd_block([f'{SKILLS_ADD} -a grok -y'], 'Grok Build terminal')}\n"
            )
        groups = "".join(
            f'<a class="card group" href="../../{slug2}/" style="--k:var(--k-{CATEGORY_META[slug2][1]})">'
            f'<span class="tag"><i></i>{skill_count(len(site.by_cat.get(slug2, [])))}</span>'
            f"<h3>{esc(CATEGORY_META[slug2][0])}</h3><p>{esc(capfirst(CATEGORY_META[slug2][2]))}</p>"
            f'<span class="card-go">{icon("arrow")}</span></a>'
            for slug2 in CATEGORIES if site.by_cat.get(slug2)
        )
        body = f"""
<section class="page-hero">
{aurora("aurora-side")}
<div class="wrap narrow page-hero-in">
{breadcrumb([("Skills", "../../#skills"), ("Install", "../"), (display, "")])}
<h1>Game dev skills for {esc(display)}</h1>
<p class="lead">Add {total} game dev skills and the router to your project. {esc(display)} can then pick the ones each request needs.</p>
{plugin_html}{install_box()}
{router_step(slug, display)}
</div>
</section>
<section class="section install-body">
<div class="wrap narrow prose">
<p class="agent-dir">Skills directory: <code>{esc(directory)}</code>. To install by hand, copy a skill's folder into that directory.</p>
{note_html}<h2 id="browse">Browse the skills</h2>
<div class="group-grid group-grid-all">{groups}</div>
</div>
</section>
"""
        write(
            out,
            f"install/{slug}/index.html",
            site.page(
                title=f"Game dev agent skills for {display} — install guide",
                description=meta_description(
                    f"Install {total} game development agent skills in {display}. "
                    f"Skills live in {directory} and cover Godot, Unity, Unreal and web engines."
                ),
                canonical=f"{base_url}/install/{slug}/",
                body=body,
                depth=2,
                nav="install",
            ),
        )


def build_404(out: Path, site: Site) -> None:
    # Served from any depth, so links are absolute to the site root.
    root = site.base_url + "/"
    body = f"""
<section class="page-hero notfound">
{aurora()}
<div class="wrap narrow page-hero-in">
<p class="nf-num" aria-hidden="true">404</p>
<h1>This page doesn't exist.</h1>
<p class="lead">It may have moved. Search for a skill or head back home.</p>
<p class="nf-actions"><a class="btn" href="{root}">Back to home</a><a class="btn-ghost" href="{root}#skills">Browse skills</a></p>
</div>
</section>
"""
    write(
        out,
        "404.html",
        site.page(
            title="Page not found — Game Development Agent Skills",
            description="This page does not exist. Browse the game development agent skills catalog.",
            canonical=f"{site.base_url}/404.html",
            body=body,
            depth=0,
            root=root,
        ),
    )


def build_text_index(out: Path, site: Site) -> None:
    """A short Markdown directory with absolute links, usable outside a browser."""
    base = site.base_url
    lines = [
        "# Game development agent skills", "",
        f"> {len(site.skills)} open-source skills for making, testing and improving games with AI.", "",
        f"In Claude Code, run `{PLUGIN_CMD}`. In any other agent, run `{INSTALL_CMD}` in your project "
        f"folder. {ROUTER_STEP}", "",
        "```text", ROUTER_LINE, "```", "",
        "## Getting started", "",
    ]
    for name in ("game-loop", "game-visuals", "web-game-playtest"):
        if skill := site.by_name.get(name):
            lines.append(f"- [{skill.title}]({base}/{skill.url_path}) — {skill.blurb}")
    lines.append(f"- [Installation]({base}/install/) — Choose a skill or install a bundle for your agent.")
    if site.router:
        lines.append(f"- [Router]({base}/router/) — Detect an existing project and pick relevant skills.")
    lines += ["", "## Guides", ""]
    for slug, (label, _, phrase) in CATEGORY_META.items():
        if site.by_cat.get(slug):
            lines.append(f"- [{label}]({base}/{slug}/) — {capfirst(phrase)}")
    lines += [
        "", "## Optional", "",
        f"- [Engine versions and test coverage]({GITHUB_BLOB}/docs/VERSION-SUPPORT.md)",
        f"- [Source code and license]({REPO_URL})",
    ]
    write(out, "llms.txt", "\n".join(lines) + "\n")


def build_search_index(out: Path, site: Site) -> None:
    # Extra vocabulary stays in the website, outside every agent's context.
    requests = {
        "game-visuals": ("Sparkling effects on lake water, glowing lanterns, fireflies, rain at night, wet streets "
                         "that reflect lights. Light bounces around a room. Sparkles floating in the air. "
                         "Global illumination (GI), ray tracing, raytracing, ultra HD realistic graphics."),
        "game-loop": ("Make my first game with AI from a prompt. I don't code, I've never coded. "
                      "I'm a beginner, where should I start? I have never coded. Choose a game engine. "
                      "Build a whole game, refine, resume, checkpoints, Ultra effort"),
        "web-game-playtest": "Browser testing, play test a web game, touch swipe, screen recording",
        "platformer": "My jump feels floaty. Make it less heavy. Jump across a gap and land safely.",
        "game-feel": "My hits feel weak. Make movement feel punchy. The player moves too fast.",
        "game-ui-ux": "Unity UI Toolkit and uGUI menu focus, HUD and safe area.",
        "performance-optimization": "My game feels slow, lags, freezes or hitches. Frame drops and stuttering.",
    }
    for example in site.examples:
        for name in example["skills"]:
            requests[name] = (requests.get(name, "") + " " + example["prompt"]).strip()
    items = []
    for s in site.skills:
        examples = requests.get(s.name, "")
        if s.name == "game-visuals":
            # The quoted art requests include the player's own vocabulary and slips.
            examples += " " + " ".join(re.findall(r"“([^”\n]+)”", s.body))
        items.append({
            "n": s.name, "h": s.title, "s": s.blurb, "d": strip_md(f"{s.summary} {s.use_when}".strip()),
            "examples": examples,
            "c": s.tag, "k": s.kind, "u": s.url_path,
        })
    pages = []
    for slug in CATEGORIES:
        if site.by_cat.get(slug):
            label, kind, phrase = CATEGORY_META[slug]
            pages.append({"n": label, "h": label, "s": capfirst(phrase), "c": "Group", "k": kind, "u": f"{slug}/"})
    if site.router:
        pages.append({"n": "router", "h": "How it picks skills", "s": "How your agent chooses which skills to load.", "c": "Guide", "k": "discipline", "u": "router/"})
    pages.append({"n": "install", "h": "Install", "s": "Install the library and router in your project.", "c": "Guide", "k": "engine", "u": "install/"})
    for slug, (display, directory, _note) in AGENTS.items():
        pages.append({"n": display, "h": f"Install in {display}", "s": f"Skills folder: {directory}", "c": "Install", "k": "engine", "u": f"install/{slug}/"})
    write(out, "search.json", json.dumps({"skills": items, "pages": pages}, ensure_ascii=False, separators=(",", ":")))


def copy_assets(out: Path) -> None:
    shutil.copyfile(SITE_SRC / "styles.css", out / "styles.css")
    shutil.copyfile(SITE_SRC / "site.js", out / "site.js")
    shutil.copyfile(SITE_SRC / "world.js", out / "world.js")
    assets = out / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    (assets / "art").mkdir(parents=True, exist_ok=True)
    for f in sorted((SITE_SRC / "art").iterdir()):
        if f.is_file():
            shutil.copyfile(f, assets / "art" / f.name)
    for f in sorted((SITE_SRC / "fonts").iterdir()):
        if f.is_file():
            shutil.copyfile(f, assets / "fonts" / f.name)
    og = SITE_SRC / "og.jpg"  # docs/assets/awesome-gamedev.jpg, fitted to 1200x630 on the cover's background for link previews
    if og.is_file():
        shutil.copyfile(og, assets / "og.jpg")
    shutil.copyfile(SPEAKOFLOW_BANNER, assets / "speakoflow.png")


def build_sitemap(out: Path, urls: list[str], base_url: str) -> None:
    # No <lastmod>: the build date would mark every page as changed on every deploy,
    # and search engines only use the date when it is accurate.
    entries = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in urls)
    write(
        out,
        "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n",
    )
    write(
        out,
        "robots.txt",
        f"User-agent: *\nAllow: /\n\nSitemap: {base_url}/sitemap.xml\n",
    )


# --------------------------------------------------------------------------- #

def prepare_output(out: Path, *, clean: bool) -> Path:
    """Create output, clearing only explicitly selected, generator-owned directories."""
    out = out.expanduser().absolute()
    if out.is_symlink():
        raise ValueError("output must not be a symlink")
    out = out.resolve()
    repo = REPO_ROOT.resolve()
    if out == Path(out.anchor) or out == repo or out in repo.parents:
        raise ValueError("output must not be a filesystem root, the repository, or its ancestor")
    if out.exists():
        if not out.is_dir():
            raise ValueError("output exists and is not a directory")
        if any(out.iterdir()):
            if not clean:
                raise ValueError("output is not empty; use --clean only for this generator's output")
            marker = out / OUTPUT_MARKER
            if (marker.is_symlink() or not marker.is_file()
                    or marker.read_text(encoding="utf-8") != OUTPUT_MARKER_CONTENT):
                raise ValueError("refusing to clean output without the correct generator marker")
            shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    # Mark before rendering so an interrupted generation can be retried with --clean.
    (out / OUTPUT_MARKER).write_text(OUTPUT_MARKER_CONTENT, encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output directory")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="canonical base URL")
    ap.add_argument("--clean", action="store_true",
                    help="replace non-empty output only when it has this generator's marker")
    args = ap.parse_args()

    base_url = args.base_url.rstrip("/")
    skills = collect_skills()
    if not skills:
        print("No SKILL.md files found under skills/.")
        return 1

    by_cat: dict[str, list[Skill]] = {}
    for s in skills:
        by_cat.setdefault(s.category, []).append(s)

    unknown = sorted(set(by_cat) - set(CATEGORIES))
    if unknown:
        print(f"FAILED — skills use unknown category values: {', '.join(unknown)}")
        return 1

    # Invalid source input must leave even previously generated output untouched.
    try:
        out = prepare_output(Path(args.out), clean=args.clean)
    except (OSError, ValueError) as exc:
        print(f"FAILED — {exc}", file=sys.stderr)
        return 1

    site = _site(skills, base_url)
    urls = [f"{base_url}/", f"{base_url}/install/"]

    build_index(out, skills, base_url)
    build_install_pages(out, skills, base_url, site)
    urls += [f"{base_url}/install/{slug}/" for slug in AGENTS]
    if build_router(out, site):
        urls.append(f"{base_url}/router/")

    for slug in CATEGORIES:
        group = by_cat.get(slug)
        if not group:
            continue
        build_category(out, slug, group, base_url, site)
        urls.append(f"{base_url}/{slug}/")
        for skill in group:
            build_skill(out, skill, group, base_url, site)
            urls.append(f"{base_url}/{skill.url_path}")

    build_404(out, site)
    build_text_index(out, site)
    build_search_index(out, site)
    copy_assets(out)
    build_sitemap(out, urls, base_url)

    print(f"Generated {len(urls)} pages for {len(skills)} skills into {out}/")
    print(f"Categories: {', '.join(f'{k}={len(v)}' for k, v in sorted(by_cat.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
