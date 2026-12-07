---
name: crash-triage
description: >
  Triages errors and crashes in players' builds of Godot, Unity, Unreal and browser games: groups
  logs and crash reports, puts crashes first and the rest by sessions affected, and confirms the
  fix in the next version. Use for "players say it crashes", Player.log, godot.log, Saved/Crashes, or a bug
  players hit that never shows in the editor. Not for an error in your own editor run (engine
  scripting skills), a build that will not package (`godot-export`, `unity-build-pipeline`,
  `unreal-packaging`) or corrupt saves (`save-systems`).
---

# Crash triage

Turn a pile of player reports into a short ranked list of distinct errors, fix the worst one
(a crash, or the error that reaches the most players), and prove with the next version's logs
that it is gone. Targets Godot 4.7, Unity 6.3 LTS, Unreal 5.8 and current Chrome, Edge, Safari
and Firefox.

Most errors players hit are not crashes. A Godot release export skips the failed line and carries
on with `null`; a Unity exception skips the rest of that `Update()` every frame; a browser game
keeps its loop running. The game looks fine while a pickup never counts or a menu never opens, and
few players write in. Fix crashes first, then read the top logged errors for lost progress.

## When to use

- Players, testers or a store report crashes, freezes or "it stopped working", and there are
  logs, crash dumps or a crash-reporting service to read.
- There are many reports and you need to know which bug to fix first.
- A fix shipped and you need to show it removed the error.
- Before a release, so the next report is readable: a version line, breadcrumbs, symbols or
  source maps kept per build.

**Not this skill:** one error in your own editor session (`godot-gdscript`,
`unity-csharp-scripting`, `unreal-blueprints`, `unreal-cpp-gameplay`), a build that fails or a
packaged game that will not start on your machine (`godot-export`, `unity-build-pipeline`,
`unreal-packaging`), saves corrupted by a crash (`save-systems`), stutter and frame drops
(`performance-optimization`).

## Workflow

1. **Collect one log per session, with its version.** Ask the user where reports arrive: files
   players attach, a crash-reporting service, a store's crash page, a bug channel. Each engine's
   log and crash-file locations are in `references/engine-logs.md`. Godot keeps the last 5
   sessions (`godot.log` plus dated copies), Unity keeps two (`Player.log`, `Player-prev.log`),
   so ask for the whole folder. If logs carry no version or recent events, add Pattern 1 first:
   triage without them is guesswork. Set aside sessions that are not players: your own and CI
   runs, bots and headless browsers (`HeadlessChrome` in the user agent), and copies of one file.
2. **Group and rank.** Run the bundled grouper on the folder (path relative to this skill):

   ```bash
   python scripts/group_errors.py player-logs/
   python scripts/group_errors.py player-logs/ --json > v1.2.json   # keep it for step 7
   ```

   It reads Godot, Unity, Unreal and browser stack text, gives each distinct error a short ID, and
   lists crashes first, then the rest, each by sessions affected. One loop can log the same error
   thousands of times in one session; sessions, not lines, say how many players it reached. A
   crash ends the session, so fix the top crash first unless an error reaches far more sessions
   and loses players' progress; say which you chose and why.
3. **Make the top group readable.** Release stacks often lack file and line: Unity Mono release
   frames end `in <hash>:0`, IL2CPP needs a player setting, Unreal needs the `.pdb` or `.dSYM` of
   that exact build, a bundled web game needs its source map. See the reference's symbols
   section. Do not guess the line from a method name when the build's symbols can be found.
4. **Read the evidence around it.** The lines just before the error are the breadcrumbs: the
   level loaded, the menu opened, the last purchase. Check the version, OS and GPU from the
   Pattern 1 line (Godot also prints `Using Device #0: ...` near the top, Unity on Metal
   `Using device ...`). An error that only comes from one GPU family or driver is a device
   problem, not game logic.
5. **Reproduce in a release-like build.** Follow the breadcrumbs on a matching device. Godot
   release exports and Unreal Shipping builds behave differently from the editor (Gotchas), so
   reproduce in an exported or packaged build, then confirm the cause in a debug build.
