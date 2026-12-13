#!/usr/bin/env python3
"""Group the errors in game log files by fingerprint, crashes first, then by sessions.

Give it the logs players or testers sent (one file per play session: Godot's
user://logs/godot*.log, Unity's Player.log and Player-prev.log, Unreal's
Saved/Logs/*.log, or browser console text) and it prints one line per distinct
error: crashes first, then the rest, each ranked by how many sessions hit it.
Each group gets a short ID that stays the same across versions, so the logs of
the next version can confirm a fix: --expect-gone ID exits 1 while that error
still appears, and --baseline compares with a saved --json report.

A fingerprint is the engine, the kind of error, the message with numbers and
addresses blanked, and the first frame of the game's own code without its line
number (lines move when code is edited; the error is the same one). Browser
messages differ by browser for the same bug, so browser errors are keyed on the
error type and the top frame instead of the message.

Formats read: Godot 4 (SCRIPT ERROR / ERROR with "at:" and GDScript backtraces),
Unity player logs (exceptions with Mono or IL2CPP frames, Debug.LogError in
Development builds, Mono native crash reports), Unreal Engine 5 logs (Error and
Fatal lines, Blueprint "Accessed None", ensure and assertion failures, critical
errors), and browser error reports with stacks from Chrome or Edge (V8), Safari or Firefox.

Standard library only. Read-only: nothing is written and nothing is sent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TOOL = "group_errors"
SCHEMA = 1
ENGINES = ("godot", "unity", "unreal", "browser")
LOG_SUFFIXES = {".log", ".txt"}
LOOKAHEAD = 12  # lines after an error head that may hold its frames
MAX_MESSAGE = 240

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
HEX_RE = re.compile(r"\b0x[0-9a-fA-F]+\b")
GUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
NUMBER_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])")
UE_INSTANCE_RE = re.compile(r"_C_\d+\b")
UE_PIE_RE = re.compile(r"UEDPIE_\d+_")
SPACE_RE = re.compile(r"\s+")

# Godot 4: "SCRIPT ERROR: msg" or "ERROR: msg", then "   at: func (res://file.gd:12)" and,
# from 4.5, "GDScript backtrace (most recent call first):" with "[0] func (res://file.gd:12)".
GODOT_HEAD_RE = re.compile(r"^(SCRIPT ERROR|ERROR): (.*)$")
GODOT_AT_RE = re.compile(r"^\s+at: (.+)$")
GODOT_BT_RE = re.compile(r"^\s+\[0\] (.+)$")
GODOT_SIGNS = ("Godot Engine v", "GDScript backtrace", "SCRIPT ERROR: ", "Program crashed with signal")
# Printed by the crash handler, which Godot 4.7 builds into debug builds only. MSVC builds name no signal.
GODOT_CRASH_RE = re.compile(r"^(?:handle_crash|CrashHandlerException): Program crashed(?: with signal (\d+))?\s*$")
GODOT_NATIVE_RE = re.compile(r"^\[\d+\] (.+)$")
NATIVE_SOURCE_RE = re.compile(r"\((?P<src>[^()?:\s][^()?:]*):\d+")
NATIVE_MODULE_RE = re.compile(r"\((?P<mod>[^()\s]+\+[0-9a-fA-F]+)\)")
NATIVE_LINUX_RE = re.compile(r"^(?P<mod>[^\s(\[]+)\([^)]*\) \[(?P<addr>0x[0-9a-fA-F]+)\]")
NATIVE_SYSTEM_RE = re.compile(r"_sigtramp|libsystem_|libc\.so|libpthread|ntdll|KERNELBASE|kernel32", re.I)
# The same numbers on Linux and macOS; a name keeps them apart after numbers are normalized.
SIGNAL_NAMES = {4: "SIGILL", 5: "SIGTRAP", 6: "SIGABRT", 8: "SIGFPE", 11: "SIGSEGV"}
GODOT_CRASH_END = "-- END OF GDSCRIPT BACKTRACE --"
GODOT_CRASH_LOOKAHEAD = 200  # the C++ backtrace comes first and can run long

# Unity: "NullReferenceException: msg" then "  at Type.Method () [0x0001d] in <hash>:0".
UNITY_EXC_RE = re.compile(r"^([A-Za-z_][\w.`]*(?:Exception|Error)): (.*)$")
UNITY_FRAME_RE = re.compile(r"^\s+at (.+?\))(?: \[0x[0-9a-fA-F]+\])?(?: in .*)?\s*$")
UNITY_LOGFRAME_RE = re.compile(r"^([\w.`<>+/\[\],]+:[\w.`<>]+ \(.*?\))(?: \(at .*\))?\s*$")
UNITY_MANAGED_RE = re.compile(r"^\s+at (\S+:\S+) <0x[0-9a-fA-F]+>")
UNITY_SIGNS = ("Initialize engine version:", "Mono path[0]", "(Filename: ")
UNITY_ENGINE_PREFIXES = ("UnityEngine.", "UnityEditor.", "Unity.", "System.", "Mono.", "<unknown>")

# Unreal: "[2026.11.15-16.39.16:432][759]LogCategory: Error: msg" (the prefix is optional).
UE_PREFIX_RE = re.compile(r"^\[\d{4}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}:\d{3}\]\[\s*\d+\]")
UE_LINE_RE = re.compile(r"^(?P<cat>[A-Za-z]\w*): (?:(?P<sev>Fatal|Error|Warning|Display|Verbose|VeryVerbose):(?: |$))?(?P<msg>.*)$")
UE_FILE_RE = re.compile(r"\s*\[File:\s*(?P<file>[^\]]+)\]\s*\[Line:\s*\d+\]\s*")
UE_BP_CONTEXT_RE = re.compile(r" in (/\S+)$")
UE_CALLSTACK_RE = re.compile(r"\[Callstack\]\s+0x[0-9a-fA-F]+\s+(?P<frame>.+?)(?:\s+\[[^\]]*\]\)?)?\s*$")
UE_SIGNS = ("LogInit:", "LogWindows:", "LogMac:", "LogLinux:", "LogOutputDevice:", "LogScript:")

# Browsers: "TypeError: msg" (optionally "Uncaught ..."), V8 frames "    at fn (url:1:2)",
# Safari and Firefox frames "fn@url:1:2".
BROWSER_HEAD_RE = re.compile(r"(?:^|\s)(?:Uncaught (?:\(in promise\) )?)?(?P<type>[A-Z]\w*Error|Error): (?P<msg>.*)$")
V8_FRAME_RE = re.compile(r"^\s+at (?:(?P<fn>.+?) \()?(?P<loc>[^\s()]+?):\d+:\d+\)?\s*$")
AT_FRAME_RE = re.compile(r"^(?P<fn>[^@\s]*)@(?P<loc>\S+?):\d+:\d+\s*$")
BUNDLE_HASH_RE = re.compile(r"[-.](?P<hash>[A-Za-z0-9_]{8,})(?=\.m?js$)")
# The property a TypeError was reading, which each browser words differently:
# Chrome "Cannot read properties of undefined (reading 'position')", Safari "undefined is not an
# object (evaluating 'enemy.position')", Firefox "can't access property "position", enemy is undefined".
BROWSER_PROPERTY_RES = (
    re.compile(r"\(reading '(?P<prop>[^']+)'\)"),
    re.compile(r"\(evaluating '(?:[^']*\.)?(?P<prop>[^'.()\[\]]+)'\)"),
    re.compile(r"can't access property \"(?P<prop>[^\"]+)\""),
)
USER_AGENT_RE = re.compile(r"Mozilla/5\.0 \(")


@dataclass
class Event:
    engine: str
    kind: str
    message: str
    frame: str
    line: int
    fatal: bool = False


@dataclass
class Group:
    id: str
    engine: str
    kind: str
    message: str
    frame: str
    fatal: bool
    count: int = 0
    files: list[str] = field(default_factory=list)
    example: dict = field(default_factory=dict)


def clean(line: str) -> str:
    return ANSI_RE.sub("", line).rstrip("\r\n")


def normalize(message: str) -> str:
    text = GUID_RE.sub("<guid>", message)
    text = HEX_RE.sub("0x?", text)
    text = UE_PIE_RE.sub("", text)
    text = UE_INSTANCE_RE.sub("_C_N", text)
    text = NUMBER_RE.sub("N", text)
    text = SPACE_RE.sub(" ", text).strip()
    return text[:MAX_MESSAGE]


def strip_line_number(frame: str) -> str:
    """'step (res://main.gd:24)' -> 'step (res://main.gd)'; keeps frames without a line as they are."""
    return re.sub(r":\d+(?::\d+)?(\)?)\s*$", r"\1", frame.strip())


def detect_engine(lines: list[str]) -> str | None:
    sample = lines[:4000]
    if any(UE_PREFIX_RE.match(line) for line in sample[:200]) or any(line.startswith(UE_SIGNS) for line in sample[:400]):
        return "unreal"
    if any(sign in line for line in sample for sign in UNITY_SIGNS) or any(
        UNITY_FRAME_RE.match(line) and "[0x" in line for line in sample
    ):
        return "unity"
    if any(sign in line for line in sample for sign in GODOT_SIGNS) or any(
        GODOT_HEAD_RE.match(line) and index + 1 < len(sample) and GODOT_AT_RE.match(sample[index + 1])
        for index, line in enumerate(sample)
    ):
        return "godot"
    if any(V8_FRAME_RE.match(line) or AT_FRAME_RE.match(line) for line in sample):
        return "browser"
    # A report with no stack, such as a muted "Script error.", still names its browser.
    if any(USER_AGENT_RE.search(line) for line in sample) and any(BROWSER_HEAD_RE.search(line) for line in sample):
        return "browser"
    return None


def godot_native_frame(text: str) -> str:
    """A native crash frame: its source file when symbols exist, else module+offset (stable per build)."""
    source = NATIVE_SOURCE_RE.search(text)
    if source:
        return source.group("src").strip()
    module = NATIVE_MODULE_RE.search(text)
    if module:
        return module.group("mod")
    linux = NATIVE_LINUX_RE.match(text)
    if linux:
        return f"{linux.group('mod')}+{linux.group('addr')}"
    return ""


def parse_godot(lines: list[str]) -> list[Event]:
    events = []
    for index, line in enumerate(lines):
        crash = GODOT_CRASH_RE.match(line)
        if crash:
            script_frame = native_frame = ""
            for follow in lines[index + 1 : index + 1 + GODOT_CRASH_LOOKAHEAD]:
                if follow.startswith(GODOT_CRASH_END):
                    break
                first = GODOT_BT_RE.match(follow)
                if first and not script_frame:
                    script_frame = strip_line_number(first.group(1))
                native = GODOT_NATIVE_RE.match(follow)
                if native and not native_frame and not NATIVE_SYSTEM_RE.search(native.group(1)):
                    native_frame = godot_native_frame(native.group(1))
            message = "Program crashed"
            if crash.group(1):
                number = int(crash.group(1))
                message += f" with signal {number}" + (f" ({SIGNAL_NAMES[number]})" if number in SIGNAL_NAMES else "")
            events.append(Event("godot", "crash", message, script_frame or native_frame, index + 1, fatal=True))
            continue
        head = GODOT_HEAD_RE.match(line)
        if not head:
            continue
        at_frame = backtrace = ""
        for follow in lines[index + 1 : index + 1 + LOOKAHEAD]:
            if GODOT_HEAD_RE.match(follow) or not follow.startswith((" ", "\t")):
                break
            at = GODOT_AT_RE.match(follow)
            if at and not at_frame:
                at_frame = at.group(1)
            first = GODOT_BT_RE.match(follow)
            if first and not backtrace:
                backtrace = first.group(1)
        frame = strip_line_number(backtrace or at_frame)
        events.append(Event("godot", head.group(1), head.group(2), frame, index + 1))
    return events


def first_own_frame(frames: list[str]) -> str:
    for frame in frames:
        if not frame.startswith(UNITY_ENGINE_PREFIXES):
            return frame
    return frames[0] if frames else ""


def parse_unity(lines: list[str]) -> list[Event]:
    events = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip() == "Native Crash Reporting":
            message, frames = "native crash", []
            in_managed = False
            for follow in lines[index + 1 : index + 400]:
                if follow.startswith("Got a ") and message == "native crash":
                    message = follow.strip().split(" while ")[0] + " (native crash)"
                if "Managed Stacktrace:" in follow:
                    in_managed = True
                    continue
                if in_managed:
                    managed = UNITY_MANAGED_RE.match(follow)
                    if managed:
                        frames.append(managed.group(1))
                    elif follow.startswith("====") and frames:
                        break
            events.append(Event("unity", "crash", message, first_own_frame(frames), index + 1, fatal=True))
            index += 1
            continue
        exc = UNITY_EXC_RE.match(line)
        if exc:
            frames = []
            for follow in lines[index + 1 : index + 1 + LOOKAHEAD * 3]:
                frame = UNITY_FRAME_RE.match(follow)
                if not frame:
                    break
                frames.append(frame.group(1))
            events.append(Event("unity", exc.group(1), exc.group(2), first_own_frame(frames), index + 1))
            index += 1
            continue
        if line.startswith("UnityEngine.Debug:ExtractStackTraceNoAlloc"):
            # Development builds print a stack after every Debug.Log*; the message is the line above.
            frames = []
            for follow in lines[index + 1 : index + 1 + LOOKAHEAD * 2]:
                frame = UNITY_LOGFRAME_RE.match(follow)
                if not frame:
                    break
                frames.append(frame.group(1))
            calls = [frame for frame in frames if frame.startswith("UnityEngine.Debug:Log")]
            if calls and calls[-1].startswith(("UnityEngine.Debug:LogError", "UnityEngine.Debug:LogAssertion")):
                message_index = index - 1
                while message_index >= 0 and not lines[message_index].strip():
                    message_index -= 1
                after = frames[frames.index(calls[-1]) + 1 :]
                if message_index >= 0:
                    events.append(
                        Event("unity", "LogError", lines[message_index].strip(), first_own_frame(after), message_index + 1)
                    )
        index += 1
    return events


def unreal_block(lines: list[str], start: int, category: str) -> tuple[list[str], str, int]:
    """The lines after an ensure or critical error that belong to it.

    Unreal follows these with description lines, a "Stack:" line and "[Callstack] 0x... module!Function"
    lines, all in the same category at the same verbosity, so without this each would count as an error.
    Returns the description lines, the first call-stack function and the last line index used.
    """
    detail: list[str] = []
    frame, end, in_stack = "", start, False
    for offset in range(start + 1, min(len(lines), start + 400)):
        raw = lines[offset]
        parsed = UE_LINE_RE.match(UE_PREFIX_RE.sub("", raw, count=1))
        same = parsed is not None and parsed.group("cat") == category
        if UE_PREFIX_RE.match(raw) and not same:
            break
        text = (parsed.group("msg") if same else raw).strip()
        stack = UE_CALLSTACK_RE.search(text)
        if stack:
            in_stack = True
            frame = frame or stack.group("frame")
        elif text == "Stack:":
            in_stack = True
        elif text and in_stack:
            break
        elif text:
            detail.append(text)
        end = offset
    return detail, frame, end


def parse_unreal(lines: list[str]) -> list[Event]:
    events = []
    skip_until = -1
    for index, raw in enumerate(lines):
        if index <= skip_until:
            continue
        parsed = UE_LINE_RE.match(UE_PREFIX_RE.sub("", raw, count=1))
        if not parsed:
            continue
        category, severity, message = parsed.group("cat"), parsed.group("sev"), parsed.group("msg").strip()
        if not message or message in ("Stack:", "=== Handled ensure: ===") or message.startswith("[Callstack]"):
            continue  # parts of an ensure or crash block; the "Ensure condition failed" line follows the header
        if message.startswith("=== Critical error: ==="):
            detail, stack_frame, skip_until = unreal_block(lines, index, category)
            crash_message = detail[0] if detail else "critical error"
            file_match = UE_FILE_RE.search(crash_message)
            frame = file_match.group("file").strip() if file_match else stack_frame
            crash_message = UE_FILE_RE.sub(" ", crash_message).strip()
            events.append(Event("unreal", "crash", crash_message, frame, index + 1, fatal=True))
            continue
        accessed_none = category == "LogScript" and "Accessed None" in message
        is_ensure = message.startswith("Ensure condition failed")
        if severity not in ("Error", "Fatal") and not accessed_none and not is_ensure:
            continue
        frame = ""
        if is_ensure:
            _, stack_frame, skip_until = unreal_block(lines, index, category)
            frame = stack_frame
        file_match = UE_FILE_RE.search(message)
        if file_match:
            frame = file_match.group("file").strip()
            message = UE_FILE_RE.sub(" ", message).strip()
        context = UE_BP_CONTEXT_RE.search(message) if accessed_none else None
        if context:
            frame = context.group(1)
            message = message[: context.start()]
        kind = "ensure" if is_ensure else "Blueprint" if accessed_none else severity
        events.append(Event("unreal", kind, f"{category}: {message}", frame, index + 1, fatal=severity == "Fatal"))
    return events


def browser_location(location: str) -> str:
    name = location.split("?")[0].split("#")[0].rsplit("/", 1)[-1]
    hashed = BUNDLE_HASH_RE.search(name)
    if hashed and any(char.isdigit() for char in hashed.group("hash")):
        name = name[: hashed.start()] + name[hashed.end() :]
    return name


def parse_browser(lines: list[str]) -> list[Event]:
    events = []
    index = 0
    while index < len(lines):
        head = BROWSER_HEAD_RE.search(lines[index])
        if not head or V8_FRAME_RE.match(lines[index]):
            index += 1
            continue
        frame = ""
        consumed = index
        for offset, follow in enumerate(lines[index + 1 : index + 1 + LOOKAHEAD * 2], start=index + 1):
            repeat = BROWSER_HEAD_RE.search(follow) if offset == index + 1 else None
            if repeat and repeat.group("type", "msg") == head.group("type", "msg"):
                consumed = offset  # V8's error.stack starts with the same "Type: message" line
                continue
            v8 = V8_FRAME_RE.match(follow)
            other = AT_FRAME_RE.match(follow)
            match = v8 or other
            if not match:
                break
            consumed = offset
            if not frame:
                function = (match.group("fn") or "").strip() or "<anonymous>"
                frame = f"{function} ({browser_location(match.group('loc'))})"
        events.append(Event("browser", head.group("type"), head.group("msg").strip(), frame, index + 1))
        index = consumed + 1
    return events


PARSERS = {"godot": parse_godot, "unity": parse_unity, "unreal": parse_unreal, "browser": parse_browser}


def browser_property(message: str) -> str:
    for pattern in BROWSER_PROPERTY_RES:
        found = pattern.search(message)
        if found:
            return found.group("prop")
    return ""


def fingerprint(event: Event) -> tuple[str, str]:
    message = normalize(event.message)
    if event.engine == "browser" and event.frame:
        # Each browser words the same bug differently, so key on what stays the same.
        key = f"{event.engine}|{event.kind}|{browser_property(event.message)}|{event.frame}"
    else:
        key = f"{event.engine}|{event.kind}|{message}|{event.frame}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:8], message


def collect_files(paths: list[str]) -> tuple[list[Path], list[str]]:
    files, missing = [], []
    for raw in paths:
        path = Path(raw).expanduser()
        if path.is_dir():
            files.extend(
                sorted(child for child in path.rglob("*") if child.is_file() and child.suffix.lower() in LOG_SUFFIXES)
            )
        elif path.is_file():
            files.append(path)
        else:
            missing.append(raw)
    unique = list(dict.fromkeys(files))
    return unique, missing


def build_groups(files: list[Path], engine_choice: str) -> tuple[list[Group], dict, list[str], list[str]]:
    groups: dict[str, Group] = {}
    by_engine: dict[str, int] = {}
    unrecognized, unreadable = [], []
    for path in files:
        try:
            lines = [clean(line) for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines()]
        except OSError:
            unreadable.append(path.as_posix())
            continue
        engine = detect_engine(lines) if engine_choice == "auto" else engine_choice
        if engine is None:
            unrecognized.append(path.as_posix())
            continue
        by_engine[engine] = by_engine.get(engine, 0) + 1
        for event in PARSERS[engine](lines):
            group_id, message = fingerprint(event)
            group = groups.get(group_id)
            if group is None:
                group = groups[group_id] = Group(
                    group_id, event.engine, event.kind, message, event.frame, event.fatal,
                    example={"file": path.as_posix(), "line": event.line, "text": event.message[:MAX_MESSAGE]},
                )
            group.count += 1
            group.fatal = group.fatal or event.fatal
            if path.as_posix() not in group.files:
                group.files.append(path.as_posix())
    # A crash ends the player's session, so crashes lead; within each, sessions reached.
    ranked = sorted(groups.values(), key=lambda g: (not g.fatal, -len(g.files), -g.count, g.id))
    return ranked, by_engine, unrecognized, unreadable


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="group_errors.py",
        description="Group the errors in game log files by fingerprint: crashes first, then by sessions affected.",
        epilog=(
            "examples:\n"
            "  python scripts/group_errors.py player-logs/\n"
            "  python scripts/group_errors.py logs-v1.2/ --json > v1.2.json\n"
            "  python scripts/group_errors.py logs-v1.3/ --baseline v1.2.json --expect-gone 3f2a9c1d\n\n"
            "one file is one session: pass a folder and every *.log and *.txt under it is read.\n"
            "--json always lists every group, so its output can be a later --baseline.\n\n"
            "exit codes: 0 report printed (and no --expect-gone group found),\n"
            "            1 an --expect-gone group still appears,\n"
            "            2 a path is missing, no log files were found, no file was in a known\n"
            "              format, or the baseline cannot be read"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="+", metavar="LOG_OR_FOLDER", help="log files, or folders of them")
    parser.add_argument("--engine", choices=("auto", *ENGINES), default="auto", help="log format (default: detect per file)")
    parser.add_argument("--json", action="store_true", help="print one JSON object with every group instead of text")
    parser.add_argument("--top", type=int, default=20, metavar="N", help="groups to print as text (default: 20; 0 = all)")
    parser.add_argument("--baseline", metavar="REPORT_JSON", help="an earlier --json report: mark groups new, still there or gone")
    parser.add_argument(
        "--expect-gone", action="append", default=[], metavar="ID",
        help="a group ID the fix should have removed; exit 1 if it still appears (repeatable, or comma-separated)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top must be 0 or more")
    expect_gone = {item.strip() for value in args.expect_gone for item in value.split(",") if item.strip()}

    files, missing = collect_files(args.paths)
    if missing:
        for raw in missing:
            print(f"error: no such file or folder: '{raw}'", file=sys.stderr)
        return 2
    if not files:
        print("error: no log files found (folders are searched for *.log and *.txt)", file=sys.stderr)
        return 2

    baseline_ids: dict[str, dict] = {}
    if args.baseline:
        try:
            baseline = json.loads(Path(args.baseline).expanduser().read_text(encoding="utf-8"))
            baseline_ids = {group["id"]: group for group in baseline["groups"]}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"error: cannot read baseline '{args.baseline}': {exc}", file=sys.stderr)
            return 2

    groups, by_engine, unrecognized, unreadable = build_groups(files, args.engine)
    readable = len(files) - len(unreadable)
    if not by_engine:
        print(
            f"error: none of the {readable} readable file(s) looks like a Godot, Unity, Unreal or browser log; "
            "pass --engine to choose the format",
            file=sys.stderr,
        )
        return 2

    sessions = sum(by_engine.values())
    still_there = sorted(expect_gone & {group.id for group in groups})
    gone = [group for group_id, group in baseline_ids.items() if group_id not in {g.id for g in groups}]

    def status(group: Group) -> str | None:
        if not baseline_ids:
            return None
        return "still there" if group.id in baseline_ids else "new"

    if args.json:
        print(
            json.dumps(
                {
                    "tool": TOOL,
                    "schema": SCHEMA,
                    "sessions": sessions,
                    "sessions_by_engine": by_engine,
                    "unrecognized": unrecognized,
                    "unreadable": unreadable,
                    "group_count": len(groups),
                    "groups": [
                        {
                            "id": group.id,
                            "engine": group.engine,
                            "kind": group.kind,
                            "message": group.message,
                            "frame": group.frame,
                            "fatal": group.fatal,
                            "sessions": len(group.files),
                            "count": group.count,
                            "example": group.example,
                            "status": status(group),
                        }
                        for group in groups
                    ],
                    "gone": [{"id": group["id"], "message": group.get("message", "")} for group in gone],
                    "expect_gone_still_there": still_there,
                },
                indent=2,
            )
        )
    else:
        engines = ", ".join(f"{name} {count}" for name, count in sorted(by_engine.items()))
        print(f"Scanned {sessions} session log(s): {engines}.")
        if unrecognized:
            print(f"Skipped {len(unrecognized)} file(s) in no known format, e.g. {unrecognized[0]}")
        if unreadable:
            print(f"Could not read {len(unreadable)} file(s), e.g. {unreadable[0]}")
        shown = groups if args.top == 0 else groups[: args.top]
        print(f"{len(groups)} error group(s), crashes first, then by sessions affected" + (f"; top {len(shown)}:" if shown else "."))
        for rank, group in enumerate(shown, start=1):
            tags = " CRASH" if group.fatal else ""
            mark = status(group)
            if mark:
                tags += f" [{mark}]"
            print(
                f"{rank:>3}. {group.id}  {len(group.files)}/{sessions} sessions  {group.count}x  "
                f"{group.engine} {group.kind}{tags}"
            )
            print(f"     {group.example['text']}")
            if group.frame:
                print(f"     at {group.frame}")
            print(f"     first: {group.example['file']}:{group.example['line']}")
        if baseline_ids:
            print(f"Gone since the baseline: {len(gone)}")
            for group in gone:
                print(f"     {group['id']}  {group.get('message', '')}")
        if expect_gone:
            if still_there:
                print(f"STILL THERE: {', '.join(still_there)}")
            else:
                print(f"Gone as expected: {', '.join(sorted(expect_gone))}")
    return 1 if still_there else 0


if __name__ == "__main__":
    sys.exit(main())
