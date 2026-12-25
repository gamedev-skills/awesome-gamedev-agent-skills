# Checking a Unity change without clicking (Unity 6.7 and 6.3 LTS)

Depth for `unity-csharp-scripting`, and the setup the other Unity skills point to. Run the
cheapest check that proves the change, and report which one ran.

## Contents

- Order of checks
- Path A: Unity CLI and a connected Editor
- Path B: batch mode, no CLI
- Test assemblies
- Reading results
- What a test cannot tell you

## Order of checks

1. `python scripts/check_unity_project.py <project>`: `.meta`, GUID and missing-script
   errors. No Unity needed.
2. Compile check: no `error CS` lines.
3. EditMode tests: plain logic, ScriptableObject data, asset contents.
4. PlayMode tests: physics, animation, input, NavMesh, anything that needs frames.
5. Read live state from a running Editor (Path A only).
6. Inspect visible play or a recording when timing or presentation matters.

Read `ProjectSettings/ProjectVersion.txt` first (`m_EditorVersion`) and use that Editor
version. A project opened in a newer Editor gets upgraded, which the user did not ask for.

## Path A: Unity CLI and a connected Editor

Use the Unity CLI with a connected Editor that has `com.unity.pipeline`. Discover
available commands with `unity commands --grep playmode` and consult their `--help`.
Pin the target folder so another open project is left alone. Set `PROJECT` to its
absolute path. CLI and Pipeline versions can expose different operations.

```bash
unity status --until-ready --project-path "$PROJECT" --format json
unity command editor status --project-path "$PROJECT"
unity command console status --project-path "$PROJECT"
```

Save the console cursor before making a change. Respect an existing Play or paused
session. If it belongs to the user, read it without stepping, stopping or resetting it.
After making a code change, check compilation (`unity recompile --help` if available)
and wait for the correct Editor to become ready again. Safe Mode usually means a
compile error needs attention before Pipeline commands will work.

For a runtime change, start from a stopped Editor with the intended scene open. Read
two frame counts around a real interaction and inspect a gameplay value such as the
score, selected item or player position.

```bash
unity command editor.playmode start --project-path "$PROJECT"
unity status --until-ready --project-path "$PROJECT" --format json
unity command script eval --project-path "$PROJECT" -- --code 'return UnityEngine.Time.frameCount;'
# Perform the action, observe its effect, then repeat the frame check.
unity command script eval --project-path "$PROJECT" -- --code 'return UnityEngine.Time.frameCount;'
unity command console status --project-path "$PROJECT"
unity command console get --project-path "$PROJECT" -- --since "$CURSOR" --level error
unity command editor.playmode stop --project-path "$PROJECT"
```

Substitute the saved cursor for `$CURSOR`. Distinguish new errors from pre-existing
ones. A ready Editor or screenshot can show a frozen game. If frames stall, inspect
`playerLoopTicking`, pause state and window focus. See Unity’s
[play mode guide](https://github.com/Unity-Technologies/skills) for session-specific
background execution or stepping. Restore settings you changed and stop only runs
you started, including on failure.

For repeatable tests, inspect `unity test --help` first. Assign new report paths on
every run. A stale XML file could belong to a different build.

```bash
unity test "$PROJECT" --mode EditMode --output "$OUT/editmode.xml"
unity test "$PROJECT" --mode PlayMode --output "$OUT/playmode.xml"
```

Set `OUT` to a fresh results directory outside the project. Exit 8 reports failing tests.
Other nonzero codes can indicate a failed launch, compile error, license problem or timeout.
Investigate those before trusting any output. Use the project’s existing test runner if
the CLI is absent.

## Path B: batch mode, no CLI

Locate the matching Editor in the Unity Hub installation or the project's CI config.
Set `UNITY` to that binary. Use Path A for an open project. Batch mode cannot take
the same project lock.

```bash
# Compile check: imports the project, compiles scripts, exits.
"$UNITY" -batchmode -nographics -quit -projectPath "$PROJECT" -logFile "$PWD/compile.log"
if grep -E "error CS[0-9]{4}" compile.log; then exit 1; fi

# Tests: no -quit, the test runner exits by itself when it finishes.
"$UNITY" -batchmode -nographics -projectPath "$PROJECT" -runTests \
  -testPlatform EditMode -testResults "$PWD/editmode.xml" -logFile "$PWD/tests.log"
```

Use `-testPlatform PlayMode` for PlayMode tests and `-testFilter <regex>` to run a subset.
Give absolute paths for `-testResults` and `-logFile`.

The Editor log of an interactive session is at `~/.config/unity3d/Editor.log` (Linux),
`~/Library/Logs/Unity/Editor.log` (macOS) or `%LOCALAPPDATA%\Unity\Editor\Editor.log`
(Windows). From Unity 6.5 it is `<project>/Logs/Editor.log` unless Use Global Editor Log or
`-useGlobalLog` is set; `Application.consoleLogPath` returns the path. Grep it for
`error CS` and for your own `Debug.Log` tags.

## Test assemblies

Tests live in their own assembly definition. Create the folder and file directly; Unity
writes the `.meta` files on the next import.

`Assets/Tests/EditMode/EditModeTests.asmdef`:

```json
{
  "name": "EditModeTests",
  "references": ["UnityEngine.TestRunner", "UnityEditor.TestRunner", "Game"],
  "includePlatforms": ["Editor"],
  "overrideReferences": true,
  "precompiledReferences": ["nunit.framework.dll"],
  "autoReferenced": false,
  "defineConstraints": ["UNITY_INCLUDE_TESTS"]
}
```

For PlayMode tests use a second folder with `"includePlatforms": []` and drop
`UnityEditor.TestRunner` from `references`.

`"Game"` is the project's own runtime assembly. An assembly definition cannot reference the
predefined `Assembly-CSharp`, so if the game scripts have no `.asmdef` yet, either add one
around them (a bigger change: ask first) or keep the test to engine types and objects built
in the test.

A minimal PlayMode test:

```csharp
using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

public class SmokeTests
{
    [UnityTest]
    public IEnumerator BoxComesToRestOnFloor()
    {
        var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);   // top face at y = 0.5
        floor.transform.localScale = new Vector3(10f, 1f, 10f);
        var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
        box.transform.position = new Vector3(0f, 5f, 0f);
        var body = box.AddComponent<Rigidbody>();
        try
        {
            for (var i = 0; i < 180 && !body.IsSleeping(); ++i)
                yield return new WaitForFixedUpdate();

            Assert.That(box.transform.position.y, Is.EqualTo(1f).Within(0.1f));
            Assert.That(body.linearVelocity.magnitude, Is.LessThan(0.1f));
        }
        finally
        {
            Object.Destroy(box);
            Object.Destroy(floor);
        }
    }
}
```

## Reading results

For NUnit 3 XML, run the helper relative to the installed skill. Use a case's exact
`fullname` from the XML if you need to guarantee that a particular test ran.

```bash
python scripts/check_test_results.py "$OUT/playmode.xml" --require SmokeTests.BoxComesToRestOnFloor --json
```

Exit 0 requires a passing run with at least one passed case and all required cases
passed. Skips are reported. Exit 1 means failed, empty, inconsistent or incomplete
test coverage. Exit 2 means missing, unreadable or unsupported XML. For JUnit format
use a JUnit reader. Always keep the original process status and log.

## What a test cannot tell you

Check the feature the way a player uses it. For a jump, try a late press and a second
landing while a button stays held. Compare the landing sound, animation and state change.
Remove temporary probes. If only a hardware check remains, say exactly which one.