6. **Fix the cause, then make the path fail safe.** Fix why the object was null or freed rather
   than wrapping the line in a null check. Then apply what the player earned (score, pickups,
   purchases, save) before anything that can fail, so a later error cannot eat it.
7. **Confirm in the next version.** Bump the version the game reports, ship, and collect logs from
   at least as many sessions as before. Then run:

   ```bash
   python scripts/group_errors.py player-logs-v1.3/ --baseline v1.2.json --expect-gone 3f2a9c1d
   ```

   Pass: exit 0, `Gone as expected: 3f2a9c1d`, and no new group tagged `CRASH [new]`. Exit 1
   means the error still appears in the new version. If the user has to gather the logs, ask
   them to collect sessions from players or testers on the new version and report back where
   they are.
8. **Report** the group ID, sessions affected before and after, the cause, the fix, and what was
   not checked (devices not tried, too few sessions on the new version).

## Patterns

### 1. A version line and breadcrumbs in every log

Write one line with the version, OS and GPU when the game starts, and one short line for each
event worth knowing before an error. Keep breadcrumbs to events, never player data.

```gdscript
# Godot 4.7 autoload "Crash". Prints go to user://logs/godot.log in release exports too.
extends Node

var capture := ErrorCapture.new()  # Pattern 2


func _ready() -> void:
	OS.add_logger(capture)
	print("version %s %s %s" % [ProjectSettings.get_setting("application/config/version"),
			OS.get_name(), RenderingServer.get_video_adapter_name()])


func crumb(event: String) -> void:
	print("crumb ", event)  # Crash.crumb("level_start forest")
```

```csharp
// Unity 6.3 LTS. Application.logMessageReceived still gets LogType.Error in release players,
// where Player.log prints Debug.LogError with no level at all.
using System.Collections.Generic;
using UnityEngine;

public static class CrashLog
{
    public static readonly List<string> Recent = new List<string>();

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void Install()
    {
        Recent.Clear();
        Application.logMessageReceived -= OnLog;
        Application.logMessageReceived += OnLog;
        Debug.Log($"version {Application.version} {SystemInfo.operatingSystem} {SystemInfo.graphicsDeviceName}");
    }

    public static void Crumb(string gameEvent) => Debug.Log("crumb " + gameEvent);

    static void OnLog(string message, string stackTrace, LogType type)
    {
        if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
        Recent.Add($"{type} {message}\n{stackTrace}");  // send these with a bug report
        if (Recent.Count > 50) Recent.RemoveAt(0);
    }
}
```

```cpp
// Unreal 5.8. Add "EngineSettings" to the module's Build.cs dependencies.
#include "GeneralProjectSettings.h"

UE_LOG(LogTemp, Display, TEXT("version %s"), *GetDefault<UGeneralProjectSettings>()->ProjectVersion);
UE_LOG(LogTemp, Display, TEXT("crumb level_start %s"), *LevelName);
```

```js
// Browser games (three.js r187, Phaser 4.2, PixiJS 8): one report per error, saved per session.
const VERSION = '1.3.0';
const SESSION = crypto.randomUUID();
const crumbs = [];

export function crumb(event) {
  crumbs.push(event);
  if (crumbs.length > 20) crumbs.shift();
}

function report(error) {
  const text = `${error.name}: ${error.message}\n${error.stack ?? ''}\n` +
    `version ${VERSION} ${navigator.userAgent}\ncrumbs ${crumbs.join(' | ')}\n`;
  navigator.sendBeacon(`/errors/${SESSION}`, text);  // your endpoint appends to <session>.log
}

// A muted cross-origin error has no error object, only the message "Script error.".
window.addEventListener('error', (event) =>
  report(event.error ?? { name: 'Error', message: event.message, stack: '' }));
window.addEventListener('unhandledrejection', (event) =>
  report(event.reason instanceof Error ? event.reason : new Error(String(event.reason))));
```

### 2. Capture errors inside a Godot game

Godot 4.5 added `Logger`: register one with `OS.add_logger()` and it receives every error the
engine reports, from any thread, so a bug-report button can attach the last few.

