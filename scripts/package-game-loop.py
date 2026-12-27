#!/usr/bin/env python3
"""Build the cross-agent project download from the checked-out commit."""

import argparse
import hashlib
import io
import json
import stat
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIRS = (".agents", ".claude")
START_HERE = """Awesome GameDev Agent Skills

Open this folder in your AI coding agent and describe the game you want to make.
You can start with a rough idea or talk through a design first.

Keep the hidden folders with your project. They contain the library and its router.
https://github.com/gamedev-skills/awesome-gamedev-agent-skills
"""

# Agents read AGENTS.md at the start of a chat, so the router opens without being named.
AGENTS_MD = """For any game-development task, load the `router` skill first and follow the skill it points to.
"""


def _write(archive: zipfile.ZipFile, name: str, data: bytes) -> None:
    entry = zipfile.ZipInfo(name)
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)


def _snapshot() -> bytes:
    # Only distribute committed files. A local build, editor or credential file
    # in a working skill directory must never slip into a release.
    return subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=zip",
         "HEAD", "--", ".claude-plugin/marketplace.json",
         "skills", "router", "LICENSE", "NOTICE", "scripts/game-starter/plugin.json",
         "scripts/site/art/apple-touch-icon.png"],
        cwd=REPO_ROOT,
    )


def _files(source: zipfile.ZipFile, bundle: str) -> dict[str, bytes]:
    """Use the same bundle membership as the installer, including the router."""
    manifest = json.loads(source.read(".claude-plugin/marketplace.json"))
    plugin, = (item for item in manifest["plugins"] if item["name"] == bundle)
    roots = {root.removeprefix("./") for root in plugin["skills"]}
    files = {name: source.read(name) for name in ("LICENSE", "NOTICE")}
    seen = set()
    for entry in source.infolist():
        if entry.is_dir():
            continue
        path = PurePosixPath(entry.filename)
        if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename:
            raise ValueError(f"Invalid archive path: {entry.filename}")
        root = path.parts[:1] if path.parts[0] == "router" else path.parts[:3]
        if "/".join(root) not in roots:
            continue
        rel = path.parts[len(root):]
        if not rel or rel[0] not in {"SKILL.md", "agents", "scripts", "assets", "references"}:
            continue
        if stat.S_ISLNK(entry.external_attr >> 16):
            raise ValueError(f"Refusing to package a link: {path}")
        target = "/".join(("skills", root[-1], *rel))
        if target in files:
            raise ValueError(f"Duplicate skill file: {target}")
        files[target] = source.read(entry)
        if rel == ("SKILL.md",):
            seen.add("/".join(root))
    if seen != roots or not seen:
        raise ValueError(f"Missing skill directories: {sorted(roots - seen)}")
    return files


def starter_downloads(dest: Path, *, plugin: bool = False) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError("Choose a new or empty output directory.")
    with zipfile.ZipFile(io.BytesIO(_snapshot())) as source:
        files = _files(source, "game-starter" if plugin else "gamedev")
        if plugin:
            files["plugin.json"] = source.read("scripts/game-starter/plugin.json")
            files["assets/icon.png"] = source.read("scripts/site/art/apple-touch-icon.png")

    if plugin:
        filename = "game-starter-plugin.zip"
    else:
        filename = "gamedev-skills.zip"
        # No symlinks: common ZIP extractors on Windows cannot preserve them.
        files = {f"My Game/{directory}/{rel}": data
                 for directory in PROJECT_DIRS for rel, data in files.items()}
        files["My Game/Start here.txt"] = START_HERE.encode()
        files["My Game/AGENTS.md"] = AGENTS_MD.encode()

    path = dest / filename
    with zipfile.ZipFile(path, "x") as archive:
        for name, data in sorted(files.items()):
            _write(archive, name, data)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (dest / "SHA256SUMS.txt").write_text(f"{digest}  {filename}\n", encoding="ascii", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New or empty output directory")
    parser.add_argument("--plugin", action="store_true", help="Build only the portable plugin for development")
    args = parser.parse_args()
    try:
        starter_downloads(args.out, plugin=args.plugin)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f"Archive and checksum written to {args.out}")


if __name__ == "__main__":
    main()
