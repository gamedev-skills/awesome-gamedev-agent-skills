#!/usr/bin/env python3
"""Keep a Game Loop journal and optional single-file snapshots. Never overwrite game files."""
from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timedelta, timezone
import json
import math
import re
import sys
from pathlib import Path

PRESETS = {"quick": 3, "arcade": 8, "overdrive": 16, "insane": 32, "ultra": None}
CHECKS = ("play", "replay", "presentation", "challenge", "health")
POINTER = Path(".game-loop") / "journal"
DETAILS = """\
passes:
  start sets the cap with --effort or --passes. Each keep or discard uses one pass.
  status, export and finish do not. After the cap or deadline the phase is review.

resume:
  start writes the journal's absolute path to .game-loop/journal in the current folder,
  so run it from the game's folder. The .game-loop folder ignores itself in Git. Leave it
  out of shipped builds. In a new chat, status without a directory reads that file.

--artifact:
  Saves the file's SHA-256 and path. Once a run tracks a file, every later keep, discard
  and finish needs --artifact or an offline --web-report. discard, finish and
  status --artifact stop on a file that differs from the best build without editing
  either file. Inspect what changed, especially new user work, before replaying. The
  hash confirms file identity only. It cannot prove a win.

--web-report:
  Use a new passing web-game-playtest run of the retained build. The helper checks the
  result, refuses a run ID it has already recorded and checks the local PNG signatures,
  plus the WebM one if video was recorded. It cannot judge the pixels or know whether
  notes are true. An offline report supplies the artifact hash. If you also give
  --artifact, the hashes must match. Keep report files out of the journal folder itself.

export:
  Checks the snapshot against its saved SHA-256 and refuses existing destinations. It
  does not spend a pass or reopen a finished run. exported_sha256 names the exported
  copy. best_sha256 still names the latest kept build. Trust the project's source before
  running recovered code.

exit codes:
  0 records or shows progress. 2 means invalid input or evidence, a closed journal or no
  passes left. Entries are never replaced. For a damaged entry, keep the folder, inspect
  the last complete entry and start a new journal with the remaining passes.

The helper never runs a model, calls a network service or reverts edits.
"""


def note(value: str) -> str:
    if not value.strip():
        raise ValueError("expected a nonempty note")
    return value.strip()


