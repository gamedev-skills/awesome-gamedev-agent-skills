# Where each engine writes logs and crash files

Contents: Godot (logs, crashes, mobile and web); Unity (Player.log, crash files, IL2CPP line
numbers, mobile); Unreal (logs, crash folders, symbols, Shipping); browser games (collecting
reports, source maps, cross-origin scripts); what to ask a player for.

Paths use `<project>` for the name the game was built with. Ask players for the whole folder,
not one file: most engines keep more than one session.

## Godot 4.7

**Logs.** File logging is on by default for desktop exports (`debug/file_logging/enable_file_logging.pc`)
and off for mobile (`enable_file_logging` is false). The current session writes
`user://logs/godot.log`; at the next start it is renamed with the date (`godot2026-12-03T13.28.28.log`)
and up to `debug/file_logging/max_log_files` (5) are kept. Change the folder with
`debug/file_logging/log_path`.

`user://` on desktop:

| Platform | Default | With `application/config/use_custom_user_dir` |
| --- | --- | --- |
| Windows | `%APPDATA%\Godot\app_userdata\<project>` | `%APPDATA%\<custom_user_dir_name or project>` |
| macOS | `~/Library/Application Support/Godot/app_userdata/<project>` | `~/Library/Application Support/<name>` |
| Linux | `~/.local/share/godot/app_userdata/<project>` | `~/.local/share/<name>` |

**What reaches the log.** Release exports skip script error checks: no `SCRIPT ERROR:` lines,
and the failed line carries on with `null`. `push_error()`, `push_warning()` and engine errors
still log. Release builds flush stdout only on exit, so a console captured from a crashed
release build can miss its last `print()` lines (the 4.7.2 macOS file log kept them);
`push_error()` goes to stderr and is flushed at once.
`debug/settings/gdscript/always_track_call_stacks` adds a GDScript backtrace to errors in release
builds. For a playtest build with full script errors, export with `--export-debug`.

**Crashes.** The crash handler prints `handle_crash: Program crashed with signal N` (Windows:
`CrashHandlerException: Program crashed with signal N` from official templates, which are built
with MinGW, or `CrashHandlerException: Program crashed` from an MSVC build), a C++ backtrace and a
GDScript backtrace to stderr and to the session's log file. In Godot 4.7 it is built into debug templates and debug exports
only; a release export prints nothing when it crashes, so the log just stops. The C++ frames are
addresses unless the binary has debug symbols, which official templates do not; the GDScript
backtrace is the part to read. **Debug > Settings > Crash Handler > Message** replaces the line
asking players to report the bug, for example with where to send the log.

The next start can find the crash: read the newest dated log and look for
`Program crashed with signal`. The godot-docs logging page has an autoload that does this.

**Mobile and web.** Android prints to logcat (`adb logcat`, filter on `godot`); iOS prints to the
Xcode console and the device log. Turn on file logging for mobile in the project settings if
testers will send files. On the web, `user://` is IndexedDB and errors go to the browser console;
collect them like any browser game (below).

## Unity 6

**Player.log.** Each run writes `Player.log` and renames the previous one to `Player-prev.log`.

