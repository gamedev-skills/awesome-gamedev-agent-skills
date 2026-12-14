#!/usr/bin/env python3
"""Build the six Game Loop starter archives and their checksums for a GitHub release."""

import argparse
import hashlib
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# Only public distribution files go into the starter downloads. An explicit
# manifest prevents editor state, credentials, local tests or build output sneaking in.
STARTER_FILES = {
    "game-loop": ("references/checkpoints.md", "references/direction.md", "references/playtesting.md",
                  "references/ultra.md", "scripts/game_loop.py"),
    "game-visuals": ("references/looks.md", "references/renderers.md"),
    "web-game-playtest": ("references/browser-plans.md", "scripts/playtest.mjs"),
}
STARTER_PROJECTS = {
    "codex": ("Codex", ".agents", "$game-loop"),
    "claude-code": ("Claude Code", ".claude", "/game-loop"),
}

SKILL_DIRS = {
    "game-loop": "workflows",
    "game-visuals": "disciplines",
    "web-game-playtest": "web-engines",
}


def _archive_data(archive: zipfile.ZipFile, name: str, data: str | bytes) -> None:
    entry = zipfile.ZipInfo(name)
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)


def _archive_file(archive: zipfile.ZipFile, name: str, base: Path, rel: str) -> None:
    path = base / rel
    if path.resolve() != base.resolve() / rel or not path.resolve().is_relative_to(REPO_ROOT.resolve()):
        raise ValueError(f"Refusing to package a link or external path: {path}")
    data = path.read_bytes() if rel.endswith(".png") else path.read_text(encoding="utf-8")
    _archive_data(archive, name, data)


def starter_downloads(dest: Path) -> None:
    """Build the standalone skills, plugin and project folders from one allowlist."""
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError("Choose a new or empty output directory.")
    with zipfile.ZipFile(dest / "game-starter-plugin.zip", "x") as plugin:
        _archive_file(plugin, "plugin.json", REPO_ROOT / "scripts/game-starter", "plugin.json")
        _archive_file(plugin, "assets/icon.png", REPO_ROOT / "scripts/site/art", "apple-touch-icon.png")
        for rel in ("LICENSE", "NOTICE"):
            _archive_file(plugin, rel, REPO_ROOT, rel)
        for name, files in STARTER_FILES.items():
            root = REPO_ROOT / "skills" / SKILL_DIRS[name] / name
            with zipfile.ZipFile(dest / f"{name}.zip", "x") as archive:
                for rel in ("SKILL.md", "agents/openai.yaml", *files):
                    _archive_file(archive, f"{name}/{rel}", root, rel)
                    _archive_file(plugin, f"skills/{name}/{rel}", root, rel)
                for rel in ("LICENSE", "NOTICE"):
                    _archive_file(archive, f"{name}/{rel}", REPO_ROOT, rel)

    # Copy the same skill bytes to the host's project path. No global configuration.
    with zipfile.ZipFile(dest / "game-starter-plugin.zip") as plugin:
        for slug, (app, folder, command) in STARTER_PROJECTS.items():
            with zipfile.ZipFile(dest / f"my-game-{slug}.zip", "x") as project:
                _archive_data(project, "My Game/Start here.txt", f"""Make your first game with {app}

1. Open the My Game folder containing this note in {app}.
2. Say "Make me a game." Or tell the agent what you want to play.

Try "Make me a downhill racer in a seaside town. I want to race my
best time and restart instantly. You choose the engine, art and music.
Play it, tune the steering and give me a build I can open."

Arcade is the default, with up to eight improvement passes. To start small,
say "Use Quick Play. Stop after two improvements." You can set a time limit too.

To pick Game Loop directly, start your prompt with {command}.
If it is missing, unzip the whole folder and reopen it in {app}.
Game Loop, Game Visuals and Web Game Playtest live in {folder}/skills here.
That folder may be hidden. You can rename My Game or move it as a whole.

You need {app} to use these skills. Your usual account limits apply.
Automatic browser tests need a browser, Node.js and Playwright.
""")
                for rel in plugin.namelist():
                    if rel.startswith("skills/") or rel in ("LICENSE", "NOTICE"):
                        _archive_data(project, f"My Game/{folder}/{rel}", plugin.read(rel))

    checksums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in sorted(dest.glob("*.zip"))
    )
    (dest / "SHA256SUMS.txt").write_text(checksums, encoding="ascii", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New or empty output directory")
    args = parser.parse_args()
    try:
        starter_downloads(args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Game Loop starter archives written to {args.out}")


if __name__ == "__main__":
    main()