def file_hash(path: Path) -> str:
    """Hash a regular file, never following paths from saved notes."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected an artifact file: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_new(source: Path, destination: Path, expected: str) -> None:
    """Only create new files. Detect changes between inspecting a file and copying it."""
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"expected a regular file: {source}")
    digest = hashlib.sha256()
    with source.open("rb") as src, destination.open("xb") as dest:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(chunk)
            dest.write(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"source changed during copy, do not use the incomplete copy at {destination}")


def snapshot_path(directory: Path, digest: str | None) -> Path:
    """Derive the name solely from a validated digest inside the specified journal."""
    if not digest or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("snapshots need a fingerprinted file")
    return directory / f"{digest}.snapshot"


def verify_snapshot(directory: Path, digest: str | None) -> Path:
    path = snapshot_path(directory, digest)
    if file_hash(path) != digest:
        raise ValueError("snapshot does not match the retained build, inspect the journal")
    return path


def read_object(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1_000_000:
        raise ValueError(f"expected a regular JSON file up to 1 MB: {path}")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def web_evidence(path: Path) -> dict:
    """Only import a completed, passing web-game-playtest run with local captures."""
    report = read_object(path)
    captures = report.get("captures")
    run_id = report.get("runId")
    if (report.get("schema") != "web-game-playtest/1" or report.get("passed") is not True
            or report.get("errors") != [] or not isinstance(captures, list) or not captures
            or not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9-]{36}", run_id)
            or type(report.get("completed")) is not int or report["completed"] < 3):
        raise ValueError(f"expected a passing web-game-playtest report: {path}")
    for name in captures:
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}\.png", name):
            raise ValueError("invalid capture name")
        image = path.parent / name
        if image.is_symlink() or not image.is_file():
            raise ValueError(f"missing capture: {image}")
        with image.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"invalid PNG signature: {image}")
    result = {"run_id": run_id, "report": str(path.resolve()), "captures": captures}
    if "video" in report:
        video = path.parent / "replay.webm"
        if report["video"] != video.name or video.is_symlink() or not video.is_file():
            raise ValueError("expected the local replay.webm recording")
        with video.open("rb") as stream:
            if stream.read(4) != b"\x1aE\xdf\xa3":
                raise ValueError("invalid WebM signature")
        result["video"] = str(video.resolve())
    if "sha256" in report:
        if not isinstance(report["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", report["sha256"]):
            raise ValueError("invalid artifact SHA-256")
        result["sha256"] = report["sha256"]
    return result


def summarize(events: list[dict]) -> dict:
    if not events:
        raise ValueError("journal missing, use start with a new directory")
    baseline = events[0]
    limit = baseline["limit"]
    if (baseline.get("schema") != "game-loop/1" or baseline.get("action") != "start"
            or baseline["effort"] not in PRESETS
            or (limit is None and baseline["effort"] != "ultra")
            or (limit is not None and (type(limit) is not int or limit < 1))):
        raise ValueError("invalid Game Loop journal")
    deadline = datetime.fromisoformat(baseline["until"]) if "until" in baseline else None
    expired = deadline is not None and datetime.now(timezone.utc) >= deadline
    best, attempts, rejected = 0, 0, 0
    retained_hash = retained_path = None
    finished = False
    seen = set()
    for index, event in enumerate(events):
        if finished:
            raise ValueError("journal already finished")
        if "sha256" in event and not re.fullmatch(r"[0-9a-f]{64}", event["sha256"]):
            raise ValueError("invalid artifact SHA-256")
        # Once a run tracks the artifact, omitting the flag must not silently drop the check.
        if retained_hash:
            if "sha256" not in event:
                raise ValueError("supply --artifact or an offline --web-report for this fingerprinted run")
            if event["action"] in ("finish", "discard") and event["sha256"] != retained_hash:
                raise ValueError("artifact differs from the best build, check the retained file")
        # A restored build may be fingerprinted for the first time after a discard.
        # Never carry a file location over to different bytes on a report-only keep.
        if event.get("sha256") != retained_hash:
            retained_path = None
        retained_hash = event.get("sha256")
        retained_path = event.get("artifact", retained_path)
        if "web" in event:
            run_id = event["web"]["run_id"]
            if run_id in seen:
                raise ValueError("run the playtest again, this report has already been used")
            seen.add(run_id)
        if not index:
            note(event["brief"])
            note(event["evidence"])
            continue
        if event["action"] == "finish":
            for key in CHECKS:
                note(event[key])
            finished = True
            continue
        if event["action"] not in ("keep", "discard"):
            raise ValueError("unknown journal action")
        attempts += 1
        if limit is not None and attempts > limit:
            raise ValueError("pass limit reached, verify the best build")
        for key in ("change", "evidence", "next"):
            note(event[key])
        if event["action"] == "keep":
            best, rejected = index, 0
        else:
            rejected += 1
    left = limit - attempts if limit is not None else None
    phase = "finished" if finished else "review" if expired or left == 0 else "rethink" if rejected >= 2 else "improve"
    next_test = events[-1].get("next", "Play the baseline and choose the weakest part")
    if phase == "review":
        next_test = "Verify the best build and report any remaining gaps"
    return {
        "brief": baseline["brief"], "effort": baseline["effort"], "phase": phase,
        "passes": attempts, "remaining": left, "until": baseline.get("until"),
        "best_pass": best, "best_evidence": events[best]["evidence"],
        "best_change": events[best].get("change"),
        "best_report": events[best].get("web", {}).get("report"),
        "best_sha256": retained_hash, "best_artifact": retained_path,
        "last_report": events[-1].get("web", {}).get("report"),
        "last_video": events[-1].get("web", {}).get("video"),
        "last_change": events[-1].get("change"),
        "last_decision": events[-1]["action"],
        "last_evidence": events[-1].get("evidence"),
        "verification": {k: events[-1][k] for k in CHECKS} if finished else None,
        "next": None if finished else next_test,
    }


def write_pointer(directory: Path) -> None:
    """Leave the journal location in the game's folder for the next chat."""
    folder, pointer = POINTER.parent, POINTER
    if folder.is_symlink() or pointer.is_symlink():
        raise ValueError(f"refusing to follow a link at {POINTER}")
    folder.mkdir(exist_ok=True)
    ignore = folder / ".gitignore"
    # Ignores itself and the pointer, so the user's .gitignore stays untouched.
    if not ignore.is_symlink() and not ignore.exists():
        ignore.write_text("# Game Loop journal location, local to this machine.\n*\n", encoding="utf-8")
    pointer.write_text(f"{directory.resolve()}\n", encoding="utf-8")


