"""End-to-end crash-triage error grouper.

The Godot fixtures are output of Godot 4.7.2 (the editor binary and the macOS release
template), the Unity ones of a Unity 6.0 (6000.0.85f2) Mono macOS player, release and
Development, and the browser ones of Node 25 (V8), macOS JavaScriptCore, Firefox 159 and
WebKit 27.2 running the skill's error reporter. The Unreal ensure
is from a UE 5.9 editor log; the Blueprint and critical-error blocks follow the formats in
UE 5.9's ScriptCore.cpp, AssertionMacros.cpp and WindowsErrorOutputDevice.cpp.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "disciplines" / "crash-triage" / "scripts" / "group_errors.py"

GODOT_DEBUG = """Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org

level_start forest
SCRIPT ERROR: Invalid assignment of property or key 'position' with value of type 'Vector2' on a base object of type 'Nil'.
   at: step_null (res://main.gd:{line})
   GDScript backtrace (most recent call first):
       [0] step_null (res://main.gd:{line})
SCRIPT ERROR: Out of bounds get index '{index}' (on base: 'Array')
   at: step_index (res://main.gd:37)
   GDScript backtrace (most recent call first):
       [0] step_index (res://main.gd:37)
WARNING: a warning is not an error
   at: push_warning (core/variant/variant_utility.cpp:1034)
ERROR: save failed: disk full
   at: push_error (core/variant/variant_utility.cpp:1023)
   GDScript backtrace (most recent call first):
       [0] step_push (res://main.gd:40)
"""

# The editor's stdout indents the same lines further than the log file does.
GODOT_STDOUT = """Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org
SCRIPT ERROR: Invalid assignment of property or key 'position' with value of type 'Vector2' on a base object of type 'Nil'.
          at: step_null (res://main.gd:24)
          GDScript backtrace (most recent call first):
              [0] step_null (res://main.gd:24)
"""

# A release export reports no script errors at all; push_error() still logs, without a backtrace.
GODOT_RELEASE = """Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org

level_start forest
after null
after key <null>
ERROR: save failed: disk full
   at: push_error (core/variant/variant_utility.cpp:1023)
"""

# A debug export template's crash handler (macOS, 4.7.2), C++ frames shortened.
GODOT_CRASH = """Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org

crumb level_start forest
ERROR: probe crash
   at: crash (core/core_bind.cpp:349)
   GDScript backtrace (most recent call first):
       [0] step_crash (res://main.gd:49)

================================================================
handle_crash: Program crashed with signal 5
Engine version: Godot Engine v4.7.2.stable.official (ed1daf0bf001b61586d9930840f2f1394092c079)
Dumping the backtrace. Please include this when reporting the bug to the project developer.
Load address: 1024e8000

[1] 19b09a144 (libsystem_platform.dylib+4144) - _sigtramp + 56
[2] 1054de7f8 (main+2ff67f8) - ZSTD_decompressStream_simpleArgs + 23220
[3] 102f3f064 (main+a57064) - main + 3276284
-- END OF C++ BACKTRACE --
================================================================
GDScript backtrace (most recent call first):
    [0] step_crash (res://main.gd:49)
-- END OF GDSCRIPT BACKTRACE --
================================================================
"""

UNITY_RELEASE = """Mono path[0] = '/Applications/Probe.app/Contents/Resources/Data/Managed'
Initialize engine version: 6000.0.85f2 (b028303d8e7d)
level_start forest
NullReferenceException: Object reference not set to an instance of an object
  at Probe.Update () [0x00022] in <6f62ae5dc8cc409ba2186e262b32d584>:0
KeyNotFoundException: The given key 'gem' was not present in the dictionary.
  at System.Collections.Generic.Dictionary`2[TKey,TValue].get_Item (TKey key) [0x0001e] in <a5b04fdd22cd4a3e97368c21b1fd2d9d>:0
  at Probe.Update () [0x0003a] in <6f62ae5dc8cc409ba2186e262b32d584>:0
save failed: disk full
score 10
"""

UNITY_DEVELOPMENT = """Mono path[0] = '/Applications/Probe.app/Contents/Resources/Data/Managed'
Initialize engine version: 6000.0.85f2 (b028303d8e7d)
NullReferenceException: Object reference not set to an instance of an object
  at Probe.Update () [0x0001d] in /Users/dev/Probe/Assets/Probe.cs:28
(Filename: /Users/dev/Probe/Assets/Probe.cs Line: 28)

save failed: disk full
UnityEngine.Debug:ExtractStackTraceNoAlloc (byte*,int,string)
UnityEngine.StackTraceUtility:ExtractStackTrace () (at /Users/bokken/build/output/unity/unity/Runtime/Export/Scripting/StackTrace.cs:35)
UnityEngine.DebugLogHandler:Internal_Log (UnityEngine.LogType,UnityEngine.LogOption,string,UnityEngine.Object)
UnityEngine.DebugLogHandler:LogFormat (UnityEngine.LogType,UnityEngine.Object,string,object[]) (at /Users/bokken/build/output/unity/unity/Runtime/Export/Logging/DebugLogHandler.cs:9)
UnityEngine.Logger:Log (UnityEngine.LogType,object) (at /Users/bokken/build/output/unity/unity/Runtime/Export/Logging/Logger.cs:60)
UnityEngine.Debug:LogError (object) (at /Users/bokken/build/output/unity/unity/Runtime/Export/Debug/Debug.bindings.cs:151)
Probe:Update () (at /Users/dev/Probe/Assets/Probe.cs:31)

score 10
UnityEngine.Debug:ExtractStackTraceNoAlloc (byte*,int,string)
UnityEngine.StackTraceUtility:ExtractStackTrace () (at /Users/bokken/build/output/unity/unity/Runtime/Export/Scripting/StackTrace.cs:35)
UnityEngine.Debug:Log (object) (at /Users/bokken/build/output/unity/unity/Runtime/Export/Debug/Debug.bindings.cs:123)
Probe:Update () (at /Users/dev/Probe/Assets/Probe.cs:32)
"""

UNITY_NATIVE_CRASH = """Initialize engine version: 6000.0.85f2 (b028303d8e7d)
Forcing a crash -- Intentionally Dereferencing NULL pointer
=================================================================
\tNative Crash Reporting
=================================================================
Got a segv while executing native code. This usually indicates
a fatal error in the mono runtime or one of the native libraries
used by your application.
=================================================================
=================================================================
\tManaged Stacktrace:
=================================================================
\t  at <unknown> <0xffffffff>
\t  at UnityEngine.Diagnostics.Utils:ForceCrash <0x00007>
\t  at Probe:Update <0x00217>
\t  at System.Object:runtime_invoke_void__this__ <0x0006f>
=================================================================
"""

UE = "[2026.11.15-05.47.42:699][  7]"
UNREAL_LOG = f"""{UE}LogInit: Display: Engine is initialized.
{UE}LogOutputDevice: Error: === Handled ensure: ===
{UE}LogOutputDevice: Error:
{UE}LogOutputDevice: Error: Ensure condition failed: Value >= (1.e-8f)  [File:./Runtime/Slate/Private/Framework/Text/TextLayout.cpp] [Line: 3418]
{UE}LogOutputDevice: Error: FTextLayout::SetScale called with non-positive value 0.000000; clamping to SMALL_NUMBER.
{UE}LogOutputDevice: Error: Stack:
{UE}LogOutputDevice: Error: [Callstack] 0x0863d440 libUnrealEditor-Slate.dylib!FTextLayout::SetScale(float)   [UnknownFile])
{UE}LogOutputDevice: Error: [Callstack] 0x085eb9d0 libUnrealEditor-Slate.dylib!FSlateTextBlockLayout::ComputeDesiredSize()   [UnknownFile])
{UE}LogSlate: Took 0.1 seconds
{UE}LogScript: Warning: Accessed None trying to read (real) property Target in /Game/Blueprints/BP_Turret.BP_Turret_C
\tBP_Turret_C /Game/Maps/Arena.Arena:PersistentLevel.BP_Turret_C_{{instance}}
\tFunction /Game/Blueprints/BP_Turret.BP_Turret_C:ExecuteUbergraph_BP_Turret:0123
{UE}LogHttpListener: Error: HttpListener unable to bind to 127.0.0.1:{{port}}
"""

UNREAL_CRASH = f"""{UE}LogInit: Display: Engine is initialized.
{UE}LogWindows: Error: === Critical error: ===
{UE}LogWindows: Error:
{UE}LogWindows: Error: Assertion failed: Weapon [File:D:\\Game\\Source\\Game\\Turret.cpp] [Line: 88]
{UE}LogWindows: Error:
{UE}LogWindows: Error: [Callstack] 0x00007ff6d2a9b1c4 Game.exe!ATurret::Fire() [D:\\Game\\Source\\Game\\Turret.cpp:88]
{UE}LogWindows: Error: [Callstack] 0x00007ff6d2a9c000 Game.exe!ATurret::Tick() [D:\\Game\\Source\\Game\\Turret.cpp:40]
{UE}LogExit: Executing StaticShutdownAfterError
"""

V8_STACK = """TypeError: Cannot read properties of undefined (reading 'position')
    at update (https://example.test/assets/index-Cq81mZ0d.js:2:39)
    at loop (https://example.test/assets/index-Cq81mZ0d.js:9:5)
"""

JSC_STACK = """TypeError: undefined is not an object (evaluating 'enemy.position')
update@https://example.test/assets/index-BxK3a9Qz.js:1:38
loop@https://example.test/assets/index-BxK3a9Qz.js:8:3
"""

FIREFOX_REPORT = """TypeError: can't access property "position", enemy is undefined
update@https://example.test/assets/index-Cq81mZ0d.js:26:26
@https://example.test/assets/index-Cq81mZ0d.js:27:24
setTimeout handler*@https://example.test/assets/index-Cq81mZ0d.js:27:11

version 1.3.0 Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:159.0) Gecko/20100101 Firefox/159.0
crumbs level_start forest | pickup coin
"""

# A muted cross-origin error: no error object, no stack, only the message.
MUTED_REPORT = """Error: Script error.

version 1.3.0 Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.2 Safari/605.1.15
crumbs level_start forest | pickup coin
"""

V8_OTHER = """Uncaught TypeError: Cannot read properties of undefined (reading 'x')
TypeError: Cannot read properties of undefined (reading 'x')
    at update (https://example.test/assets/index-Cq81mZ0d.js:2:48)
"""


class GroupErrorsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              encoding="utf-8", check=False)

    def report(self, *args: str) -> dict:
        result = self.run_script(*args, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def by_frame(self, data: dict) -> dict:
        return {group["frame"]: group for group in data["groups"]}

    def test_godot_groups_by_session_and_ignores_line_numbers(self) -> None:
        self.write("p1/godot.log", GODOT_DEBUG.format(line=24, index=5))
        self.write("p2/godot.log", GODOT_DEBUG.format(line=30, index=9))  # the code moved; same bugs
        self.write("p3/stdout.txt", GODOT_STDOUT)
        data = self.report(str(self.root))
        self.assertEqual(data["sessions_by_engine"], {"godot": 3})
        groups = self.by_frame(data)
        self.assertEqual(set(groups), {"step_null (res://main.gd)", "step_index (res://main.gd)", "step_push (res://main.gd)"})
        self.assertEqual(groups["step_null (res://main.gd)"]["sessions"], 3)
        self.assertEqual(groups["step_index (res://main.gd)"]["sessions"], 2)  # index 5 and 9 blank to N
        self.assertEqual(data["groups"][0]["frame"], "step_null (res://main.gd)")  # ranked by sessions
        self.assertEqual(groups["step_push (res://main.gd)"]["kind"], "ERROR")

    def test_godot_release_log_only_has_push_error(self) -> None:
        self.write("godot.log", GODOT_RELEASE)
        data = self.report(str(self.root))
        self.assertEqual([group["frame"] for group in data["groups"]], ["push_error (core/variant/variant_utility.cpp)"])

    def test_godot_crash_handler_is_fatal(self) -> None:
        self.write("godot.log", GODOT_CRASH)
        data = self.report(str(self.root))
        top = data["groups"][0]
        self.assertTrue(top["fatal"])
        self.assertEqual((top["kind"], top["message"], top["frame"]),
                         ("crash", "Program crashed with signal N (SIGTRAP)", "step_crash (res://main.gd)"))
        self.assertEqual(data["group_count"], 2)

    def test_godot_native_crash_groups_by_module_offset(self) -> None:
        # No GDScript frame: the first frame past the signal trampoline names the crash site.
        native_only = GODOT_CRASH.split("-- END OF C++ BACKTRACE --")[0] + "-- END OF C++ BACKTRACE --\n"
        self.write("a/godot.log", native_only)
        self.write("b/godot.log", native_only.replace("signal 5", "signal 11"))
        # An MSVC build on Windows prints no signal (crash_handler_windows_seh.cpp); official templates
        # are built with MinGW and print one (crash_handler_windows_signal.cpp). Frames are module+offset.
        self.write("c/godot.log", "Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org\n"
                   "CrashHandlerException: Program crashed\n"
                   "Dumping the backtrace. Please include this when reporting the bug to the project developer.\n"
                   "[0] 7ff6a1b2c3d4 (game.exe+1b2c3d4) - Node::get_node\n"
                   "-- END OF C++ BACKTRACE --\n")
        self.write("d/godot.log", "Godot Engine v4.7.2.stable.official.ed1daf0bf - https://godotengine.org\n"
                   "CrashHandlerException: Program crashed with signal 11\n"
                   "Engine version: Godot Engine v4.7.2.stable.official (ed1daf0bf)\n"
                   "Dumping the backtrace. Please include this when reporting the bug to the project developer.\n"
                   "[1] 7ff6a2b3d4e5 (game.exe+2b3d4e5) - ???\n"
                   "-- END OF C++ BACKTRACE --\n")
        data = self.report(str(self.root))
        crashes = sorted((group["message"], group["frame"]) for group in data["groups"] if group["fatal"])
        self.assertEqual(crashes, [
            ("Program crashed", "game.exe+1b2c3d4"),
            ("Program crashed with signal N (SIGSEGV)", "game.exe+2b3d4e5"),
            ("Program crashed with signal N (SIGSEGV)", "main+2ff67f8"),
            ("Program crashed with signal N (SIGTRAP)", "main+2ff67f8"),
        ])
        self.assertEqual([group["kind"] for group in data["groups"] if group["fatal"]], ["crash"] * 4)

    def test_unity_release_and_development_share_ids(self) -> None:
        self.write("a/Player.log", UNITY_RELEASE)
        self.write("b/Player.log", UNITY_DEVELOPMENT)
        data = self.report(str(self.root))
        kinds = {(group["kind"], group["frame"]): group for group in data["groups"]}
        null = kinds[("NullReferenceException", "Probe.Update ()")]
        self.assertEqual(null["sessions"], 2)
        self.assertEqual(kinds[("KeyNotFoundException", "Probe.Update ()")]["sessions"], 1)  # own frame, not Dictionary
        log_error = kinds[("LogError", "Probe:Update ()")]
        self.assertEqual(log_error["sessions"], 1)  # release Player.log has no marker for Debug.LogError
        self.assertEqual(log_error["message"], "save failed: disk full")
        self.assertNotIn("score N", [group["message"] for group in data["groups"]])  # Debug.Log is not an error

    def test_unity_native_crash_is_fatal(self) -> None:
        self.write("Player.log", UNITY_NATIVE_CRASH)
        data = self.report(str(self.root))
        self.assertEqual(len(data["groups"]), 1)
        crash = data["groups"][0]
        self.assertTrue(crash["fatal"])
        self.assertEqual(crash["frame"], "Probe:Update")
        self.assertIn("segv", crash["message"])

    def test_unreal_blocks_count_once(self) -> None:
        self.write("s1/Game.log", UNREAL_LOG.format(instance=2, port=8101))
        self.write("s2/Game.log", UNREAL_LOG.format(instance=7, port=8103))
        data = self.report(str(self.root))
        kinds = {group["kind"]: group for group in data["groups"]}
        self.assertEqual(set(kinds), {"ensure", "Blueprint", "Error"}, data["groups"])
        self.assertEqual(kinds["ensure"]["frame"], "./Runtime/Slate/Private/Framework/Text/TextLayout.cpp")
        self.assertEqual(kinds["ensure"]["count"], 2)
        self.assertEqual(kinds["Blueprint"]["frame"], "/Game/Blueprints/BP_Turret.BP_Turret_C")
        self.assertEqual(kinds["Blueprint"]["message"], "LogScript: Accessed None trying to read (real) property Target")
        self.assertEqual(kinds["Error"]["sessions"], 2)  # the port number is blanked

    def test_unreal_critical_error(self) -> None:
        self.write("Game.log", UNREAL_CRASH)
        data = self.report(str(self.root))
        self.assertEqual(len(data["groups"]), 1, data["groups"])
        crash = data["groups"][0]
        self.assertTrue(crash["fatal"])
        self.assertEqual(crash["message"], "Assertion failed: Weapon")
        self.assertEqual(crash["frame"], "D:\\Game\\Source\\Game\\Turret.cpp")

    def test_browser_errors_group_across_browsers_and_builds(self) -> None:
        self.write("chrome.txt", V8_STACK)
        self.write("safari.txt", JSC_STACK)
        self.write("firefox.log", FIREFOX_REPORT)
        self.write("chrome2.txt", V8_OTHER)
        self.write("webkit.log", MUTED_REPORT)
        data = self.report(str(self.root))
        self.assertEqual(data["sessions_by_engine"], {"browser": 5})
        self.assertEqual(len(data["groups"]), 3, data["groups"])
        first = data["groups"][0]
        self.assertEqual((first["frame"], first["sessions"], first["count"]), ("update (index.js)", 3, 3))
        by_text = {group["example"]["text"]: group for group in data["groups"][1:]}
        self.assertEqual(by_text["Cannot read properties of undefined (reading 'x')"]["count"], 1)  # V8 repeats the line
        self.assertEqual(by_text["Script error."]["frame"], "")

    def test_baseline_and_expect_gone(self) -> None:
        old = self.root / "v1"
        new = self.root / "v2"
        self.write("v1/a/godot.log", GODOT_DEBUG.format(line=24, index=5))
        self.write("v2/a/godot.log", GODOT_RELEASE)
        before = self.report(str(old))
        baseline = self.write("v1.json", json.dumps(before))
        fixed = self.by_frame(before)["step_null (res://main.gd)"]["id"]
        kept = self.by_frame(before)["step_push (res://main.gd)"]["id"]

        after = self.run_script(str(new), "--baseline", str(baseline), "--expect-gone", fixed)
        self.assertEqual(after.returncode, 0, after.stdout + after.stderr)
        self.assertIn("[new]", after.stdout)  # a release push_error has another frame
        self.assertIn(f"Gone as expected: {fixed}", after.stdout)
        self.assertIn("Gone since the baseline: 3", after.stdout)

        again = self.run_script(str(old), "--expect-gone", f"{fixed},{kept}")
        self.assertEqual(again.returncode, 1)
        self.assertIn("STILL THERE", again.stdout)
        data = json.loads(self.run_script(str(old), "--baseline", str(baseline), "--json").stdout)
        self.assertEqual({group["status"] for group in data["groups"]}, {"still there"})

    def test_text_output_and_top(self) -> None:
        self.write("godot.log", GODOT_DEBUG.format(line=24, index=5))
        result = self.run_script(str(self.root), "--top", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Scanned 1 session log(s): godot 1.", result.stdout)
        self.assertIn("3 error group(s)", result.stdout)
        self.assertEqual(result.stdout.count("     first: "), 1)

    def test_usage_errors(self) -> None:
        self.assertEqual(self.run_script("--help").returncode, 0)
        self.assertEqual(self.run_script(str(self.root / "missing")).returncode, 2)
        self.assertEqual(self.run_script(str(self.root)).returncode, 2)  # no *.log or *.txt files
        self.write("notes.txt", "nothing that looks like an engine log\n")
        unknown = self.run_script(str(self.root))
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("--engine", unknown.stderr)
        self.write("godot.log", GODOT_RELEASE)
        bad = self.write("bad.json", "{not json")
        self.assertEqual(self.run_script(str(self.root / "godot.log"), "--baseline", str(bad)).returncode, 2)
        self.assertNotEqual(self.run_script(str(self.root), "--top", "-1").returncode, 0)


if __name__ == "__main__":
    unittest.main()
