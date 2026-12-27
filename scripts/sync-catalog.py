#!/usr/bin/env python3
"""Update the skill lists and counts after adding, renaming or removing a skill.

Reads the folders in skills/ and rewrites the bundles in .claude-plugin/marketplace.json, the
"All skills" names in router/SKILL.md, and the counts in README.md and docs/INSTALLATION.md.
The rest of those files is left alone. If a merge leaves conflicts in the lists or counts,
run it again and it clears them.
"""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
# Each folder in skills/ and its line in the router's "All skills" list.
LABELS = {
    "godot": "Godot",
    "unity": "Unity",
    "unreal": "Unreal",
    "ebitengine": "Other engines",
    "web-engines": "Web",
    "other-engines": "Other engines",  # except roblox-*, which has its own line
    "disciplines": "Disciplines",
    "genres": "Genres",
    "workflows": "Workflows",
}
LABEL_ORDER = ("Godot", "Unity", "Unreal", "Web", "Roblox", "Other engines", "Disciplines", "Genres", "Workflows")
# The number on the README cover image, and its alt text, change by hand at a release.
TOTAL = r"\b\d+(?= skills across | skills and the router| specialized skills|%20%2B%20router)"
CONFLICT_RE = re.compile(
    r"^<{7} [^\n]*\n(.*?)(?:^\|{7}[^\n]*\n.*?)?^={7}\n(.*?)^>{7} [^\n]*\n", re.DOTALL | re.MULTILINE
)


def in_order(current: list[str], wanted: list[str]) -> list[str]:
    """Keep the order people chose, drop what is gone and put new names last."""
    kept = [item for item in dict.fromkeys(current) if item in wanted]
    return kept + [item for item in wanted if item not in kept]


def replace(pattern: str, new, text: str, what: str) -> str:
    text, found = re.subn(pattern, new, text, flags=re.DOTALL | re.MULTILINE)
    if not found:
        raise ValueError(f"cannot find {what}")
    return text


def sync_marketplace(text: str, skills: dict[str, list[str]]) -> str:
    folders = [".", *skills]  # "./router" first, then the categories in order
    bundles = {category: [f"./skills/{category}/{name}" for name in names] for category, names in skills.items()}
    bundles["gamedev"] = ["./router"] + [path for paths in bundles.values() for path in paths]
    for bundle, wanted in bundles.items():
        def rewrite(match: re.Match, wanted: list[str] = wanted) -> str:
            paths = in_order(re.findall(r'"([^"]+)"', match[2]), wanted)
            paths.sort(key=lambda path: folders.index(path.split("/")[-2]))
            return match[1] + ",\n".join(f'        "{path}"' for path in paths) + match[3]

        # Stop at the next "name", so a bundle can never take over its neighbour's list.
        pattern = rf'("name": "{bundle}",(?:(?!"name":).)*?"skills": \[\n)(.*?)(\n *\])'
        text = replace(pattern, rewrite, text, f"the {bundle!r} bundle")
    return text


def sync_router(text: str, skills: dict[str, list[str]]) -> str:
    groups: dict[str, list[str]] = {label: [] for label in LABEL_ORDER}
    for category, names in skills.items():
        for name in names:
            groups["Roblox" if name.startswith("roblox-") else LABELS[category]].append(name)
    wrap = textwrap.TextWrapper(95, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)

    def rewrite(match: re.Match) -> str:
        current = re.findall(r"`([^`]+)`", match[2])
        lines = (
            f"- **{label}:** " + ", ".join(f"`{name}`" for name in in_order(current, names))
            for label, names in groups.items()
        )
        return match[1] + "\n".join(map(wrap.fill, lines))

    return replace(r"(^## All skills\n\n.*?\n\n)(.*?)(?=\n\n)", rewrite, text, "the 'All skills' list")


def sync_counts(text: str, skills: dict[str, list[str]]) -> str:
    return replace(TOTAL, str(sum(map(len, skills.values()))), text, "the skill count")


def sync_readme(text: str, skills: dict[str, list[str]]) -> str:
    for category, names in skills.items():
        heading = rf"^(#+ [^\n]+ — )\d+(?= \(\[`skills/{category}/`\])"
        text = replace(heading, rf"\g<1>{len(names)}", text, f"the heading for skills/{category}/")
    return sync_counts(text, skills)


FILES = {
    ".claude-plugin/marketplace.json": sync_marketplace,
    "router/SKILL.md": sync_router,
    "README.md": sync_readme,
    "docs/INSTALLATION.md": sync_counts,
}


def sync(root: Path, write: bool) -> tuple[list[str], list[str]]:
    """Return the files that were out of date and the problems only a person can fix."""
    skills: dict[str, list[str]] = {category: [] for category in LABELS}
    stale: list[str] = []
    problems: list[str] = []
    for path in sorted((root / "skills").glob("*/*/SKILL.md")):
        category = path.parent.parent.name
        if category in skills:
            skills[category].append(path.parent.name)
        else:
            problems.append(f"skills/{category} is a new category, add it to LABELS in scripts/sync-catalog.py")
    for name, update in FILES.items():
        path = root / name
        try:
            old = path.read_text(encoding="utf-8")
            new = update(old, skills)
        except (OSError, ValueError) as exc:
            problems.append(f"{name}: {exc}")
            continue
        # Branches that add a different number of skills conflict on the counts. Both sides are equal now.
        new = CONFLICT_RE.sub(lambda match: match[1] if match[1] == match[2] else match[0], new)
        if CONFLICT_RE.search(new):
            problems.append(f"{name} has a merge conflict outside the lists, usually two new rows: keep both and run this again")
        if new != old:
            stale.append(name)
            if write:
                path.write_text(new, encoding="utf-8", newline="\n")
    return stale, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="change nothing and exit 1 when a file is out of date")
    args = parser.parse_args(argv)
    stale, problems = sync(REPO_ROOT, write=not args.check)
    if stale:
        print(("Out of date: " if args.check else "Updated: ") + ", ".join(stale))
        if args.check:
            print("Run: python scripts/sync-catalog.py")
    elif not problems:
        print("Skill lists and counts are up to date.")
    for problem in problems:
        print(f"Fix by hand: {problem}")
    return 1 if problems or (args.check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