def read_pointer() -> Path:
    if POINTER.is_symlink() or not POINTER.is_file() or POINTER.stat().st_size > 4096:
        raise ValueError(f"no {POINTER.as_posix()} here, run from the game's folder or pass the journal path")
    directory = Path(POINTER.read_text(encoding="utf-8").strip())
    if not directory.is_absolute():
        raise ValueError(f"expected an absolute journal path in {POINTER.as_posix()}")
    return directory


def journal(directory: Path) -> list[dict]:
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"expected a journal directory: {directory}")
    records = []
    paths = list(directory.glob("*.json"))
    for n, path in enumerate(sorted(paths, key=lambda p: (len(p.name), p.name))):
        if path.name != f"{n:06d}.json":
            raise ValueError(f"unexpected journal entry or gap at {path.name}")
        records.append(read_object(path))
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, epilog=DETAILS,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(dest="action", required=True)
    for action, help_text in [
        ("start", "record the first playable build in a NEW directory"),
        ("keep", "record an improvement after retesting"),
        ("discard", "record a discarded pass after restoring and retesting the best build"),
        ("status", "show the best pass, next test and remaining budget"),
        ("export", "recover a verified snapshot to a NEW file without spending a pass"),
        ("finish", "record the final replay of the delivered build"),
    ]:
        cmd = actions.add_parser(action, help=help_text)
        if action == "status":
            cmd.add_argument("directory", type=Path, nargs="?",
                             help=f"journal directory, read from {POINTER.as_posix()} when omitted")
        else:
            cmd.add_argument("directory", type=Path, help="dedicated journal directory outside the game")
        if action == "export":
            cmd.add_argument("--out", type=Path, required=True, help="new file outside the journal")
            cmd.add_argument("--pass", dest="number", type=int, help="0 for baseline or an earlier kept pass")
            continue
        cmd.add_argument("--artifact", type=Path, help="one retained file to fingerprint or verify on resume")
        if action == "status":
            cmd.add_argument("--history", action="store_true", help="include earlier decisions for comparison")
            continue
        cmd.add_argument("--web-report", type=Path, help="fresh passing web-game-playtest report.json")
        if action == "start":
            cmd.add_argument("--brief", required=True, type=note)
            cmd.add_argument("--snapshot", action="store_true",
                             help="save the single file named by --artifact on start and each keep")
            cmd.add_argument("--effort", choices=PRESETS, default="arcade",
                             help="quick 3, arcade 8, overdrive 16, insane 32, ultra uncapped")
            cmd.add_argument("--passes", type=int, help="explicit pass limit, overrides effort")
            cmd.add_argument("--hours", type=float, help="remaining wall-clock budget in hours, including breaks")
        if action == "finish":
            for check in CHECKS:
                cmd.add_argument("--" + check, required=True, type=note, metavar="EVIDENCE")
        else:
            cmd.add_argument("--evidence", required=True, type=note, help="observed result and artifact location")
            if action != "start":
                cmd.add_argument("--change", required=True, type=note)
                cmd.add_argument("--next", required=True, type=note, help="next test or remaining weakness")

    args = vars(parser.parse_args())
    directory = args.pop("directory")
    try:
        directory = directory or read_pointer()
        artifact = args.pop("artifact", None)
        digest = file_hash(artifact) if artifact else None
        records = [] if args["action"] == "start" else journal(directory)
        state = summarize(records) if args["action"] != "start" else None
        snapshots = args.get("snapshot") if state is None else records[0].get("snapshot", False)
        if snapshots and args["action"] in ("start", "keep") and not artifact:
            raise ValueError("snapshot runs need --artifact on start and keep")
        if args["action"] == "export":
            if not snapshots:
                raise ValueError("no snapshot saved, only runs started with --snapshot can export")
            number = args["number"] if args["number"] is not None else state["best_pass"]
            if not 0 <= number <= state["passes"] or records[number]["action"] not in ("start", "keep"):
                raise ValueError("choose pass 0 or a kept pass from status --history")
            saved = records[number]["sha256"]
            source = verify_snapshot(directory, saved)
            dest = args["out"]
            if dest.resolve().is_relative_to(directory.resolve()):
                raise ValueError("choose a new file outside the journal")
            copy_new(source, dest, saved)
            result = {**state, "exported": str(dest.resolve()), "exported_pass": number, "exported_sha256": saved}
        elif args["action"] == "status":
            result = state
            if snapshots:
                result["best_snapshot"] = str(verify_snapshot(directory, result["best_sha256"]).resolve())
            if digest and not result["best_sha256"]:
                raise ValueError("best build has no fingerprint, inspect its evidence and replay it")
            if digest and digest != result["best_sha256"]:
                raise ValueError("artifact differs from the best build, check for newer edits")
            if args["history"]:
                result["history"] = [
                    {"pass": i, "decision": event["action"], "change": event.get("change"),
                     "evidence": event["evidence"], "report": event.get("web", {}).get("report")}
                    for i, event in enumerate(records) if event["action"] != "finish"
                ]
        else:
            if path := args.pop("web_report"):
                args["web"] = web_evidence(path)
                tested = args["web"].get("sha256")
                if tested and digest and tested != digest:
                    raise ValueError("web report tested a different artifact")
                digest = digest or tested
            if digest:
                args["sha256"] = digest
            if artifact:
                args["artifact"] = str(artifact.resolve())
            if args["action"] == "start":
                args["schema"] = "game-loop/1"
                passes = args.pop("passes")
                args["limit"] = passes if passes is not None else PRESETS[args["effort"]]
                if passes is not None and passes <= 0:
                    raise ValueError("passes must be positive")
                hours = args.pop("hours")
                if hours is not None:
                    if not math.isfinite(hours) or hours <= 0:
                        raise ValueError("hours must be finite and positive")
                    args["until"] = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
            elif state["phase"] == "review" and args["action"] != "finish":
                raise ValueError("budget exhausted, verify the best build")
            result = summarize(records + [args])
            if not records:
                directory.mkdir()
            if snapshots:
                path = snapshot_path(directory, result["best_sha256"])
                if args["action"] in ("start", "keep") and not path.exists():
                    copy_new(artifact, path, digest)
                result["best_snapshot"] = str(verify_snapshot(directory, result["best_sha256"]).resolve())
            # Exclusive create. A stale concurrent writer cannot replace the winning entry.
            with (directory / f"{len(records):06d}.json").open("x", encoding="utf-8") as stream:
                json.dump(args, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            if not records:
                try:
                    write_pointer(directory)
                except (OSError, ValueError) as exc:
                    print(f"game-loop: journal kept, but {exc}. Give the user its path.", file=sys.stderr)
        result["journal"] = str(directory.resolve())
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        print(f"game-loop: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