```gdscript
# Godot 4.7.
class_name ErrorCapture extends Logger

var recent: PackedStringArray = []
var _mutex := Mutex.new()


func _log_error(function: String, file: String, line: int, code: String, rationale: String,
		editor_notify: bool, error_type: int, script_backtraces: Array[ScriptBacktrace]) -> void:
	var where := "%s (%s:%d)" % [function, file, line]
	if not script_backtraces.is_empty() and script_backtraces[0].get_frame_count() > 0:
		var top := script_backtraces[0]
		where = "%s (%s:%d)" % [top.get_frame_function(0), top.get_frame_file(0), top.get_frame_line(0)]
	_mutex.lock()
	recent.append("%s at %s" % [rationale if rationale != "" else code, where])
	if recent.size() > 50:
		recent.remove_at(0)
	_mutex.unlock()


func _log_message(message: String, error: bool) -> void:
	pass
```

A release export reports no script errors, so there this only sees `push_error()` and engine
errors. Use `push_error()` for the checks you care about in shipped builds.

### 3. Fail safe after the fix

```gdscript
# Godot 4.7: count the pickup before the parts that can fail. If the effect errors, the debug
# build stops this function there, but the score is already counted.
func collect(item: Pickup) -> void:
	score += item.value
	Crash.crumb("pickup %s" % item.kind)
	item.queue_free()
	item.play_collect_effect()
```

A reference you keep (a target, an enemy in a list) can be freed by other code between frames:
test it with `is_instance_valid()` before use. A freed object passed to a typed parameter fails
at the call itself, so guard at the caller.

## Gotchas

- **Players lose progress but nothing crashed** → in a Godot 4.7 release export a failed line
  logs nothing and execution continues with `null`; in Unity an exception skips the rest of that
  method each frame. Apply state first (Pattern 3) and test the exported build, not the editor.
- **The Godot editor logs an error but the release export crashes** → calling a method on a
  `null` typed variable printed `Cannot call method ... on a null value` in the editor and
  segfaulted the 4.7.2 release template. Fix the null; check with `is_instance_valid()`.
- **A Godot release log just stops** → a native crash. Godot 4.7 builds its crash handler
  (`Program crashed with signal N` plus a GDScript backtrace) into debug builds only, so a
  release export dies silently on every platform. The last lines in
  the file log are the breadcrumbs. Release builds also buffer stdout
  (`application/run/flush_stdout_on_print` is off), so read `godot.log`, not a captured console,
  which loses its last lines on a crash.
- **No script errors at all in release Godot logs** → release exports skip script error checks.
  To see them, give testers a build exported with `--export-debug` and collect their logs.
  `debug/settings/gdscript/always_track_call_stacks` adds backtraces to `push_error()` in
  release, which makes them groupable by function.
- **`Debug.LogError` calls are missing from a release `Player.log`** → the player prints the bare
  message with no level or stack, so neither a person nor the grouper can tell it from
  `Debug.Log`. Collect errors with `Application.logMessageReceived` (Pattern 1) or read a
  Development build's log, where `UnityEngine.Debug:LogError` appears in the stack.
- **A destroyed Unity object shows as `NullReferenceException` in the player** → the release
  player throws it from `UnityEngine.Bindings.ThrowHelper` (message ending in a full stop), not
  the editor's `MissingReferenceException`. Look past engine frames to the first frame of your
  code; the grouper does this.
- **One browser bug looks like three** → Chrome says `Cannot read properties of undefined
  (reading 'position')`, Safari `undefined is not an object (evaluating 'enemy.position')`,
  Firefox `can't access property "position", enemy is undefined`. Group by error type, property
  and top frame, not by message text; the grouper does this.
- **`Script error.` with no file or line** → the script came from another origin, so the browser
  hides the details. Load it with `crossorigin="anonymous"` and serve it with an
  `Access-Control-Allow-Origin` header, or host it on the game's own origin. Until then, a
  `Script error.` group is usually one of the other groups from a browser that hid it: compare
  its sessions' browser and breadcrumbs with the groups missing from those sessions.
- **Minified frames like `e (index.js)`** → no source map for that build. Keep each deployed
  build's source maps privately and apply them before reading the stack.