| Platform | Folder |
| --- | --- |
| Windows | `%USERPROFILE%\AppData\LocalLow\<CompanyName>\<ProductName>\` |
| macOS | `~/Library/Logs/<Company Name>/<Product Name>/` |
| Linux | `~/.config/unity3d/<CompanyName>/<ProductName>/` |
| Android | logcat (`adb logcat`, filter on `Unity`) |
| iOS | Xcode console or the device log |
| Web | the browser console |

**What reaches the log.** A release player prints exceptions with frames like
`at Probe.Update () [0x00022] in <hash>:0`: method names, no file or line. `Debug.LogError` is
printed as the bare message with no level or stack. A Development build adds file and line to
exception frames and a stack to every `Debug.Log*` call, with `(Filename: ... Line: N)` after
each entry. `Application.logMessageReceived` receives every message with its `LogType`, release
or not, on the main thread only; use `logMessageReceivedThreaded` for other threads.

**Native crashes.** The player writes a `Native Crash Reporting` block to Player.log
(`Got a segv while executing native code`) with a `Managed Stacktrace:` section whose first game
frame looks like `at Probe:Update <0x00217>`. On Windows a crash folder is also written under
`%TMP%\<CompanyName>\<ProductName>\Crashes` (`CrashReporting.crashReportFolder` in
`UnityEngine.Windows` gives the exact path at run time). On macOS, look for an `.ips` report in
`~/Library/Logs/DiagnosticReports`.

**IL2CPP line numbers.** IL2CPP builds report method names only unless Player Settings >
Other Settings > **IL2CPP Stacktrace Information** is set to **Method Name, File Name, and Line
Number** (or `PlayerSettings.SetIl2CppStacktraceInformation(NamedBuildTarget.Standalone,
Il2CppStacktraceInformation.MethodFileLineNumber)` in a build script). It needs the build's
`.pdb` files, so keep them with each build.

## Unreal Engine 5

**Logs.** A packaged game writes `<project>.log` and renames older sessions
`<project>-backup-2026.11.15-17.28.57.log`. Logs go in `Saved/Logs/`, except on macOS. Desktop
Shipping builds count as installed, which moves `Saved/` to the user's folder:

| Build | `Saved/` folder |
| --- | --- |
| Windows Shipping, or any build run with `-SaveToUserDir` | `%LOCALAPPDATA%\<project>\Saved\` |
| Windows Development or Test | `<game folder>\<project>\Saved\` |
| macOS packaged | `~/Library/Application Support/Epic/<project>/Saved/`; logs in `~/Library/Logs/<project>/` |
| Editor or PIE | `<project folder>/Saved/` |

Lines look like `[2026.11.15-05.47.42:699][  7]LogCategory: Error: message`. The number in the
second bracket is the frame counter.

**What reaches the log.** Shipping builds compile `UE_LOG` out, so a Shipping log is close to
empty. Development and Test builds keep it. `bUseLoggingInShipping = true` in the game's
`Target.cs` keeps logging in Shipping, but it needs a unique build environment, which a
Launcher-installed engine refuses ("Targets with a unique build environment cannot be built with
an installed engine"); it needs a source build. Blueprint `Accessed None trying to read property`
warnings come from Blueprint guards that Shipping leaves out.

**Ensures and critical errors.** A failed `ensure` writes a block that starts
`=== Handled ensure: ===` and ends with `[Callstack]` lines, once per call site per session
(`ensureAlways` writes every time). A `check` or fatal log writes `=== Critical error: ===` from
`LogWindows`, `LogMac` or `LogHAL`, then the game exits.

**Crash folders.** Each crash writes `Saved/Crashes/UECC-<platform>-<guid>/` with
`CrashContext.runtime-xml` (read `ErrorMessage` and `PCallStackHash`, a hash of the call stack
that groups identical crashes), the log up to the crash and, on Windows, `UEMinidump.dmp`.
Project Settings > Packaging: **Include Crash Reporter** ships the Crash Report Client so players
can send reports; `DataRouterUrl` under `[CrashReportClient]` in `DefaultEngine.ini` sends them to
your own endpoint or a crash-reporting service.

**Symbols.** Without symbols, crash stacks are module and address pairs. Keep the `.pdb`
(Windows) or `.dSYM` (macOS) of every build you ship, or turn on **Include Debug Files in
Shipping Builds** in Packaging. Symbols must come from the same build: a rebuild with the same
code does not match.

## Browser games (three.js, Phaser, PixiJS, Babylon.js)

**Collecting.** Nothing is written to disk. Listen for `error` and `unhandledrejection` on
`window` and send each one with the version, user agent and recent events to an endpoint that
stores one file per session (Pattern 1 in the skill). `navigator.sendBeacon` still delivers as
the page closes.

**Stack formats.** Chrome and Edge: `TypeError: Cannot read properties of undefined (reading
'position')` then `    at update (https://game.example/index.js:10:18)` frames. Safari:
`undefined is not an object (evaluating 'enemy.position')` and `update@https://...:10:18`
frames. Firefox: `can't access property "position", enemy is undefined` and `update@https://...`
frames, plus `setTimeout handler*@...` async markers. `error.stack` in Chrome starts with the
message; in Safari and Firefox it holds frames only, so send the name and message too.

**Source maps.** A bundled build's frames point into minified code (`e@index-4f9a2c1b.js:1:20511`).
Build source maps for every release (Vite: `build.sourcemap: true` or `'hidden'`, which writes
the maps without linking them from the bundle), keep them privately per version, and apply them to
the frames before grouping or reading.

**Cross-origin scripts.** An error in a script from another origin (a CDN, an embed host) reaches
the page as `Script error.` with no file, line or error object. Serve the script with
`Access-Control-Allow-Origin` and load it with `crossorigin="anonymous"`, or host it on the
game's own origin. WebKit also muted errors on a page opened from `file://`, so test error
reporting over `http://localhost`.

## What to ask a player for

- Windows Godot: "Press Win+R, paste `%APPDATA%\Godot\app_userdata\<project>\logs` and send
  the files in that folder." Use the custom folder name if the project sets one.
- Windows Unity: "Paste `%USERPROFILE%\AppData\LocalLow\<CompanyName>\<ProductName>` into
  File Explorer and send `Player.log` and `Player-prev.log`."
- Windows Unreal: "Paste `%LOCALAPPDATA%\<project>\Saved` into File Explorer and send the
  `Logs` and `Crashes` folders." For a Development or Test build, they are in the game's own
  folder instead.
- macOS: the folders in the tables above; Finder's **Go > Go to Folder** opens a path such as
  `~/Library/Logs/<project>`.
- Always: the game version, what they were doing, and whether it happens every time.