- **Unreal Shipping logs are empty** → Shipping strips `UE_LOG`, and Blueprint
  `Accessed None trying to read ... property` warnings exist only in non-Shipping builds.
  Reproduce in Development or Test. `bUseLoggingInShipping` in `Target.cs` needs a unique build
  environment, which a Launcher (installed) engine refuses to build.
- **An Unreal `ensure` fires once and never again** → by default an `ensure` call site reports
  only its first failure per session; `ensureAlways` reports every time. Count sessions, not
  lines, for ensures.
- **Unreal crash stacks show addresses, not functions** → the `.pdb` or `.dSYM` of that exact
  build is missing. Keep them for every build you ship.
- **A fixed bug comes back under a new ID** → the message or function name changed in the fix.
  Compare the new group's frame and breadcrumbs with the old one before calling it new.
- **Few sessions on the new version** → an error that hit 3 of 40 sessions may simply not have
  happened yet in 10. Wait for a comparable number of sessions before calling it fixed.

## Resources

- `references/engine-logs.md`: read in step 1 for where each engine writes logs and crash files
  on each platform, and in step 3 for symbols, IL2CPP line numbers and source maps.
- `scripts/group_errors.py`: run `python scripts/group_errors.py --help` first. Read-only,
  standard library only, no network. Exit 0 report printed, 1 an `--expect-gone` group still
  appears, 2 bad path, no logs found or no file in a known format. Fingerprints leave out line
  numbers so an ID survives edits; two errors with the same message in one function share an ID.

## Related skills

- `godot-gdscript`, `unity-csharp-scripting`, `unreal-blueprints`, `unreal-cpp-gameplay`: the
  language-level fix once the cause is known.
- `godot-export`, `unity-build-pipeline`, `unreal-packaging`: debug exports, Development builds
  and keeping symbols with each build.
- `save-systems`: when the crash happened during a save.
- `performance-optimization`: hitches and freezes that are slow frames, not errors.

## Version notes

Last verified 2026-12-03.

- Godot 4.7.2 (run on macOS, editor and export templates): `SCRIPT ERROR:`/`ERROR:` lines with
  `GDScript backtrace (most recent call first):` in debug runs, and the debug template's
  `handle_crash` block on `OS.crash()`; the release template reports no script errors, keeps
  running with `null`, segfaults on a method call on a null typed variable and prints no crash
  message; with `always_track_call_stacks` on, its `push_error()` lines carry a backtrace. The
  crash handler is debug-only on Windows, macOS and Linux per Godot 4.7 source
  (`platform/*/crash_handler_*`). File logging defaults: on for desktop (`enable_file_logging.pc`),
  `user://logs/godot.log`, `max_log_files` 5. `Logger` and `OS.add_logger()` since 4.5; data
  paths and logging from the godot-docs `data_paths.rst` and `logging.rst` sources.
- Unity: log paths, IL2CPP stack trace setting and `Application.logMessageReceived` (main
  thread only) from the Unity 6.5 offline manual. Player behaviour run on a Unity 6.0
  (6000.0.85f2) Mono macOS player, release and Development; the 6.3 LTS baseline and IL2CPP
  were not run.
- Unreal: log line, ensure, `Accessed None` and critical-error formats from UE 5.9 engine source
  (`AssertionMacros.cpp`, `ScriptCore.cpp`, `GenericPlatformCrashContext.cpp`) and 60 logs from a
  UE 5.9 project's Development runs (game, server and editor); the 5.8 baseline and a packaged
  Windows crash were not run.
- Browsers: the Pattern 1 reporter run in Chromium 156, Firefox 159 and WebKit 27.2 (Playwright
  builds on macOS), with message and stack formats as in the Gotchas; WebKit muted a `file://`
  page's error to `Script error.`, as the HTML standard's muted-errors rule says. Edge and
  Safari themselves were not run.
- Crash-reporting services that collect and group player errors for you (checked 2026-12-03):
  Backtrace (Unity, Unreal), BugSplat (Unity, Unreal), Glitchless (Unity, Godot, Unreal, Three.js
  and other engines; open source) and Sentry (Unity, Godot, Unreal, JavaScript). Their reports go
  through the same workflow from step 3.
